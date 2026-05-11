"""设备管理入口。"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from .config import load_device_configs
from .devices.base import BaseDevice
from .devices.registry import DeviceRegistry, default_registry
from .exceptions import ConfigError, DeviceNotFoundError
from .log import configure_logging, get_logger
from .protocol import ProtocolBase
from .protocol.factory import create_protocol
from .serial import SerialConnection, scan_ports
from .transport import MockTransport, TransportBase
from .types import DeviceConfig


class DeviceManager:
    """统一管理串口设备、协议和驱动实例。"""

    def __init__(self, registry: DeviceRegistry | None = None) -> None:
        self.registry = registry or default_registry()
        self.logger = get_logger(self.__class__.__name__)
        self._devices: dict[str, BaseDevice] = {}

    def setup_logging(self, *, level: int = 20, debug_frame: bool = False) -> None:
        """配置库级日志。"""

        configure_logging(level=level, debug_frame=debug_frame)

    def scan_ports(self):
        """扫描本地串口。"""

        return scan_ports()

    def load_drivers(self, package_name: str = "py_dev_comm.drivers") -> None:
        """自动加载驱动包。"""

        self.registry.discover(package_name)

    def list_drivers(self) -> list[str]:
        """列出已注册驱动。"""

        return self.registry.list()

    def list_devices(self) -> list[str]:
        """列出已创建设备实例。"""

        return sorted(self._devices)

    def create_device(
        self,
        config: DeviceConfig,
        *,
        transport: TransportBase | None = None,
        connection: TransportBase | None = None,
        protocol: ProtocolBase | None = None,
    ) -> BaseDevice:
        """根据配置实例化一个设备。"""

        active_transport = transport or connection or self._build_transport(config)
        active_protocol = protocol or self._build_protocol(config.protocol, config.options)
        device = self.registry.create(
            config,
            protocol=active_protocol,
            transport=active_transport,
        )
        self._devices[config.name] = device
        return device

    def create_from_mapping(self, mapping: dict[str, Any]) -> BaseDevice:
        """根据字典配置创建设备。"""

        return self.create_device(DeviceConfig.from_mapping(mapping))

    def create_from_file(self, path: str | Path) -> list[BaseDevice]:
        """根据 JSON/YAML 文件创建多个设备。"""

        configs = load_device_configs(path)
        return [self.create_device(config) for config in configs]

    def get(self, name: str) -> BaseDevice:
        """按名称获取设备实例。"""

        try:
            return self._devices[name]
        except KeyError as exc:
            raise DeviceNotFoundError(f"未找到设备: {name}") from exc

    def connect_device(self, name: str) -> None:
        """连接指定设备。"""

        self.get(name).connect()

    def disconnect_device(self, name: str) -> None:
        """断开指定设备。"""

        self.get(name).disconnect()

    def run(self, device_name: str, command: str, **kwargs: Any) -> Any:
        """对指定设备执行命令。"""

        return self.get(device_name).execute(command, **kwargs)

    def remove(self, name: str) -> None:
        """移除设备实例并断开连接。"""

        device = self.get(name)
        device.disconnect()
        self._devices.pop(name, None)

    def close_all(self) -> None:
        """关闭全部已管理设备。"""

        for device in list(self._devices.values()):
            device.disconnect()

    def auto_detect(self, ports: list[Any] | None = None) -> list["DetectedDevice"]:
        """自动探测当前可用设备。"""

        from .detector import DeviceDetector

        detector = DeviceDetector(self.registry, protocol_factory=create_protocol)
        return detector.detect(ports=ports)

    def auto_create_detected(self, ports: list[Any] | None = None, *, connect: bool = False) -> list[BaseDevice]:
        """自动识别并创建设备实例。"""

        detected = self.auto_detect(ports)
        devices: list[BaseDevice] = []
        for item in detected:
            device = self.create_device(item.config, transport=item.transport, protocol=item.protocol)
            devices.append(device)
            if connect:
                device.connect()
        return devices

    def _build_transport(self, config: DeviceConfig) -> TransportBase | None:
        """根据配置创建传输后端。"""

        backend = config.backend.lower()
        if backend == "serial":
            if not config.serial.port:
                return None
            return SerialConnection(config.serial, logger_name=config.name)
        if backend == "mock":
            transport = MockTransport(config.serial)
            for item in config.transport.get("responses", []):
                if not isinstance(item, dict):
                    raise ConfigError("mock responses 元素必须是对象")
                write_hex = str(item.get("write_hex", ""))
                response_hex = str(item.get("response_hex", ""))
                if not write_hex or not response_hex:
                    raise ConfigError("mock responses 需要 write_hex 和 response_hex")
                write = bytes.fromhex(write_hex)
                response = bytes.fromhex(response_hex)
                transport.when_written(lambda data, expected=write: data == expected, response)
            return transport
        raise ConfigError(f"不支持的传输后端: {config.backend}")

    def _build_protocol(self, protocol_name: str, options: dict[str, Any]) -> ProtocolBase:
        """根据配置创建协议实例。"""

        return create_protocol(protocol_name, options)


class AsyncDeviceManager:
    """基于线程池包装的异步设备管理器。"""

    def __init__(self, manager: DeviceManager | None = None) -> None:
        self.manager = manager or DeviceManager()

    async def create_from_file(self, path: str | Path) -> list[BaseDevice]:
        """异步加载配置并创建设备。"""

        return await asyncio.to_thread(self.manager.create_from_file, path)

    async def connect_device(self, name: str) -> None:
        """异步连接设备。"""

        await asyncio.to_thread(self.manager.connect_device, name)

    async def disconnect_device(self, name: str) -> None:
        """异步断开设备。"""

        await asyncio.to_thread(self.manager.disconnect_device, name)

    async def run(self, device_name: str, command: str, **kwargs: Any) -> Any:
        """异步执行设备命令。"""

        return await asyncio.to_thread(self.manager.run, device_name, command, **kwargs)
