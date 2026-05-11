"""协议抽象接口。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class ProtocolBase(ABC):
    """协议基类。"""

    name = "base"

    @abstractmethod
    def encode(self, payload: bytes) -> bytes:
        """将协议有效载荷编码为帧。"""

    @abstractmethod
    def decode(self, frame: bytes) -> bytes:
        """将协议帧解码为有效载荷。"""

    def encode_text(self, text: str, encoding: str = "ascii") -> bytes:
        """将文本编码为协议字节流。"""

        return self.encode(text.encode(encoding))

    def decode_text(self, frame: bytes, encoding: str = "ascii") -> str:
        """将协议字节流解码为文本。"""

        return self.decode(frame).decode(encoding)

    def describe(self) -> dict[str, Any]:
        """返回协议摘要。"""

        return {"name": self.name}
