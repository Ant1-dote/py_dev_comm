"""项目入口示例。"""

from __future__ import annotations

from py_dev_comm import DeviceManager
from py_dev_comm.exceptions import SerialConnectionError


def main() -> None:
    """扫描本机串口并打印结果。"""

    manager = DeviceManager()
    manager.load_drivers()
    print("已注册驱动:", ", ".join(manager.list_drivers()) or "无")
    try:
        ports = manager.scan_ports()
    except SerialConnectionError as exc:
        print(f"串口扫描失败: {exc}")
        return
    if not ports:
        print("未发现可用串口")
        return
    for port in ports:
        print(f"{port.device} | {port.description} | {port.hwid}")


if __name__ == "__main__":
    main()
