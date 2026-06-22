"""安全限值定义。"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any

@dataclass(slots=True)
class SafetyLimits:
    temperature_max: float | None = 200.0
    temperature_min: float | None = -10.0
    flow_max: float | None = 100.0
    voltage_max: float | None = 24.0
    pressure_max: float | None = 10.0
    custom: dict[str, float] = field(default_factory=dict)

    def check(self, name: str, value: float) -> str | None:
        name_lower = name.lower()
        limits: list[tuple[str | None, str | None, float | None, float | None]] = [
            ("temperature", "temperature", self.temperature_min, self.temperature_max),
            ("temperature", "temp", self.temperature_min, self.temperature_max),
            ("flow", "flow", None, self.flow_max),
            ("voltage", "voltage", None, self.voltage_max),
            ("voltage", "volt", None, self.voltage_max),
            ("pressure", "pressure", None, self.pressure_max),
        ]
        for domain, keyword, lo, hi in limits:
            if keyword in name_lower:
                if lo is not None and value < lo:
                    return f"{name}={value} below min {lo} ({domain})"
                if hi is not None and value > hi:
                    return f"{name}={value} exceeds max {hi} ({domain})"
                break
        for ck, cv in self.custom.items():
            if ck.lower() in name_lower or name_lower in ck.lower():
                if value > cv:
                    return f"{name}={value} exceeds custom limit {cv}"
        return None

    def to_dict(self) -> dict:
        return {
            "temperature_max": self.temperature_max,
            "temperature_min": self.temperature_min,
            "flow_max": self.flow_max,
            "voltage_max": self.voltage_max,
            "pressure_max": self.pressure_max,
            "custom": dict(self.custom),
        }
