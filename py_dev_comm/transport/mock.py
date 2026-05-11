"""测试用 mock 传输。"""

from __future__ import annotations

from collections import deque
from typing import Callable

from ..types import SerialSettings
from .base import TransportBase


class MockTransport(TransportBase):
    """内存中的可编程传输后端。"""

    def __init__(self, settings: SerialSettings | None = None) -> None:
        self._settings = settings or SerialSettings(port="MOCK")
        self._is_open = False
        self._reads: deque[bytes] = deque()
        self._writes: list[bytes] = []
        self._rules: list[tuple[Callable[[bytes], bool], bytes]] = []

    @property
    def settings(self) -> SerialSettings:
        """传输配置。"""

        return self._settings

    @property
    def is_open(self) -> bool:
        """传输是否已打开。"""

        return self._is_open

    @property
    def writes(self) -> list[bytes]:
        """已写入帧记录。"""

        return list(self._writes)

    def open(self) -> None:
        """打开 mock 传输。"""

        self._is_open = True

    def close(self) -> None:
        """关闭 mock 传输。"""

        self._is_open = False

    def when_written(self, matcher: Callable[[bytes], bool], response: bytes) -> None:
        """注册写入匹配规则。"""

        self._rules.append((matcher, response))

    def queue_read(self, data: bytes) -> None:
        """预置将要读取的数据。"""

        if data:
            self._reads.append(bytes(data))

    def read(self, size: int = 1) -> bytes:
        """从预置缓冲区读取。"""

        if not self._reads:
            return b""
        if size <= 0:
            chunks = list(self._reads)
            self._reads.clear()
            return b"".join(chunks)

        remaining = size
        output = bytearray()
        while self._reads and remaining > 0:
            chunk = self._reads[0]
            take = min(len(chunk), remaining)
            output.extend(chunk[:take])
            remaining -= take
            if take == len(chunk):
                self._reads.popleft()
            else:
                self._reads[0] = chunk[take:]
                break
        return bytes(output)

    def read_all(self) -> bytes:
        """读取全部缓冲数据。"""

        return self.read(0)

    def readline(self) -> bytes:
        """读取一行缓冲数据。"""

        return self.read_all()

    def write(self, data: bytes) -> int:
        """记录写入并按规则推送响应。"""

        payload = bytes(data)
        self._writes.append(payload)
        for matcher, response in self._rules:
            if matcher(payload):
                self.queue_read(response)
                break
        return len(payload)
