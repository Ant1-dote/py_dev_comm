"""串口硬件抽象层。"""

from .connection import SerialConnection
from .port_scanner import scan_ports

__all__ = ["SerialConnection", "scan_ports"]
