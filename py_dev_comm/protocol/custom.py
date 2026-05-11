"""自定义 ASCII 与二进制协议。"""

from __future__ import annotations

from dataclasses import dataclass

from ..exceptions import ProtocolError
from .base import ProtocolBase


@dataclass(slots=True)
class CustomAsciiProtocol(ProtocolBase):
    """基于前后缀分隔的 ASCII 协议。"""

    name: str = "custom-ascii"
    prefix: str = ""
    suffix: str = "\r\n"
    encoding: str = "ascii"

    def encode(self, payload: bytes) -> bytes:
        return self.prefix.encode(self.encoding) + payload + self.suffix.encode(self.encoding)

    def decode(self, frame: bytes) -> bytes:
        prefix = self.prefix.encode(self.encoding)
        suffix = self.suffix.encode(self.encoding)
        if prefix and not frame.startswith(prefix):
            raise ProtocolError("ASCII 协议前缀不匹配")
        if suffix and not frame.endswith(suffix):
            raise ProtocolError("ASCII 协议后缀不匹配")
        start = len(prefix)
        end = len(frame) - len(suffix) if suffix else len(frame)
        return frame[start:end]


@dataclass(slots=True)
class CustomBinaryProtocol(ProtocolBase):
    """基于固定头尾的二进制协议。"""

    name: str = "custom-binary"
    header: bytes = b"\xAA\x55"
    footer: bytes = b"\x0D\x0A"

    def encode(self, payload: bytes) -> bytes:
        return self.header + payload + self.footer

    def decode(self, frame: bytes) -> bytes:
        if not frame.startswith(self.header):
            raise ProtocolError("二进制协议头部不匹配")
        if not frame.endswith(self.footer):
            raise ProtocolError("二进制协议尾部不匹配")
        return frame[len(self.header) : -len(self.footer)]
