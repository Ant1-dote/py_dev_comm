"""命令对象与执行结果。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True, slots=True)
class CommandSpec:
    """设备命令定义。

    Args:
        name: 命令名。
        description: 命令说明。
        timeout: 该命令的默认超时。
        retries: 该命令的默认重试次数。
        aliases: 命令别名。
    """

    name: str
    description: str = ""
    timeout: float | None = None
    retries: int = 0
    aliases: tuple[str, ...] = ()


@dataclass(slots=True)
class CommandRequest:
    """一次具体的命令请求。"""

    spec: CommandSpec
    arguments: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def name(self) -> str:
        """命令名称。"""

        return self.spec.name


@dataclass(slots=True)
class CommandResult:
    """命令执行结果。"""

    command: str
    success: bool
    value: Any = None
    raw: bytes | None = None
    elapsed_ms: float = 0.0
    error: str | None = None
