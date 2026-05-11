"""本地可用串口扫描。"""

from __future__ import annotations

from ..exceptions import SerialConnectionError
from ..types import SerialPortInfo


def scan_ports() -> list[SerialPortInfo]:
    """扫描当前主机可用串口。"""

    try:
        from serial.tools import list_ports
    except ModuleNotFoundError as exc:
        raise SerialConnectionError("未安装 pyserial，无法扫描串口") from exc

    ports: list[SerialPortInfo] = []
    for item in list_ports.comports():
        ports.append(
            SerialPortInfo(
                device=item.device,
                description=item.description or "",
                hwid=item.hwid or "",
                manufacturer=getattr(item, "manufacturer", None),
                serial_number=getattr(item, "serial_number", None),
                vid=getattr(item, "vid", None),
                pid=getattr(item, "pid", None),
            )
        )
    return ports
