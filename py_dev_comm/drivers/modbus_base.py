"""Modbus RTU 设备驱动基类。"""

from __future__ import annotations

from typing import Any

from ..commands import CommandRequest
from ..devices.base import BaseDevice
from ..exceptions import ProtocolError
from ..protocol import ModbusRTUProtocol


class ModbusRTUDevice(BaseDevice):
    """提供 Modbus RTU 寄存器读写辅助方法。"""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        if self.protocol is None:
            self.protocol = ModbusRTUProtocol()

    @property
    def unit_id(self) -> int:
        """Modbus 从站地址。"""

        return int(self.config.options.get("unit_id", self.config.options.get("slave_id", 1)))

    def read_holding_registers(self, address: int, quantity: int = 1) -> list[int]:
        """读取保持寄存器。"""

        protocol = self._rtu_protocol()
        request = protocol.read_holding_registers_request(self.unit_id, address, quantity)
        response = self._send(request)
        return protocol.read_registers(response)

    def write_single_register(self, address: int, value: int) -> bytes:
        """写单个保持寄存器。"""

        protocol = self._rtu_protocol()
        request = protocol.write_single_register_request(self.unit_id, address, value & 0xFFFF)
        response = self._send(request)
        payload = protocol.decode(response)
        expected = request[:-2]
        if payload != expected:
            raise ProtocolError("Modbus 写寄存器响应与请求不一致")
        return response

    def _rtu_protocol(self) -> ModbusRTUProtocol:
        if not isinstance(self.protocol, ModbusRTUProtocol):
            raise ProtocolError("当前设备需要 Modbus RTU 协议")
        return self.protocol

    def _execute_command(self, request: CommandRequest) -> Any:
        raise NotImplementedError
