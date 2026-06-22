"""Driver Studio - 统一驱动工作台。"""
from ..studio.modbus_scanner import ModbusScanner
from ..studio.ascii_fuzzer import ASCIIFuzzer
class DriverStudio:
    def __init__(s, port, baud=9600, timeout=1.0):
        s.port, s.baud, s.timeout = port, baud, timeout
        s.results = {}
    def discover(s):
        from ..explorer import SerialExplorer, guess_protocol as gp
        with SerialExplorer(s.port, s.baud, s.timeout) as e:
            r = e.probe_baudrates()
            if not r: return {}
            s.baud = r[0]["baudrate"]
            resp = bytes.fromhex(r[0]["hex"].replace(" ",""))
            s.results = {"baud":r[0],"guess":gp(resp)[0] if gp(resp) else {}}
            e.log_to_file("_discovery.json")
        return s.results
    def scan(s):
        s.discover()
        pg = s.results.get("guess",{}).get("protocol","")
        if "modbus" in pg.lower():
            with ModbusScanner(s.port,s.baud,timeout=s.timeout) as m:
                m.scan_all(); s.results["registers"]=m.results; m.generate_register_map("_regmap.json")
        elif "ascii" in pg.lower():
            with ASCIIFuzzer(s.port,s.baud,s.timeout) as f:
                f.fuzz(); s.results["cmds"]=f.results; f.save("_cmds.json")
        else:
            with ASCIIFuzzer(s.port,s.baud,s.timeout) as f:
                f.fuzz(); s.results["cmds"]=f.results
                if f.results: f.save("_cmds.json")
        return s.results
    def gen_driver(s, name=""):
        name=name or f"dev_{s.port.lower().replace('com','')}"
        cmds=[]
        if "registers" in s.results:
            for rt,rv in s.results["registers"].items():
                for a in list(rv.keys())[:5]: cmds.append(f"read_{rt}_{a}")
        if "cmds" in s.results:
            for r in s.results["cmds"][:10]:
                cmds.append(r["cmd"].strip().rstrip("\r\n").lower()[:20])
        return s._skel(name,cmds)
    def _skel(s, name, cmds):
        import pathlib; t=pathlib.Path(__file__).parent/"driver_template.py"
        sn=f"device_{name}.py"
        with open(sn,"w") as f:
            f.write(f"from py_dev_comm.devices.base import BaseDevice\n")
            f.write(f"from py_dev_comm.devices.registry import register_device\n")
            f.write(f"from py_dev_comm.commands import CommandRequest, CommandSpec\n\n")
            f.write(f"@register_device\nclass {name.title()}Device(BaseDevice):\n")
            f.write(f"    device_type='{name}'\n")
            f.write(f"    def _build_command_specs(self):\n        return {\n")
            for c in cmds[:8]: f.write(f"            '{c}': CommandSpec(name='{c}'),\n")
            f.write(f"        }\n")
            f.write(f"    def _execute_command(self, r: CommandRequest):\n")
            f.write(f"        # TODO\n        raise ValueError(f'unknown: {r.name}')\n")
        return sn
    def run(s, name=""):
        s.scan(); p=s.gen_driver(name); print(f"driver: {p}"); return p
    def __enter__(s): return s
    def __exit__(s,*a): pass
