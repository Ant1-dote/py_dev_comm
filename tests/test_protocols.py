"""协议模块测试。"""

from __future__ import annotations

import unittest

from py_dev_comm.protocol import CustomAsciiProtocol, ModbusASCIIProtocol, ModbusRTUProtocol


class ProtocolTests(unittest.TestCase):
    """协议编解码基础测试。"""

    def test_modbus_rtu_roundtrip(self) -> None:
        protocol = ModbusRTUProtocol()
        frame = protocol.read_holding_registers_request(1, 0, 1)
        self.assertEqual(frame, bytes.fromhex("010300000001840A"))
        self.assertEqual(protocol.decode(frame), bytes.fromhex("010300000001"))

    def test_modbus_ascii_roundtrip(self) -> None:
        protocol = ModbusASCIIProtocol()
        frame = protocol.read_holding_registers_request(1, 0, 1)
        self.assertTrue(frame.startswith(b":"))
        self.assertTrue(frame.endswith(b"\r\n"))
        self.assertEqual(protocol.decode(frame), bytes.fromhex("010300000001"))

    def test_custom_ascii_roundtrip(self) -> None:
        protocol = CustomAsciiProtocol(prefix="[", suffix="]")
        frame = protocol.encode(b"PING")
        self.assertEqual(frame, b"[PING]")
        self.assertEqual(protocol.decode(frame), b"PING")


if __name__ == "__main__":
    unittest.main()
