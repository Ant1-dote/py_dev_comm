"""设备事件与回调。"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable


@dataclass(slots=True)
class DeviceEvent:
    """设备事件。"""

    name: str
    device: str
    payload: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class EventEmitter:
    """简单事件分发器。"""

    def __init__(self) -> None:
        self._listeners: dict[str, list[Callable[[DeviceEvent], None]]] = defaultdict(list)

    def on(self, event_name: str, callback: Callable[[DeviceEvent], None]) -> None:
        """注册回调。"""

        self._listeners[event_name].append(callback)

    def off(self, event_name: str, callback: Callable[[DeviceEvent], None]) -> None:
        """移除回调。"""

        listeners = self._listeners.get(event_name, [])
        if callback in listeners:
            listeners.remove(callback)

    def emit(self, event: DeviceEvent) -> None:
        """触发事件。"""

        for callback in list(self._listeners.get(event.name, [])):
            callback(event)
