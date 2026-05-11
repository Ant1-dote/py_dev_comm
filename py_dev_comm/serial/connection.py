"""串口连接管理。"""

from __future__ import annotations

from dataclasses import replace
import threading
from typing import Any

from ..exceptions import SerialConnectionError
from ..log import get_logger
from ..transport.base import TransportBase
from ..types import SerialSettings


def _resolve_bytesize(value: int) -> int:
    return value


def _resolve_parity(value: str) -> str:
    value = value.upper()
    if value not in {"N", "E", "O", "M", "S"}:
        raise SerialConnectionError(f"不支持的校验位: {value}")
    return value


def _resolve_stopbits(value: float) -> float:
    if value not in {1, 1.5, 2}:
        raise SerialConnectionError(f"不支持的停止位: {value}")
    return value


class SerialConnection(TransportBase):
    """封装 pyserial 的串口连接对象。

    Args:
        settings: 串口参数。
        auto_reconnect: 写入失败时是否自动重连一次。
        logger_name: 日志器名称后缀。
    """

    def __init__(
        self,
        settings: SerialSettings,
        *,
        auto_reconnect: bool = True,
        logger_name: str | None = None,
    ) -> None:
        self._settings = settings
        self._auto_reconnect = auto_reconnect
        self._serial: Any = None
        self._lock = threading.RLock()
        self._logger = get_logger(logger_name or self.__class__.__name__)

    @property
    def settings(self) -> SerialSettings:
        """当前串口参数。"""

        return self._settings

    @property
    def is_open(self) -> bool:
        """当前连接是否打开。"""

        return bool(self._serial and getattr(self._serial, "is_open", False))

    def open(self) -> None:
        """打开串口。"""

        with self._lock:
            if self.is_open:
                return
            try:
                import serial
            except ModuleNotFoundError as exc:
                raise SerialConnectionError("未安装 pyserial，无法打开串口") from exc

            self._serial = serial.Serial(
                port=self._settings.port,
                baudrate=self._settings.baudrate,
                bytesize=_resolve_bytesize(self._settings.bytesize),
                parity=_resolve_parity(self._settings.parity),
                stopbits=_resolve_stopbits(self._settings.stopbits),
                timeout=self._settings.timeout,
                write_timeout=self._settings.write_timeout,
                xonxoff=self._settings.xonxoff,
                rtscts=self._settings.rtscts,
                dsrdtr=self._settings.dsrdtr,
            )
            self._logger.info("串口已打开: %s", self._settings.port)

    def close(self) -> None:
        """关闭串口。"""

        with self._lock:
            if self._serial is None:
                return
            try:
                self._serial.close()
            finally:
                self._serial = None
                self._logger.info("串口已关闭: %s", self._settings.port)

    def reopen(self) -> None:
        """关闭后重新打开串口。"""

        self.close()
        self.open()

    def read(self, size: int = 1) -> bytes:
        """读取指定字节数。"""

        with self._lock:
            self._ensure_open()
            try:
                return self._serial.read(size)
            except Exception as exc:  # pragma: no cover - 依赖底层串口实现
                raise SerialConnectionError("串口读取失败") from exc

    def read_all(self) -> bytes:
        """读取当前缓冲区中的全部字节。"""

        with self._lock:
            self._ensure_open()
            try:
                return self._serial.read_all()
            except Exception as exc:  # pragma: no cover - 依赖底层串口实现
                raise SerialConnectionError("串口读取失败") from exc

    def readline(self) -> bytes:
        """读取一行数据。"""

        with self._lock:
            self._ensure_open()
            try:
                return self._serial.readline()
            except Exception as exc:  # pragma: no cover
                raise SerialConnectionError("串口读取失败") from exc

    def write(self, data: bytes) -> int:
        """写入一段字节流。"""

        with self._lock:
            self._ensure_open()
            try:
                written = self._serial.write(data)
                self._serial.flush()
                return int(written)
            except Exception as exc:
                if self._auto_reconnect:
                    self._logger.warning("串口写入失败，尝试自动重连")
                    self.reopen()
                    try:
                        written = self._serial.write(data)
                        self._serial.flush()
                        return int(written)
                    except Exception as retry_exc:
                        raise SerialConnectionError("串口写入失败且重连失败") from retry_exc
                raise SerialConnectionError("串口写入失败") from exc

    def update_settings(self, **changes: Any) -> None:
        """更新串口参数，下次 open() 时生效。"""

        self._settings = replace(self._settings, **changes)

    def _ensure_open(self) -> None:
        if not self.is_open:
            raise SerialConnectionError("串口尚未打开")
