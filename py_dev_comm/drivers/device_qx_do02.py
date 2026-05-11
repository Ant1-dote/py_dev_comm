"""QX-DO02 二路 Modbus 输出模块驱动。"""

from __future__ import annotations

from typing import Any

from ..capabilities import DeviceCapability
from ..commands import CommandRequest, CommandSpec
from ..fingerprint import DeviceFingerprint
from ..devices.registry import register_device
from .modbus_base import ModbusRTUDevice


@register_device
class QXDO02RelayDevice(ModbusRTUDevice):
    """QX-DO02 二路隔离直流输出模块驱动。"""

    device_type = "qx_do02"
    device_fingerprint = DeviceFingerprint(
        protocol="modbus-rtu",
        backend="serial",
        baudrates=(9600, 19200, 115200),
        unit_ids=(1,),
        description_keywords=("QX-DO02", "DO02", "输出模块"),
        hwid_keywords=("RS485", "Modbus"),
        priority=0.35,
    )
    CHANNEL_COUNT = 2
    MODE_MAP = {"normal": 0, "jog": 1, "delay": 2, "pwm": 3}

    def _build_command_specs(self) -> dict[str, CommandSpec]:
        return {
            "output.read": CommandSpec(name="output.read", description="读取输出状态"),
            "output.set": CommandSpec(name="output.set", description="设置输出状态"),
            "mode.set": CommandSpec(name="mode.set", description="设置通道模式"),
            "jog_time.set": CommandSpec(name="jog_time.set", description="设置点动时间"),
            "delay_time.set": CommandSpec(name="delay_time.set", description="设置延时开时间"),
            "pwm_duty.set": CommandSpec(name="pwm_duty.set", description="设置 PWM 占空比"),
            "power_memory.set": CommandSpec(name="power_memory.set", description="设置掉电记忆"),
            "address.set": CommandSpec(name="address.set", description="设置设备地址"),
            "baudrate.set": CommandSpec(name="baudrate.set", description="设置波特率编码"),
            "device.restart": CommandSpec(name="device.restart", description="重启设备"),
            "device.factory_reset": CommandSpec(name="device.factory_reset", description="恢复出厂设置"),
        }

    def _build_capabilities(self) -> tuple[DeviceCapability, ...]:
        return (
            DeviceCapability(
                name="digital_output",
                description="二路输出控制",
                commands=("output.read", "output.set", "mode.set", "jog_time.set", "delay_time.set", "pwm_duty.set"),
            ),
            DeviceCapability(
                name="configuration",
                description="地址、波特率和掉电记忆配置",
                commands=("power_memory.set", "address.set", "baudrate.set", "device.restart", "device.factory_reset"),
            ),
        )

    def set_output(self, channel: int, state: bool) -> bytes:
        """设置输出通道状态。"""

        return self.execute("output.set", channel=channel, state=state)

    def read_output(self, channel: int) -> bool:
        """读取输出通道状态。"""

        return bool(self.execute("output.read", channel=channel))

    def set_mode(self, channel: int, mode: str | int) -> bytes:
        """设置通道模式。"""

        return self.execute("mode.set", channel=channel, mode=mode)

    def set_jog_time(self, channel: int, seconds: float) -> bytes:
        """设置点动时间，单位秒。"""

        return self.execute("jog_time.set", channel=channel, tenths=int(round(seconds * 10)))

    def set_delay_time(self, channel: int, seconds: float) -> bytes:
        """设置延时开时间，单位秒。"""

        return self.execute("delay_time.set", channel=channel, tenths=int(round(seconds * 10)))

    def set_pwm_duty(self, channel: int, percent: int) -> bytes:
        """设置 PWM 占空比。"""

        return self.execute("pwm_duty.set", channel=channel, percent=percent)

    def set_power_memory(self, enabled: bool) -> bytes:
        """设置掉电记忆。"""

        return self.execute("power_memory.set", enabled=enabled)

    def set_address(self, address: int) -> bytes:
        """设置设备地址。"""

        return self.execute("address.set", address=address)

    def set_baudrate(self, code: int) -> bytes:
        """设置波特率编码。"""

        return self.execute("baudrate.set", code=code)

    def restart(self) -> bytes:
        """重启设备。"""

        return self.execute("device.restart")

    def factory_reset(self) -> bytes:
        """恢复出厂设置。"""

        return self.execute("device.factory_reset")

    def probe(self) -> dict[str, Any] | None:
        """读取第一路输出状态作为只读探测。"""

        return {"output_1": self.read_output(1)}

    def _execute_command(self, request: CommandRequest) -> Any:
        if request.name == "output.read":
            channel = int(request.arguments["channel"])
            return bool(self.read_holding_registers(self._channel_register(0x00, channel))[0])
        if request.name == "output.set":
            return self.write_single_register(
                self._channel_register(0x00, int(request.arguments["channel"])),
                1 if bool(request.arguments["state"]) else 0,
            )
        if request.name == "mode.set":
            return self._set_channel_value(0x02, request, "mode", self._mode_value)
        if request.name == "jog_time.set":
            return self._set_channel_value(0x04, request, "tenths")
        if request.name == "delay_time.set":
            return self._set_channel_value(0x06, request, "tenths")
        if request.name == "pwm_duty.set":
            return self._set_channel_value(0x08, request, "percent", self._percent_value)
        if request.name == "power_memory.set":
            return self.write_single_register(0x0E, 1 if bool(request.arguments["enabled"]) else 0)
        if request.name == "address.set":
            return self._set_address(int(request.arguments["address"]))
        if request.name == "baudrate.set":
            return self.write_single_register(0x21, int(request.arguments["code"]))
        if request.name == "device.restart":
            return self.write_single_register(0xFF00, 0x0001)
        if request.name == "device.factory_reset":
            return self.write_single_register(0xFF00, 0xFFFF)
        raise ValueError(f"不支持的命令: {request.name}")

    def _set_channel_value(
        self,
        base_register: int,
        request: CommandRequest,
        argument: str,
        converter: Any | None = None,
    ) -> bytes:
        channel = int(request.arguments["channel"])
        value = request.arguments[argument]
        if converter is not None:
            value = converter(value)
        return self.write_single_register(self._channel_register(base_register, channel), int(value))

    def _channel_register(self, base_register: int, channel: int) -> int:
        if channel < 1 or channel > self.CHANNEL_COUNT:
            raise ValueError("通道必须在 1~2 范围内")
        return base_register + channel - 1

    def _mode_value(self, value: Any) -> int:
        if isinstance(value, str):
            key = value.lower()
            if key not in self.MODE_MAP:
                raise ValueError("模式必须是 normal、jog、delay 或 pwm")
            return self.MODE_MAP[key]
        number = int(value)
        if number < 0 or number > 3:
            raise ValueError("模式编码必须在 0~3 范围内")
        return number

    def _percent_value(self, value: Any) -> int:
        number = int(value)
        if number < 0 or number > 100:
            raise ValueError("PWM 占空比必须在 0~100 范围内")
        return number

    def _set_address(self, address: int) -> bytes:
        if address < 1 or address > 255:
            raise ValueError("设备地址必须在 1~255 范围内")
        return self.write_single_register(0x20, address)
