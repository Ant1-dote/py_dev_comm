#!/usr/bin/env python3
"""labctl CLI — 串口设备控制与探索。"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from py_dev_comm.cli.explore import main as explore_main

def main() -> int:
    if len(sys.argv) < 2:
        print("usage: labctl explore <port> [options]", file=sys.stderr)
        print("       labctl explore --help", file=sys.stderr)
        return 1
    cmd = sys.argv[1]
    rest = sys.argv[2:]
    if cmd == "explore":
        return explore_main([cmd] + rest)
    print(f"unknown command: {cmd}", file=sys.stderr)
    return 1

if __name__ == "__main__":
    sys.exit(main())
