"""本地回环示例驱动。"""

from __future__ import annotations

from typing import Any

from ..capabilities import DeviceCapability
from ..commands import CommandRequest, CommandSpec
from ..devices.base import BaseDevice
from ..devices.registry import register_device


@register_device
class LoopbackDevice(BaseDevice):
    """一个不依赖硬件的示例驱动。"""

    device_type = "loopback"

    def _initialize(self) -> None:
        self.logger.info("回环设备已初始化: %s", self.name)

    def _build_command_specs(self) -> dict[str, CommandSpec]:
        return {
            "ping": CommandSpec(name="ping", description="检查设备是否可响应"),
            "echo": CommandSpec(name="echo", description="返回输入值"),
            "status": CommandSpec(name="status", description="返回连接状态"),
        }

    def _build_capabilities(self) -> tuple[DeviceCapability, ...]:
        return (
            DeviceCapability(
                name="diagnostic",
                description="诊断与回环能力",
                commands=("ping", "echo", "status"),
            ),
        )

    def _execute_command(self, request: CommandRequest) -> Any:
        if request.name == "ping":
            return {"ok": True, "device": self.name}
        if request.name == "echo":
            return {"echo": request.arguments.get("value")}
        if request.name == "status":
            return {"connected": self.is_connected, "name": self.name}
        raise ValueError(f"不支持的命令: {request.name}")
