"""串口设备交互式探查器。"""
from __future__ import annotations
import json, time, re
from datetime import datetime, timezone
from typing import Any
from ..serial import SerialConnection
from ..types import SerialSettings
from ..log import get_logger
BAUD_RATES = [1200, 2400, 4800, 9600, 14400, 19200, 38400, 57600, 115200]
PROBE_PAYLOADS = {
    "modbus-rtu-01": bytes.fromhex("01 05 00 00 FF 00 8C 3A"),
    "modbus-rtu-02": bytes.fromhex("01 03 00 00 00 01 84 0A"),
    "modbus-ascii": b":01050000FF008C3A\r\n",
    "ascii-idn": b"*IDN?\r\n",
    "ascii-ver": b"VERSION\r\n",
    "generic-cr": b"\r\n",
    "generic-wake": b"\x00\x00\x00\x00\x00\x00",
    "echo-test": b"ECHO\r\n",
}
def guess_protocol(data: bytes) -> list[dict]:
    if not data: return []
    n, p = len(data), sum(32 <= b <= 126 for b in data) / max(len(data), 1)
    r: list[dict] = []
    if n >= 3 and data[:1] in (b"\x01", b"\x02", b"\x03", b"\x10"):
        r.append({"protocol":"modbus-rtu","confidence":0.7})
    if n >= 3 and data[:1] == b":" and data[-2:] == b"\r\n":
        r.append({"protocol":"modbus-ascii","confidence":0.8})
    if p > 0.85 and n > 3:
        t = data.decode("ascii",errors="replace").lower()
        c = 0.85 if any(k in t for k in ("ok","done","error","version","idn")) else 0.5
        r.append({"protocol":"ascii","confidence":c})
    if 0.3 < p < 0.85 and n > 5:
        r.append({"protocol":"binary-custom","confidence":0.4})
    r.sort(key=lambda x:-x["confidence"])
    return r
class SerialExplorer:
    def __init__(self, port: str, baudrate: int = 9600, timeout: float = 1.0) -> None:
        self.port, self.baudrate, self.timeout = port, baudrate, timeout
        self.conn: SerialConnection | None = None
        self.log: list[dict[str,Any]] = []
        self.logger = get_logger(self.__class__.__name__)
    def open(self) -> bool:
        try:
            if self.conn: self.close()
            s = SerialSettings(port=self.port, baudrate=self.baudrate, timeout=self.timeout, write_timeout=self.timeout)
            self.conn = SerialConnection(s)
            self.conn.open()
            self._log("open", f"port={self.port} baud={self.baudrate}")
            return True
        except Exception as e:
            self.logger.error("open: %s", e)
            return False
    def close(self) -> None:
        if self.conn:
            try: self.conn.close()
            except: pass
            self.conn = None
    def send_raw(self, data: bytes, label: str = "") -> bytes:
        if not self.conn: raise RuntimeError("call .open() first")
        self.conn.write(data)
        time.sleep(max(self.timeout * 0.5, 0.05))
        resp = self.conn.read_all()
        self._log(label or "tx", data.hex(" "), resp.hex(" ") if resp else "")
        return resp
    def send_hex(self, hex_str: str) -> bytes:
        return self.send_raw(bytes.fromhex(re.sub(r"[^0-9a-fA-F]","",hex_str)), "hex")
    def send_ascii(self, text: str, term: str = "\r\n") -> bytes:
        return self.send_raw(text.encode("ascii",errors="replace") + term.encode(), "ascii")
    def probe_baudrates(self) -> list[dict]:
        results, orig = [], self.baudrate
        for baud in BAUD_RATES:
            try:
                self.baudrate = baud
                if self.conn: self.close()
                if not self.open(): continue
                resp = self.send_raw(PROBE_PAYLOADS["generic-cr"], f"probe@{baud}")
                if resp:
                    r = resp.decode("ascii",errors="replace").strip()
                    results.append({"baudrate":baud,"len":len(resp),"hex":resp.hex(" "),"ascii":r})
            except: continue
        self.baudrate = orig
        if self.conn: self.close()
        self._log("baud-scan", f"found {len(results)} rates: {[r['baudrate'] for r in results]}")
        return results
    def _log(self, label: str, detail: str, resp: str = "") -> None:
        e: dict[str,Any] = {"ts": datetime.now(timezone.utc).isoformat(), "label": label, "detail": detail}
        if resp: e["response"] = resp
        self.log.append(e)
    def log_to_file(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"port":self.port,"baudrate":self.baudrate,"session":self.log}, f, indent=2, default=str)
        print(f"saved: {path}")
    def auto_detect(self) -> list[dict]:
        combined = []
        for br in self.probe_baudrates():
            self.baudrate = br["baudrate"]
            if not self.open(): continue
            for name,probe in PROBE_PAYLOADS.items():
                resp = self.send_raw(probe, f"auto-{name}@{br['baudrate']}")
                if resp:
                    combined.append({"baudrate":br["baudrate"],"probe":name,"len":len(resp),"hex":resp.hex(" "),"ascii":resp.decode("ascii",errors="replace"),"guess":guess_protocol(resp)})
            self.close()
        return combined
    def generate_driver(self, name: str) -> str:
        lines: list[str] = []
        def w(s: str = "") -> None: lines.append(s)
        w("from __future__ import annotations")
        w("from typing import Any")
        w("from py_dev_comm.devices.base import BaseDevice")
        w("from py_dev_comm.devices.registry import register_device")
        w("from py_dev_comm.commands import CommandRequest, CommandSpec")
        w("")
        w("@register_device")
        w(f"class {name.title().replace('_','')}Device(BaseDevice):")
        w(f"    device_type = '{name}'")
        w("")
        w("    def _build_command_specs(self):")
        w("        return {")
        cmds = set()
        for e in self.log:
            lbl = e.get("label","")
            for prefix in ("hex","ascii","probe","auto-"):
                if lbl.startswith(prefix):
                    cn = lbl.replace("auto-","").split("@")[0].replace("-","_")
                    cmds.add(cn)
        for c in sorted(cmds)[:10]:
            w(f"            '{c}': CommandSpec(name='{c}'),")
        if not cmds: w("            'cmd_01': CommandSpec(name='cmd_01'),")
        w("        }")
        w("")
        w("    def _execute_command(self, request: CommandRequest) -> Any:")
        for c in sorted(cmds)[:3]:
            w(f"        if request.name == '{c}':")
            w(f"            resp = self._send(bytes.fromhex('01 03 00 00 00 01 84 0A'))")
            w(f"            return resp")
        w("        raise ValueError(f'unknown cmd: {{request.name}}')")
        w("")
        return "\n".join(lines)
    def __enter__(self):
        self.open(); return self
    def __exit__(self, *a):
        self.close()
