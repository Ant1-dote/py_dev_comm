"""自动识别测试。"""

from __future__ import annotations

import unittest

from py_dev_comm.detector import DeviceDetector
from py_dev_comm.devices.registry import default_registry
from py_dev_comm.protocol.factory import create_protocol
from py_dev_comm.transport import MockTransport
from py_dev_comm.types import SerialPortInfo


class DetectionTests(unittest.TestCase):
    """设备自动识别回归测试。"""

    def test_detect_known_devices_from_mock_ports(self) -> None:
        registry = default_registry()
        registry.discover("py_dev_comm.drivers")

        def transport_factory(config):
            transport = MockTransport(config.serial)
            if config.driver == "lcus8_relay":
                transport.when_written(lambda data: data == b"\xFF", b"\x01\x01\x01\x01\x00\x00\x00\x00")
                return transport

            protocol = create_protocol(config.protocol, config.options)
            if config.driver == "pta9b01":
                request = protocol.read_holding_registers_request(config.options.get("unit_id", 1), 0x0000, 1)
                response = protocol.encode(bytes.fromhex("01030200DB"))
                transport.when_written(lambda data, expected=request: data == expected, response)
                return transport

            if config.driver == "qx_do02":
                request = protocol.read_holding_registers_request(config.options.get("unit_id", 1), 0x0000, 1)
                response = protocol.encode(bytes.fromhex("0103020001"))
                transport.when_written(lambda data, expected=request: data == expected, response)
                return transport

            return transport

        detector = DeviceDetector(registry, transport_factory=transport_factory)
        ports = [
            SerialPortInfo(device="COM9", description="PT100 Sensor"),
            SerialPortInfo(device="COM10", description="LCUS-8 USB Relay"),
            SerialPortInfo(device="COM11", description="QX-DO02 RS485"),
        ]
        detected = detector.best_matches(ports)
        try:
            drivers = {item.driver for item in detected}
            self.assertEqual(drivers, {"pta9b01", "lcus8_relay", "qx_do02"})
            for item in detected:
                self.assertGreater(item.confidence, 0.4)
                self.assertTrue(item.reason)
        finally:
            for item in detected:
                item.close()


if __name__ == "__main__":
    unittest.main()
