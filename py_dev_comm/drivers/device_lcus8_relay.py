"""艾尔赛 LCUS-8 八路 USB 继电器驱动。"""

from __future__ import annotations

from typing import Any

from ..capabilities import DeviceCapability
from ..commands import CommandRequest, CommandSpec
from ..devices.base import BaseDevice
from ..fingerprint import DeviceFingerprint
from ..devices.registry import register_device


@register_device
class LCUS8RelayDevice(BaseDevice):
    """LCUS-8 USB 继电器控制驱动。"""

    device_type = "lcus8_relay"
    device_fingerprint = DeviceFingerprint(
        protocol="custom",
        backend="serial",
        baudrates=(9600,),
        description_keywords=("继电器", "LCUS", "USB"),
        manufacturer_keywords=("LC", "shenzhen"),
        hwid_keywords=("CH340",),
        priority=0.3,
    )
    CHANNEL_COUNT = 8

    def _build_command_specs(self) -> dict[str, CommandSpec]:
        return {
            "relay.on": CommandSpec(name="relay.on", description="打开指定继电器通道"),
            "relay.off": CommandSpec(name="relay.off", description="关闭指定继电器通道"),
            "relay.set": CommandSpec(name="relay.set", description="设置指定继电器通道状态"),
            "relay.status": CommandSpec(name="relay.status", description="读取全部继电器状态"),
            "relay.all_on": CommandSpec(name="relay.all_on", description="打开全部继电器通道"),
            "relay.all_off": CommandSpec(name="relay.all_off", description="关闭全部继电器通道"),
        }

    def _build_capabilities(self) -> tuple[DeviceCapability, ...]:
        return (
            DeviceCapability(
                name="relay",
                description="八路 USB 继电器开关和状态查询",
                commands=tuple(self._build_command_specs()),
            ),
        )

    def turn_on(self, channel: int) -> bool:
        """打开指定通道。"""

        return bool(self.execute("relay.on", channel=channel))

    def turn_off(self, channel: int) -> bool:
        """关闭指定通道。"""

        return bool(self.execute("relay.off", channel=channel))

    def set_channel(self, channel: int, state: bool) -> bool:
        """设置指定通道状态。"""

        return bool(self.execute("relay.set", channel=channel, state=state))

    def read_states(self) -> dict[int, bool]:
        """读取全部通道状态。"""

        return dict(self.execute("relay.status"))

    def turn_all_on(self) -> dict[int, bool]:
        """打开全部通道。"""

        return dict(self.execute("relay.all_on"))

    def turn_all_off(self) -> dict[int, bool]:
        """关闭全部通道。"""

        return dict(self.execute("relay.all_off"))

    def _execute_command(self, request: CommandRequest) -> Any:
        if request.name == "relay.on":
            return self._set_channel(int(request.arguments["channel"]), True)
        if request.name == "relay.off":
            return self._set_channel(int(request.arguments["channel"]), False)
        if request.name == "relay.set":
            return self._set_channel(
                int(request.arguments["channel"]),
                bool(request.arguments["state"]),
            )
        if request.name == "relay.status":
            return self._read_states()
        if request.name == "relay.all_on":
            return {channel: self._set_channel(channel, True) for channel in range(1, 9)}
        if request.name == "relay.all_off":
            return {channel: self._set_channel(channel, False) for channel in range(1, 9)}
        raise ValueError(f"不支持的命令: {request.name}")

    def _set_channel(self, channel: int, state: bool) -> bool:
        self._validate_channel(channel)
        state_byte = 0x01 if state else 0x00
        checksum = (0xA0 + channel + state_byte) & 0xFF
        self._send(bytes((0xA0, channel, state_byte, checksum)), response_size=0)
        return state

    def _read_states(self) -> dict[int, bool]:
        response = self._send(b"\xFF", response_size=self.CHANNEL_COUNT)
        if len(response) != self.CHANNEL_COUNT:
            raise ValueError("继电器状态响应长度不正确")
        return {index + 1: response[index] == 0x01 for index in range(self.CHANNEL_COUNT)}

    def probe(self) -> dict[str, Any] | None:
        """读取继电器状态作为只读探测。"""

        states = self._read_states()
        if len(states) != self.CHANNEL_COUNT:
            return None
        return {"states": states}

    def _validate_channel(self, channel: int) -> None:
        if channel < 1 or channel > self.CHANNEL_COUNT:
            raise ValueError("继电器通道必须在 1~8 范围内")
