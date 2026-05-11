"""驱动注册测试。"""

from __future__ import annotations

import unittest

from py_dev_comm.devices.registry import default_registry
from py_dev_comm.manager import DeviceManager
from py_dev_comm.types import DeviceConfig, SerialSettings


class RegistryTests(unittest.TestCase):
    """驱动加载与实例化测试。"""

    def test_loopback_driver_registered(self) -> None:
        registry = default_registry()
        registry.discover("py_dev_comm.drivers")
        self.assertIn("loopback", registry.list())
        self.assertIn("pta9b01", registry.list())
        self.assertIn("lcus8_relay", registry.list())
        self.assertIn("qx_do02", registry.list())

    def test_create_loopback_device(self) -> None:
        manager = DeviceManager()
        manager.load_drivers()
        config = DeviceConfig(
            name="demo",
            driver="loopback",
            serial=SerialSettings(port=""),
            protocol="custom",
        )
        device = manager.create_device(config)
        self.assertEqual(device.execute("ping"), {"ok": True, "device": "demo"})


if __name__ == "__main__":
    unittest.main()
