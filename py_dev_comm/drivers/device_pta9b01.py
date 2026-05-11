"""PTA9B01 PT100 温度传感器驱动。"""

from __future__ import annotations

from typing import Any

from ..capabilities import DeviceCapability
from ..commands import CommandRequest, CommandSpec
from ..fingerprint import DeviceFingerprint
from ..devices.registry import register_device
from .modbus_base import ModbusRTUDevice


@register_device
class PTA9B01TemperatureSensor(ModbusRTUDevice):
    """PTA9B01 PT100 温度传感器 Modbus RTU 驱动。"""

    device_type = "pta9b01"
    device_fingerprint = DeviceFingerprint(
        protocol="modbus-rtu",
        backend="serial",
        baudrates=(9600, 19200, 115200),
        unit_ids=(1, 0xFF),
        description_keywords=("PT100", "温度", "传感器"),
        hwid_keywords=("RS485", "Modbus"),
        priority=0.4,
    )
    BAUDRATE_MAP = {
        0: 1200,
        1: 2400,
        2: 4800,
        3: 9600,
        4: 19200,
        5: 115200,
    }

    def _build_command_specs(self) -> dict[str, CommandSpec]:
        return {
            "temperature.read": CommandSpec(name="temperature.read", description="读取温度，单位摄氏度"),
            "resistance.read": CommandSpec(name="resistance.read", description="读取 PT100 电阻值"),
            "address.read": CommandSpec(name="address.read", description="读取 485 地址"),
            "address.set": CommandSpec(name="address.set", description="设置 485 地址"),
            "baudrate.read": CommandSpec(name="baudrate.read", description="读取串口波特率"),
            "baudrate.set": CommandSpec(name="baudrate.set", description="设置串口波特率"),
            "temperature.offset": CommandSpec(name="temperature.offset", description="设置温度修正值"),
            "resistance.offset": CommandSpec(name="resistance.offset", description="设置电阻修正值"),
            "report.read": CommandSpec(name="report.read", description="读取自动上报设置"),
            "report.set": CommandSpec(name="report.set", description="设置自动上报间隔"),
            "report.disable": CommandSpec(name="report.disable", description="关闭自动上报"),
        }

    def _build_capabilities(self) -> tuple[DeviceCapability, ...]:
        return (
            DeviceCapability(
                name="temperature",
                description="PT100 温度与电阻读取",
                commands=("temperature.read", "resistance.read"),
            ),
            DeviceCapability(
                name="configuration",
                description="485 地址、波特率、修正和上报配置",
                commands=(
                    "address.read",
                    "address.set",
                    "baudrate.read",
                    "baudrate.set",
                    "temperature.offset",
                    "resistance.offset",
                    "report.read",
                    "report.set",
                    "report.disable",
                ),
            ),
        )

    def read_temperature(self) -> float:
        """读取温度，单位摄氏度。"""

        return float(self.execute("temperature.read"))

    def read_resistance(self) -> float:
        """读取 PT100 电阻值。"""

        return float(self.execute("resistance.read"))

    def read_address(self) -> int:
        """读取 485 地址。"""

        return int(self.execute("address.read"))

    def set_address(self, address: int) -> bytes:
        """设置 485 地址。"""

        return self.execute("address.set", address=address)

    def read_baudrate(self) -> dict[str, Any]:
        """读取串口波特率。"""

        return dict(self.execute("baudrate.read"))

    def set_baudrate(self, baudrate_or_code: int) -> bytes:
        """设置串口波特率。"""

        return self.execute("baudrate.set", baudrate=baudrate_or_code)

    def set_temperature_offset(self, value: float) -> bytes:
        """设置温度修正值。"""

        return self.execute("temperature.offset", value=value)

    def set_resistance_offset(self, value: float) -> bytes:
        """设置电阻修正值。"""

        return self.execute("resistance.offset", value=value)

    def read_report_mode(self) -> int:
        """读取自动上报设置。"""

        return int(self.execute("report.read"))

    def set_report_mode(self, seconds: int) -> bytes:
        """设置自动上报间隔。"""

        return self.execute("report.set", seconds=seconds)

    def disable_report(self) -> bytes:
        """关闭自动上报。"""

        return self.execute("report.disable")

    def probe(self) -> dict[str, Any] | None:
        """读取温度作为只读探测。"""

        temperature = self.read_temperature()
        return {"temperature": temperature}

    def _execute_command(self, request: CommandRequest) -> Any:
        if request.name == "temperature.read":
            return self._signed_tenths(self.read_holding_registers(0x0000)[0])
        if request.name == "resistance.read":
            return self.read_holding_registers(0x0001)[0] / 10.0
        if request.name == "address.read":
            return self.read_holding_registers(0x0002)[0]
        if request.name == "address.set":
            address = int(request.arguments["address"])
            if address < 1 or address > 247:
                raise ValueError("485 地址必须在 1~247 范围内")
            return self.write_single_register(0x0002, address)
        if request.name == "baudrate.read":
            code = self.read_holding_registers(0x0003)[0]
            return {"code": code, "baudrate": self.BAUDRATE_MAP.get(code)}
        if request.name == "baudrate.set":
            return self._set_baudrate(request.arguments["baudrate"])
        if request.name == "temperature.offset":
            return self.write_single_register(0x0004, self._encode_tenths(request.arguments["value"]))
        if request.name == "resistance.offset":
            return self.write_single_register(0x0005, self._encode_tenths(request.arguments["value"]))
        if request.name == "report.read":
            return self.read_holding_registers(0x0006)[0]
        if request.name == "report.set":
            return self._set_report(int(request.arguments["seconds"]))
        if request.name == "report.disable":
            return self.write_single_register(0x0006, 0)
        raise ValueError(f"不支持的命令: {request.name}")

    def _set_baudrate(self, baudrate_or_code: Any) -> bytes:
        value = int(baudrate_or_code)
        if value not in self.BAUDRATE_MAP:
            codes = {rate: code for code, rate in self.BAUDRATE_MAP.items()}
            if value not in codes:
                raise ValueError("不支持的波特率")
            value = codes[value]
        return self.write_single_register(0x0003, value)

    def _set_report(self, seconds: int) -> bytes:
        if seconds < 0 or seconds > 247:
            raise ValueError("自动上报间隔必须在 0~247 秒范围内")
        return self.write_single_register(0x0006, seconds)

    @staticmethod
    def _signed_tenths(value: int) -> float:
        if value & 0x8000:
            value -= 0x10000
        return value / 10.0

    @staticmethod
    def _encode_tenths(value: Any) -> int:
        scaled = int(round(float(value) * 10))
        if scaled < 0:
            scaled = (0x10000 + scaled) & 0xFFFF
        return scaled
