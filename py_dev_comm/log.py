"""日志初始化与获取工具。"""

from __future__ import annotations

import logging
from typing import Any


def configure_logging(
    *,
    level: int = logging.INFO,
    debug_frame: bool = False,
) -> logging.Logger:
    """配置库级日志器。

    Args:
        level: 日志等级。
        debug_frame: 是否启用更细粒度的协议报文日志。
    Returns:
        已配置的根日志器。
    """

    logger = logging.getLogger("py_dev_comm")
    logger.setLevel(level)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        )
        logger.addHandler(handler)
    logger.propagate = False
    logger.debug_frame = debug_frame  # type: ignore[attr-defined]
    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """获取库内日志器。"""

    base = "py_dev_comm"
    return logging.getLogger(base if not name else f"{base}.{name}")
