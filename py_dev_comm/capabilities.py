"""设备能力定义。"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DeviceCapability:
    """设备能力分组。"""

    name: str
    description: str = ""
    commands: tuple[str, ...] = ()
