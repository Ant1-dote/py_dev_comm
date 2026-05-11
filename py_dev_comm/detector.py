"""设备自动识别。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

from .devices.registry import DeviceRegistry
from .exceptions import ConfigError, DeviceCommError
from .fingerprint import DeviceFingerprint
from .log import get_logger
from .protocol.factory import create_protocol
from .serial import SerialConnection, scan_ports
from .transport.base import TransportBase
from .types import DeviceConfig, SerialPortInfo, SerialSettings


@dataclass(slots=True)
class DetectedDevice:
    """自动识别结果。"""

    port: SerialPortInfo
    driver: str
    config: DeviceConfig
    protocol: Any
    transport: TransportBase
    confidence: float
    reason: str = ""
    probe_data: dict[str, Any] = field(default_factory=dict)

    def close(self) -> None:
        """关闭探测时打开的传输通道。"""

        try:
            self.transport.close()
        except Exception:
            pass


class DeviceDetector:
    """基于指纹和只读探针的设备识别器。"""

    def __init__(
        self,
        registry: DeviceRegistry,
        *,
        protocol_factory: Callable[[str, dict[str, Any]], Any] = create_protocol,
        transport_factory: Callable[[DeviceConfig], TransportBase] | None = None,
    ) -> None:
        self.registry = registry
        self.protocol_factory = protocol_factory
        self.transport_factory = transport_factory or self._default_transport_factory
        self.logger = get_logger(self.__class__.__name__)

    def detect(self, ports: list[SerialPortInfo] | None = None) -> list[DetectedDevice]:
        """扫描并返回全部识别成功的候选项。"""

        devices = self._detect_all(ports)
        return sorted(devices, key=lambda item: item.confidence, reverse=True)

    def best_matches(self, ports: list[SerialPortInfo] | None = None) -> list[DetectedDevice]:
        """每个串口仅保留置信度最高的候选项。"""

        best_by_port: dict[str, DetectedDevice] = {}
        for item in self.detect(ports):
            current = best_by_port.get(item.port.device)
            if current is None or item.confidence > current.confidence:
                if current is not None:
                    current.close()
                best_by_port[item.port.device] = item
            else:
                item.close()
        return sorted(best_by_port.values(), key=lambda item: item.confidence, reverse=True)

    def detect_and_create(
        self,
        ports: list[SerialPortInfo] | None = None,
        *,
        connect: bool = False,
    ) -> list[Any]:
        """识别设备并实例化驱动。"""

        from .manager import DeviceManager

        manager = DeviceManager(self.registry)
        created: list[Any] = []
        for item in self.best_matches(ports):
            device = manager.create_device(item.config, transport=item.transport, protocol=item.protocol)
            created.append(device)
            if connect:
                device.connect()
        return created

    def _detect_all(self, ports: list[SerialPortInfo] | None) -> list[DetectedDevice]:
        if ports is None:
            ports = scan_ports()
        detected: list[DetectedDevice] = []
        for port in ports:
            for driver_name, driver_cls in self.registry.items():
                fingerprint = getattr(driver_cls, "device_fingerprint", None)
                if fingerprint is None:
                    continue
                for candidate in self._probe_driver(driver_name, driver_cls, fingerprint, port):
                    detected.append(candidate)
        return detected

    def _probe_driver(
        self,
        driver_name: str,
        driver_cls: type,
        fingerprint: DeviceFingerprint,
        port: SerialPortInfo,
    ) -> list[DetectedDevice]:
        """针对单个驱动执行安全探测。"""

        results: list[DetectedDevice] = []
        port_score = fingerprint.score_port(port)
        for baudrate in fingerprint.baudrates or (9600,):
            for unit_id in fingerprint.unit_ids or (1,):
                config = self._build_config(driver_name, fingerprint, port, baudrate, unit_id)
                transport = self.transport_factory(config)
                protocol = self.protocol_factory(fingerprint.protocol, config.options)
                device = self.registry.create(config, protocol=protocol, transport=transport)
                try:
                    transport.open()
                    probe_data = device.probe()
                except Exception as exc:
                    self.logger.debug(
                        "探测失败: driver=%s port=%s baudrate=%s unit_id=%s error=%s",
                        driver_name,
                        port.device,
                        baudrate,
                        unit_id,
                        exc,
                    )
                    try:
                        transport.close()
                    except Exception:
                        pass
                    continue

                if probe_data is None or probe_data is False:
                    try:
                        transport.close()
                    except Exception:
                        pass
                    continue

                confidence = min(port_score + self._probe_bonus(probe_data), 1.0)
                reason = self._reason(port_score, probe_data)
                results.append(
                    DetectedDevice(
                        port=port,
                        driver=driver_name,
                        config=config,
                        protocol=protocol,
                        transport=transport,
                        confidence=confidence,
                        reason=reason,
                        probe_data=probe_data if isinstance(probe_data, dict) else {"matched": True},
                    )
                )
                break
        return results

    def _build_config(
        self,
        driver_name: str,
        fingerprint: DeviceFingerprint,
        port: SerialPortInfo,
        baudrate: int,
        unit_id: int,
    ) -> DeviceConfig:
        """构建探测用配置。"""

        return DeviceConfig(
            name=f"{driver_name}@{port.device}",
            driver=driver_name,
            serial=SerialSettings(
                port=port.device,
                baudrate=baudrate,
                timeout=0.5,
                write_timeout=0.5,
            ),
            protocol=fingerprint.protocol,
            backend=fingerprint.backend,
            options={"unit_id": unit_id},
        )

    def _probe_bonus(self, probe_data: Any) -> float:
        """将探测结果转换为附加分。"""

        if isinstance(probe_data, dict):
            return 0.5
        if probe_data is True:
            return 0.45
        if probe_data:
            return 0.35
        return 0.0

    def _reason(self, port_score: float, probe_data: Any) -> str:
        """生成识别原因。"""

        if isinstance(probe_data, dict):
            probe_desc = ", ".join(sorted(probe_data))
        else:
            probe_desc = "probe_ok"
        return f"port_score={port_score:.2f}; {probe_desc}"

    def _default_transport_factory(self, config: DeviceConfig) -> TransportBase:
        """默认串口传输工厂。"""

        if config.backend != "serial":
            raise ConfigError(f"默认探测器只支持 serial 后端: {config.backend}")
        return SerialConnection(config.serial, logger_name=config.name)
