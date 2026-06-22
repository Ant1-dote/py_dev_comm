"""数据存储抽象。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any

from .models import DataRecord, ExperimentSession, SessionSummary


class DataStore(ABC):
    """数据存储抽象基类。"""

    @abstractmethod
    def write(self, record: DataRecord) -> None:
        """写入一条数据记录。"""

    @abstractmethod
    def write_batch(self, records: list[DataRecord]) -> None:
        """批量写入数据记录。"""

    @abstractmethod
    def query(
        self,
        device_id: str | None = None,
        session_id: str | None = None,
        command: str | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        limit: int = 1000,
    ) -> list[DataRecord]:
        """按条件查询数据记录。"""

    @abstractmethod
    def replay_session(self, session_id: str) -> list[DataRecord]:
        """回放指定实验会话的全部记录。"""

    @abstractmethod
    def create_session(self, session: ExperimentSession) -> None:
        """创建实验会话。"""

    @abstractmethod
    def update_session(self, session: ExperimentSession) -> None:
        """更新实验会话。"""

    @abstractmethod
    def get_session(self, session_id: str) -> ExperimentSession | None:
        """获取实验会话。"""

    @abstractmethod
    def list_sessions(
        self, limit: int = 50, status: str | None = None,
    ) -> list[SessionSummary]:
        """列出实验会话摘要。"""

    @abstractmethod
    def close(self) -> None:
        """关闭存储。"""
