"""协议工厂。"""

from __future__ import annotations

from typing import Any

from ..exceptions import ConfigError
from .base import ProtocolBase
from .custom import CustomAsciiProtocol, CustomBinaryProtocol
from .modbus_ascii import ModbusASCIIProtocol
from .modbus_rtu import ModbusRTUProtocol


def create_protocol(protocol_name: str, options: dict[str, Any]) -> ProtocolBase:
    """根据名称创建协议实例。"""

    protocol_name = protocol_name.lower()
    if protocol_name in {"modbus", "modbus_rtu", "modbus-rtu", "rtu"}:
        return ModbusRTUProtocol()
    if protocol_name in {"modbus_ascii", "modbus-ascii", "ascii-modbus"}:
        return ModbusASCIIProtocol()
    if protocol_name in {"custom", "custom-ascii", "ascii"}:
        return CustomAsciiProtocol(
            prefix=str(options.get("prefix", "")),
            suffix=str(options.get("suffix", "\r\n")),
            encoding=str(options.get("encoding", "ascii")),
        )
    if protocol_name in {"custom-binary", "binary", "hex"}:
        return CustomBinaryProtocol(
            header=bytes.fromhex(str(options.get("header_hex", "AA55"))),
            footer=bytes.fromhex(str(options.get("footer_hex", "0D0A"))),
        )
    raise ConfigError(f"不支持的协议: {protocol_name}")
