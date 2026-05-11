"""传输层抽象。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class TransportBase(ABC):
    """串口或测试传输的统一接口。"""

    @property
    @abstractmethod
    def is_open(self) -> bool:
        """传输通道是否已打开。"""

    @property
    def settings(self) -> Any:
        """传输配置。"""

        return None

    @abstractmethod
    def open(self) -> None:
        """打开传输通道。"""

    @abstractmethod
    def close(self) -> None:
        """关闭传输通道。"""

    @abstractmethod
    def read(self, size: int = 1) -> bytes:
        """读取指定字节数。"""

    def read_all(self) -> bytes:
        """读取全部可用数据。"""

        return self.read(0)

    def readline(self) -> bytes:
        """读取一行数据。"""

        return self.read_all()

    @abstractmethod
    def write(self, data: bytes) -> int:
        """写入数据。"""
