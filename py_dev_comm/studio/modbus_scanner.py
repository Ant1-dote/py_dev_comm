"""Modbus 寄存器扫描器 — 发现未知设备的寄存器映射。"""
from __future__ import annotations
import json, time
from typing import Any
from ..serial import SerialConnection
from ..types import SerialSettings
from ..protocol.modbus_rtu import ModbusRTUProtocol
from ..log import get_logger

FUNC_MAP: dict[str, tuple[int, int, str]] = {
    "coils": (1, 0x01, "bit"), "discrete_inputs": (2, 0x02, "bit"),
    "holding_registers": (3, 0x03, "word"), "input_registers": (4, 0x04, "word"),
}

class ModbusScanner:
    def __init__(self, port: str, baudrate: int = 9600, unit_id: int = 1, timeout: float = 1.0) -> None:
        self.settings = SerialSettings(port=port, baudrate=baudrate, timeout=timeout, write_timeout=timeout)
        self.unit_id = unit_id
        self.protocol = ModbusRTUProtocol()
        self.conn: SerialConnection | None = None
        self.results: dict[str, dict[int, Any]] = {k: {} for k in FUNC_MAP}
        self.logger = get_logger(self.__class__.__name__)
    def open(self) -> bool:
        try:
            self.conn = SerialConnection(self.settings)
            self.conn.open()
            return True
        except Exception as e:
            self.logger.error("open: %s", e)
            return False
    def close(self) -> None:
        if self.conn:
            try: self.conn.close()
            except: pass
            self.conn = None
    def _read(self, func_code: int, addr: int, count: int = 1) -> bytes | None:
        if not self.conn: raise RuntimeError("not open")
        if func_code == 0x03:
            req = self.protocol.read_holding_registers_request(self.unit_id, addr, count)
        elif func_code == 0x04:
            req = self.protocol.read_input_registers_request(self.unit_id, addr, count)
        elif func_code == 0x01:
            req = bytes([self.unit_id, func_code, addr >> 8, addr & 0xFF, count >> 8, count & 0xFF])
            req += self.protocol.calculate_crc(req)
        elif func_code == 0x02:
            req = bytes([self.unit_id, func_code, addr >> 8, addr & 0xFF, count >> 8, count & 0xFF])
            req += self.protocol.calculate_crc(req)
        else:
            return None
        try:
            self.conn.write(req)
            time.sleep(0.05)
            resp_size = {0x01: 5 + count // 8, 0x02: 5 + count // 8, 0x03: 5 + count * 2, 0x04: 5 + count * 2}.get(func_code, 8)
            resp = self.conn.read(resp_size)
            if len(resp) >= 3 and resp[0] == self.unit_id and resp[1] == func_code:
                return resp
            if len(resp) >= 3 and resp[0] == self.unit_id and resp[1] == func_code + 0x80:
                return None
            return None
        except Exception:
            return None
    def scan_holding_registers(self, start: int = 0, end: int = 100) -> dict[int, int]:
        return self._scan_range("holding_registers", 0x03, start, end, self._parse_word)
    def scan_input_registers(self, start: int = 0, end: int = 100) -> dict[int, int]:
        return self._scan_range("input_registers", 0x04, start, end, self._parse_word)
    def scan_coils(self, start: int = 0, end: int = 100) -> dict[int, bool]:
        return self._scan_range("coils", 0x01, start, end, self._parse_bit)
    def scan_discrete_inputs(self, start: int = 0, end: int = 100) -> dict[int, bool]:
        return self._scan_range("discrete_inputs", 0x02, start, end, self._parse_bit)
    def _scan_range(self, name: str, fc: int, start: int, end: int, parser) -> dict:
        found: dict = {}
        batch = 10
        for base in range(start, end, batch):
            count = min(batch, end - base)
            resp = self._read(fc, base, count)
            if resp is None: continue
            for i in range(count):
                val = parser(resp, 3 + i * (2 if fc in (0x03, 0x04) else 0))
                if val is not None:
                    found[base + i] = val
            if base % 20 == 0:
                self.logger.info("  %s @%d: %d found", name, base, len(found))
        self.results[name] = found
        return found
    def _parse_word(self, data: bytes, offset: int) -> int | None:
        if offset + 2 > len(data): return None
        return (data[offset] << 8) | data[offset + 1]
    def _parse_bit(self, data: bytes, offset: int) -> bool | None:
        byte_idx = 3 + offset // 8
        bit_idx = offset % 8
        if byte_idx >= len(data): return None
        return bool(data[byte_idx] & (1 << bit_idx))
    def scan_all(self) -> dict[str, dict]:
        self.scan_holding_registers()
        self.scan_input_registers()
        self.scan_coils()
        self.scan_discrete_inputs()
        return self.results
    def summary(self) -> str:
        lines: list[str] = []
        for name, regs in self.results.items():
            active = [a for a, v in regs.items() if v not in (0, False, None)]
            lines.append(f"  {name}: {len(regs)} responsive, {len(active)} non-zero")
            if active:
                vals = ", ".join(f"R{a}={v}" for a, v in list(regs.items())[:8])
                lines.append(f"    sample: {vals}")
        return "\n".join(lines)
    def generate_register_map(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.results, f, indent=2, default=str)
        print(f"register map saved: {path}")
    def __enter__(self):
        self.open(); return self
    def __exit__(self, *a):
        self.close()
