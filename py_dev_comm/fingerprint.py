"""设备指纹定义。"""

from __future__ import annotations

from dataclasses import dataclass

from .types import SerialPortInfo


@dataclass(frozen=True, slots=True)
class DeviceFingerprint:
    """设备识别指纹。

    Args:
        protocol: 默认协议名。
        backend: 默认传输后端。
        baudrates: 探测时尝试的波特率。
        unit_ids: 探测时尝试的 Modbus 从站地址。
        description_keywords: 串口描述中的匹配关键字。
        manufacturer_keywords: 厂商字段中的匹配关键字。
        hwid_keywords: 硬件 ID 字段中的匹配关键字。
        priority: 基础优先级，越大越优先被探测。
    """

    protocol: str
    backend: str = "serial"
    baudrates: tuple[int, ...] = (9600,)
    unit_ids: tuple[int, ...] = (1,)
    description_keywords: tuple[str, ...] = ()
    manufacturer_keywords: tuple[str, ...] = ()
    hwid_keywords: tuple[str, ...] = ()
    priority: float = 0.25

    def score_port(self, port: SerialPortInfo) -> float:
        """根据串口描述计算候选分数。"""

        score = self.priority
        fields = {
            "description": (port.description or "").lower(),
            "manufacturer": (port.manufacturer or "").lower(),
            "hwid": (port.hwid or "").lower(),
        }
        if self._matches(fields["description"], self.description_keywords):
            score += 0.35
        if self._matches(fields["manufacturer"], self.manufacturer_keywords):
            score += 0.25
        if self._matches(fields["hwid"], self.hwid_keywords):
            score += 0.15
        return min(score, 1.0)

    @staticmethod
    def _matches(text: str, keywords: tuple[str, ...]) -> bool:
        """检查文本是否包含任一关键字。"""

        if not keywords:
            return False
        return any(keyword.lower() in text for keyword in keywords if keyword)
