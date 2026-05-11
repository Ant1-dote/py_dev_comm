"""核心数据结构定义。"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .exceptions import ConfigError


@dataclass(slots=True)
class SerialSettings:
    """串口连接参数。

    Args:
        port: 串口号或设备路径。
        baudrate: 波特率。
        bytesize: 数据位。
        parity: 校验位，使用 N/E/O/M/S。
        stopbits: 停止位。
        timeout: 读超时秒数。
        write_timeout: 写超时秒数。
        xonxoff: 是否启用软件流控。
        rtscts: 是否启用硬件流控。
        dsrdtr: 是否启用 DSR/DTR 流控。
    """

    port: str
    baudrate: int = 9600
    bytesize: int = 8
    parity: str = "N"
    stopbits: float = 1
    timeout: float = 1.0
    write_timeout: float | None = 1.0
    xonxoff: bool = False
    rtscts: bool = False
    dsrdtr: bool = False

    def to_dict(self) -> dict[str, Any]:
        """返回可序列化字典。"""

        return asdict(self)


@dataclass(slots=True)
class SerialPortInfo:
    """本地串口扫描结果。"""

    device: str
    description: str = ""
    hwid: str = ""
    manufacturer: str | None = None
    serial_number: str | None = None
    vid: int | None = None
    pid: int | None = None


@dataclass(slots=True)
class DeviceConfig:
    """设备配置项。

    Args:
        name: 设备实例名。
        driver: 驱动标识。
        serial: 串口参数。
        protocol: 协议标识。
        options: 传给驱动的附加参数。
        debug: 是否启用调试输出。
        config_path: 原始配置文件路径，便于追踪来源。
    """

    name: str
    driver: str
    serial: SerialSettings
    protocol: str = "custom"
    backend: str = "serial"
    options: dict[str, Any] = field(default_factory=dict)
    transport: dict[str, Any] = field(default_factory=dict)
    debug: bool = False
    config_path: Path | None = None

    @classmethod
    def from_mapping(
        cls,
        mapping: dict[str, Any],
        *,
        config_path: Path | None = None,
    ) -> "DeviceConfig":
        """从映射对象构建配置。"""

        for required_key in ("name", "driver"):
            if required_key not in mapping:
                raise ConfigError(f"设备配置缺少字段: {required_key}")

        raw_serial = mapping.get("serial", {})
        if raw_serial is None:
            raw_serial = {}
        if not isinstance(raw_serial, dict):
            raise ConfigError("serial 字段必须是对象")
        serial_data = dict(raw_serial)
        if "port" in mapping and "port" not in serial_data:
            serial_data["port"] = mapping["port"]
        backend = str(mapping.get("backend", "serial"))
        if "port" not in serial_data and backend != "mock":
            raise ConfigError("设备配置缺少串口字段: port")
        serial_data.setdefault("port", "MOCK")

        raw_options = mapping.get("options", {})
        if raw_options is None:
            raw_options = {}
        if not isinstance(raw_options, dict):
            raise ConfigError("options 字段必须是对象")

        raw_transport = mapping.get("transport", {})
        if raw_transport is None:
            raw_transport = {}
        if not isinstance(raw_transport, dict):
            raise ConfigError("transport 字段必须是对象")

        serial = SerialSettings(**serial_data)
        return cls(
            name=str(mapping["name"]),
            driver=str(mapping["driver"]),
            protocol=str(mapping.get("protocol", "custom")),
            backend=backend,
            serial=serial,
            options=dict(raw_options),
            transport=dict(raw_transport),
            debug=bool(mapping.get("debug", False)),
            config_path=config_path,
        )
