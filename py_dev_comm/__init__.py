"""通用串口设备控制库。"""

from .capabilities import DeviceCapability
from .commands import CommandRequest, CommandResult, CommandSpec
from .config import load_device_configs, load_mapping
from .detector import DetectedDevice, DeviceDetector
from .devices.base import BaseDevice
from .events import DeviceEvent, EventEmitter
from .exceptions import (
    ConfigError,
    DeviceCommError,
    DeviceNotFoundError,
    DriverLoadError,
    ProtocolError,
    SerialConnectionError,
)
from .fingerprint import DeviceFingerprint
from .log import configure_logging, get_logger
from .manager import AsyncDeviceManager, DeviceManager
from .retry import RetryPolicy
from .transport import MockTransport, TransportBase
from .types import DeviceConfig, SerialPortInfo, SerialSettings

__all__ = [
    "BaseDevice",
    "AsyncDeviceManager",
    "CommandRequest",
    "CommandResult",
    "CommandSpec",
    "ConfigError",
    "DeviceCapability",
    "DeviceCommError",
    "DeviceConfig",
    "DetectedDevice",
    "DeviceEvent",
    "DeviceDetector",
    "DeviceFingerprint",
    "DeviceManager",
    "DeviceNotFoundError",
    "DriverLoadError",
    "EventEmitter",
    "ProtocolError",
    "MockTransport",
    "RetryPolicy",
    "SerialConnectionError",
    "SerialPortInfo",
    "SerialSettings",
    "TransportBase",
    "configure_logging",
    "get_logger",
    "load_device_configs",
    "load_mapping",
]
