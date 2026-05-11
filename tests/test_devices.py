"""设备驱动测试。"""

from __future__ import annotations

import unittest

from py_dev_comm.manager import DeviceManager
from py_dev_comm.protocol import ModbusRTUProtocol
from py_dev_comm.types import DeviceConfig, SerialSettings


class DeviceTests(unittest.TestCase):
    """PDF 设备协议的基础回归测试。"""

    def test_pta9b01_temperature_read(self) -> None:
        manager = DeviceManager()
        request_protocol = ModbusRTUProtocol()
        response_protocol = ModbusRTUProtocol()
        config = DeviceConfig(
            name="pt100",
            driver="pta9b01",
            serial=SerialSettings(port="MOCK"),
            protocol="modbus-rtu",
            backend="mock",
            options={"unit_id": 1},
            transport={
                "responses": [
                    {
                        "write_hex": request_protocol.read_holding_registers_request(1, 0x0000, 1).hex(),
                        "response_hex": response_protocol.encode(bytes.fromhex("01030200DB")).hex(),
                    }
                ]
            },
        )
        device = manager.create_device(config)
        device.connect()
        self.assertAlmostEqual(device.execute("temperature.read"), 21.9)

    def test_lcus8_relay_control_and_status(self) -> None:
        manager = DeviceManager()
        config = DeviceConfig(
            name="relay",
            driver="lcus8_relay",
            serial=SerialSettings(port="MOCK", baudrate=9600),
            protocol="custom",
            backend="mock",
            transport={
                "responses": [
                    {
                        "write_hex": "FF",
                        "response_hex": "0101010100000000",
                    }
                ]
            },
        )
        device = manager.create_device(config)
        device.connect()
        self.assertTrue(device.turn_on(1))
        states = device.read_states()
        self.assertTrue(states[1])
        self.assertFalse(states[5])

    def test_qxdo02_output_read(self) -> None:
        manager = DeviceManager()
        protocol = ModbusRTUProtocol()
        read_request = protocol.read_holding_registers_request(1, 0x0000, 1)
        read_response = protocol.encode(bytes.fromhex("0103020001"))
        config = DeviceConfig(
            name="qx",
            driver="qx_do02",
            serial=SerialSettings(port="MOCK"),
            protocol="modbus-rtu",
            backend="mock",
            options={"unit_id": 1},
            transport={
                "responses": [
                    {
                        "write_hex": read_request.hex(),
                        "response_hex": read_response.hex(),
                    }
                ]
            },
        )
        device = manager.create_device(config)
        device.connect()
        self.assertTrue(device.execute("output.read", channel=1))


if __name__ == "__main__":
    unittest.main()
