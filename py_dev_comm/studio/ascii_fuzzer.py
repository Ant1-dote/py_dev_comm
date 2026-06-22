"""ASCII 命令模糊测试器。"""
from __future__ import annotations
import json, time
from typing import Any
from ..serial import SerialConnection
from ..types import SerialSettings
from ..log import get_logger
PROBE_CMDS = [
    "*IDN?\r\n", "VERSION\r\n", "STATUS\r\n", "HELP\r\n",
    "READ\r\n", "GET\r\n", "DATA\r\n", "MEAS?\r\n", "SENS?\r\n",
    "INIT\r\n", "START\r\n", "STOP\r\n", "RESET\r\n", "ECHO\r\n", "PING\r\n",
    "MODE?\r\n", "TEMP?\r\n", "VOLT?\r\n", "CURR?\r\n", "PRES?\r\n", "FLOW?\r\n", "PH?\r\n",
    "ADDR?\r\n", "BAUD?\r\n", "ALARM?\r\n",
]
class ASCIIFuzzer:
    def __init__(self, port: str, baudrate: int = 9600, timeout: float = 1.0) -> None:
        self.settings = SerialSettings(port=port, baudrate=baudrate, timeout=timeout, write_timeout=timeout)
        self.conn: SerialConnection | None = None
        self.results: list[dict[str, Any]] = []
        self.logger = get_logger(self.__class__.__name__)
    def open(self) -> bool:
        try:
            self.conn = SerialConnection(self.settings); self.conn.open(); return True
        except Exception as e: self.logger.error("open: %s", e); return False
    def close(self) -> None:
        if self.conn:
            try: self.conn.close()
            except: pass
            self.conn = None
    def send(self, text: str) -> bytes:
        if not self.conn: raise RuntimeError("not open")
        self.conn.write(text.encode("ascii",errors="replace"))
        time.sleep(0.1)
        return self.conn.read_all()
    def try_cmd(self, cmd: str) -> dict:
        resp = self.send(cmd)
        return {"cmd":cmd.strip(),"len":len(resp),"hex":resp.hex(" "),"ascii":resp.decode("ascii",errors="replace").strip()}
    def fuzz(self) -> list[dict]:
        for c in PROBE_CMDS:
            r = self.try_cmd(c)
            if r["len"]: self.results.append(r)
        for base in ["AT\r\n","ATI\r\n","AT+GMR\r\n","AT+CWJAP?\r\n"]:
            r = self.try_cmd(base)
            if r["len"]: self.results.append(r)
        self.logger.info("fuzz done: %d/%d responsive", len(self.results), len(PROBE_CMDS))
        return self.results
    def summary(self) -> str:
        lines = [f"  responsive: {len(self.results)}"]
        for r in self.results[:20]:
            lines.append(f"    {r['cmd'][:24]:24s}  ->  {r['ascii'][:60]}")
        if len(self.results) > 20: lines.append(f"    ... +{len(self.results)-20}")
        return "\n".join(lines)
    def save(self, path: str) -> None:
        with open(path,"w",encoding="utf-8") as f: json.dump(self.results,f,indent=2,default=str)
        print(f"saved: {path}")
    def __enter__(self):
        self.open(); return self
    def __exit__(self, *a):
        self.close()
