"""数据记录模型定义。"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class DataRecord:
    """设备数据的统一记录单元。"""
    timestamp: datetime
    device_id: str
    capability: str
    command: str
    raw_data: bytes | None
    parsed_data: Any
    status: str = "success"
    session_id: str | None = None
    error_message: str | None = None
    elapsed_ms: float = 0.0


@dataclass(slots=True)
class ExperimentSession:
    """实验会话元信息。"""
    session_id: str
    name: str
    description: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    finished_at: datetime | None = None
    status: str = "running"
    total_steps: int = 0
    completed_steps: int = 0
    failed_steps: int = 0


@dataclass(slots=True)
class SessionSummary:
    """会话摘要，用于快速浏览。"""
    session_id: str
    name: str
    status: str
    started: datetime
    finished: datetime | None
    total_steps: int
    success_rate: float


def record_from_result(
    device_id: str, command: str, capability: str = "",
    *, raw_data: bytes | None = None, parsed_data: Any = None,
    status: str = "success", session_id: str | None = None,
    error_message: str | None = None, elapsed_ms: float = 0.0,
) -> DataRecord:
    """从执行结果构建 DataRecord。"""
    return DataRecord(
        timestamp=datetime.now(timezone.utc), device_id=device_id,
        capability=capability, command=command, raw_data=raw_data,
        parsed_data=parsed_data, status=status, session_id=session_id,
        error_message=error_message, elapsed_ms=elapsed_ms,
    )
