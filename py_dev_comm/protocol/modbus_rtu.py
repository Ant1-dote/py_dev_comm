"""Modbus RTU 协议支持。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from ..exceptions import ProtocolError
from .base import ProtocolBase


def _crc16(data: bytes) -> int:
    """计算 Modbus CRC16。"""

    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def _append_crc(data: bytes) -> bytes:
    """为 Modbus RTU 帧附加 CRC。"""

    crc = _crc16(data)
    return data + bytes((crc & 0xFF, (crc >> 8) & 0xFF))


def _u16(value: int) -> bytes:
    return value.to_bytes(2, byteorder="big", signed=False)


@dataclass(slots=True)
class ModbusRTUProtocol(ProtocolBase):
    """Modbus RTU 的常用读写封装。"""

    name: str = "modbus-rtu"

    def encode(self, payload: bytes) -> bytes:
        return _append_crc(payload)

    def decode(self, frame: bytes) -> bytes:
        if len(frame) < 4:
            raise ProtocolError("Modbus RTU 帧过短")
        payload, received_crc = frame[:-2], frame[-2:]
        expected = _append_crc(payload)[-2:]
        if received_crc != expected:
            raise ProtocolError("Modbus RTU CRC 校验失败")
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
            raise ProtocolError("Modbus RTU 读取寄存器响应不合法")
        byte_count = payload[2]
        data = payload[3 : 3 + byte_count]
        if len(data) != byte_count or byte_count % 2:
            raise ProtocolError("Modbus RTU 寄存器数据长度不合法")
        return [int.from_bytes(data[index : index + 2], "big") for index in range(0, byte_count, 2)]
