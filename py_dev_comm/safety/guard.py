"""安全守卫 - 限值校验与急停。"""
from __future__ import annotations
from typing import Any, Callable
from .limits import SafetyLimits

class SafetyViolation(Exception):
    def __init__(self, message: str, limit_name: str, actual: float) -> None:
        super().__init__(message)
        self.limit_name = limit_name
        self.actual = actual

class SafetyGuard:
    def __init__(self, limits: SafetyLimits | None = None) -> None:
        self.limits = limits or SafetyLimits()
        self._emergency_stop = False
        self._hooks: list[Callable[[str], None]] = []

    @property
    def is_emergency_stop(self) -> bool:
        return self._emergency_stop

    def emergency_stop(self) -> None:
        self._emergency_stop = True
        for hook in self._hooks:
            hook("EMERGENCY_STOP")

    def reset(self) -> None:
        self._emergency_stop = False

    def on_emergency(self, hook: Callable[[str], None]) -> None:
        self._hooks.append(hook)

    def check_command(self, device: str, command: str, kwargs: dict) -> None:
        if self._emergency_stop:
            raise SafetyViolation("Emergency stop active", "emergency_stop", 0.0)
        cmd_lower = command.lower()
        limits_map = {
            "temperature": ("temp", "temperature", "set_temp"),
            "flow": ("flow",),
            "volt": ("volt", "voltage"),
            "pressure": ("pressure",),
        }
        for k, v in kwargs.items():
            if not isinstance(v, (int, float)):
                continue
            k_lower = k.lower()
            for domain, keywords in limits_map.items():
                matched = any(kw in cmd_lower or kw in k_lower for kw in keywords)
                if matched:
                    msg = self.limits.check(domain, float(v))
                    if msg:
                        raise SafetyViolation(msg, domain, float(v))
                    break

    def wrap_device(self, device: Any) -> Any:
        class _SafeDeviceProxy:
            def __init__(self, inner: Any, guard: SafetyGuard) -> None:
                self._inner = inner
                self._guard = guard
            def execute(self, command: str, *args: Any, **kwargs: Any) -> Any:
                self._guard.check_command(self._inner.name, command, kwargs)
                return self._inner.execute(command, *args, **kwargs)
            def __getattr__(self, name: str) -> Any:
                return getattr(self._inner, name)
        return _SafeDeviceProxy(device, self)
