"""py-dev-comm — 通用串口设备控制库。"""
from .capabilities import DeviceCapability
from .commands import CommandRequest, CommandResult, CommandSpec
from .config import load_device_configs, load_mapping
from .detector import DetectedDevice, DeviceDetector
from .devices.base import BaseDevice
from .events import DeviceEvent, EventEmitter
from .exceptions import ConfigError, DeviceCommError, DeviceNotFoundError, DriverLoadError, ProtocolError, SerialConnectionError
from .fingerprint import DeviceFingerprint
from .log import configure_logging, get_logger
from .manager import AsyncDeviceManager, DeviceManager
from .retry import RetryPolicy
from .transport import MockTransport, TransportBase
from .types import DeviceConfig, SerialPortInfo, SerialSettings
from .data import DataRecord, ExperimentSession, DataStore, SQLiteStore, DataRecorder
from .workflow import StepResult, PipelineDefinition, PipelineExecutor, execute_pipeline, make_recovery_plan
from .safety import SafetyLimits, SafetyGuard, SafetyViolation
from .explorer import SerialExplorer, guess_protocol
__all__ = [
    "AsyncDeviceManager", "BaseDevice", "CommandRequest", "CommandResult",
    "CommandSpec", "ConfigError", "DataRecord", "DataRecorder", "DataStore",
    "DetectedDevice", "DeviceCapability", "DeviceCommError", "DeviceConfig",
    "DeviceDetector", "DeviceEvent", "DeviceFingerprint", "DeviceManager",
    "DeviceNotFoundError", "DriverLoadError", "EventEmitter", "ExperimentSession",
    "execute_pipeline", "make_recovery_plan", "MockTransport",
    "PipelineDefinition", "PipelineExecutor", "SerialExplorer", "guess_protocol",
    "ProtocolError", "RetryPolicy", "SafetyGuard",
    "SafetyLimits", "SafetyViolation", "SerialConnectionError", "SerialPortInfo",
    "SerialSettings", "SQLiteStore", "StepResult", "TransportBase",
    "configure_logging", "get_logger", "load_device_configs", "load_mapping",
]
