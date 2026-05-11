"""Modbus ASCII 协议支持。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from ..exceptions import ProtocolError
from .base import ProtocolBase


def _lrc(data: bytes) -> int:
    """计算 Modbus ASCII LRC。"""

    total = sum(data) & 0xFF
    return ((-total) & 0xFF)


def _hex_pairs(data: bytes) -> bytes:
    return data.hex().upper().encode("ascii")


def _from_hex_pairs(text: bytes) -> bytes:
    try:
        return bytes.fromhex(text.decode("ascii"))
    except ValueError as exc:
        raise ProtocolError("Modbus ASCII 十六进制解析失败") from exc


def _u16(value: int) -> bytes:
    return value.to_bytes(2, byteorder="big", signed=False)


@dataclass(slots=True)
class ModbusASCIIProtocol(ProtocolBase):
    """Modbus ASCII 的常用读写封装。"""

    name: str = "modbus-ascii"

    def encode(self, payload: bytes) -> bytes:
        frame = payload + bytes((_lrc(payload),))
        return b":" + _hex_pairs(frame) + b"\r\n"

    def decode(self, frame: bytes) -> bytes:
        if not frame.startswith(b":") or not frame.endswith(b"\r\n"):
            raise ProtocolError("Modbus ASCII 帧格式不正确")
        raw = _from_hex_pairs(frame[1:-2])
        if len(raw) < 2:
            raise ProtocolError("Modbus ASCII 帧过短")
        payload, received_lrc = raw[:-1], raw[-1]
        if received_lrc != _lrc(payload):
            raise ProtocolError("Modbus ASCII LRC 校验失败")
        return payload

    def read_holding_registers_request(self, unit_id: int, address: int, quantity: int) -> bytes:
        """构建读取保持寄存器请求帧。"""

        pdu = bytes((unit_id, 0x03)) + _u16(address) + _u16(quantity)
        return self.encode(pdu)

    def write_single_register_request(self, unit_id: int, address: int, value: int) -> bytes:
        """构建写单个寄存器请求帧。"""

        pdu = bytes((unit_id, 0x06)) + _u16(address) + _u16(value)
        return self.encode(pdu)

    def write_multiple_registers_request(
        self,
        unit_id: int,
        address: int,
        values: Iterable[int],
    ) -> bytes:
        """构建写多个寄存器请求帧。"""

        payload = b"".join(_u16(value) for value in values)
        quantity = len(payload) // 2
        pdu = bytes((unit_id, 0x10)) + _u16(address) + _u16(quantity) + bytes((len(payload),)) + payload
        return self.encode(pdu)

    def read_registers(self, response_frame: bytes) -> list[int]:
        """解析读取寄存器响应。"""

        payload = self.decode(response_frame)
        if len(payload) < 3 or payload[1] != 0x03:
            raise ProtocolError("Modbus ASCII 读取寄存器响应不合法")
        byte_count = payload[2]
        data = payload[3 : 3 + byte_count]
        if len(data) != byte_count or byte_count % 2:
            raise ProtocolError("Modbus ASCII 寄存器数据长度不合法")
        return [int.from_bytes(data[index : index + 2], "big") for index in range(0, byte_count, 2)]
