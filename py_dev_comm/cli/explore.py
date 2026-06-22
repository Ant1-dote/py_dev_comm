"""labctl explore CLI 命令。"""
from __future__ import annotations
import argparse, sys, json
from ..explorer import SerialExplorer, guess_protocol

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="labctl explore", description="串口设备交互式探查")
    p.add_argument("port", nargs="?", default="", help="串口号，缺省则扫描所有")
    p.add_argument("--scan-baud", action="store_true", help="扫描波特率")
    p.add_argument("--auto-detect", action="store_true", help="全自动探测（多波特率 + 多协议帧）")
    p.add_argument("--send-hex", metavar="HEX", help="发送 HEX 帧")
    p.add_argument("--send-ascii", metavar="TEXT", help="发送 ASCII 文本")
    p.add_argument("--baud", type=int, default=9600, help="波特率（默认 9600）")
    p.add_argument("--timeout", type=float, default=1.0, help="超时秒数（默认 1.0）")
    p.add_argument("--log", metavar="FILE", help="保存探查日志到 JSON 文件")
    p.add_argument("--generate-driver", metavar="NAME", help="根据探查日志生成驱动骨架")
    p.add_argument("--json", action="store_true", help="JSON 格式输出")
    return p

def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    port = args.port
    if not port:
        from ..serial import scan_ports
        ports = scan_ports()
        if not ports:
            print("no serial ports found", file=sys.stderr)
            return 1
        if len(ports) == 1:
            port = ports[0].device
        else:
            print("available ports:")
            for i, p in enumerate(ports):
                print(f"  {i}: {p.device}  {p.description}")
            try:
                idx = int(input("select port number: ").strip())
                port = ports[idx].device
            except (ValueError, IndexError, EOFError):
                print("invalid selection", file=sys.stderr)
                return 1

    with SerialExplorer(port, baudrate=args.baud, timeout=args.timeout) as exp:
        if args.scan_baud:
            results = exp.probe_baudrates()
            if args.json:
                print(json.dumps(results, indent=2))
            else:
                for r in results:
                    print(f"  {r['baudrate']:>6} baud  |  {r['len']:>4}B  |  {r['ascii'][:60]}")
                if not results:
                    print("  (no response on any baud rate)")
            return 0

        if args.auto_detect:
            results = exp.auto_detect()
            if args.json:
                print(json.dumps(results, indent=2, default=str))
            else:
                for r in results:
                    g = r.get("guess", [{}])[0] if r.get("guess") else {}
                    print(f"  {r['baudrate']:>6}  {r['probe']:20s}  {r['len']:>4}B  proto={g.get('protocol','?'):15s}  conf={g.get('confidence',0):.2f}")
                    a = r.get("ascii", "").strip()
                    if a: print(f"  {'':>6}  {'':20s}  ascii={a[:80]}")
            return 0

        if args.send_hex:
            resp = exp.send_hex(args.send_hex)
            if args.json:
                print(json.dumps({"response_hex": resp.hex(" "), "len": len(resp), "ascii": resp.decode("ascii", errors="replace")}))
            else:
                print(f"response ({len(resp)} bytes):")
                print(f"  hex:   {resp.hex(' ')}")
                a = resp.decode("ascii", errors="replace")
                if a.strip(): print(f"  ascii: {a}")
                g = guess_protocol(resp)
                if g: print(f"  guess: {g[0]['protocol']} (conf={g[0]['confidence']:.2f})")
            return 0

        if args.send_ascii:
            resp = exp.send_ascii(args.send_ascii)
            print(f"response ({len(resp)} bytes): {resp.hex(' ')}")
            return 0

        if args.generate_driver:
            code = exp.generate_driver(args.generate_driver)
            out_path = f"device_{args.generate_driver}.py"
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(code)
            print(f"driver skeleton written to {out_path}")
            return 0

        exp.interactive()
    return 0
if __name__ == "__main__":
    sys.exit(main())
