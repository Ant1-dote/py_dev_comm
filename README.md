# py-dev-comm

通用串口设备控制库。将常见串口设备的连接、协议帧、寄存器读写和复杂功能封装成稳定的 Python API，同时提供陌生设备探查、工作流编排、安全防护和数据记录等工业级能力。

## 架构

```
┌─────────────────────────────────────────────┐
│  Workflow Engine     Safety Layer           │
│  Data System         CLI (labctl)           │
├─────────────────────────────────────────────┤
│  Device Abstraction Layer (Capability 建模)  │
│  Plugin Driver Registry                     │
├─────────────────────────────────────────────┤
│  Protocol Adapter Layer                     │
│  Modbus RTU/ASCII  Custom ASCII  Binary     │
├─────────────────────────────────────────────┤
│  Transport Layer                            │
│  Serial  TCP  USB HID  RS485  Mock          │
└─────────────────────────────────────────────┘
```

## 安装

```bash
uv add py-dev-comm
# 或
pip install py-dev-comm
```

## 快速开始

```python
from py_dev_comm import DeviceManager
from py_dev_comm.types import DeviceConfig, SerialSettings

manager = DeviceManager()
manager.load_drivers()

# 创建 loopback 设备（纯内存模拟，无需硬件）
config = DeviceConfig(name="dev1", driver="loopback", serial=SerialSettings(port="MOCK"), protocol="custom", backend="mock")
dev = manager.create_device(config)
dev.connect()

# 方法语法糖
result = dev.ping()            # → execute("ping")
result = dev.echo(value=42)    # → execute("echo", value=42)

# 统一 API
result = dev.call("ping")

dev.disconnect()
```

## 核心能力

| 能力 | 说明 |
|------|------|
| 串口扫描/连接/自动重连 | Transport Layer |
| 协议支持 | Modbus RTU/ASCII、自定义 ASCII、自定义二进制 |
| 设备自动识别 | 指纹+只读探针，自动匹配驱动 |
| 方法语法糖 | `device.set_temp(60)` 自动映射到 `execute()` |
| 统一调用 API | `device.call("set_temp", 60)` |
| 插件驱动 | 包扫描 + Python entry points |
| 事件系统 | 连接/断开/命令开始/成功/失败 |
| 重试策略 | 命令级和设备级 |
| JSON/YAML 配置 | 文件加载 |

## 已内置驱动

| 驱动名 | 来源 | 协议 | 能力 |
| --- | --- | --- | --- |
| `loopback` | 测试驱动 | 无硬件 | `ping`、`echo`、`status` |
| `lcus8_relay` | 艾尔赛 LCUS-8 八路 USB 继电器 | 自定义 HEX | 8 路继电器开关、状态查询 |
| `pta9b01` | PTA9B01 PT100 温度传感器 | Modbus RTU | 温度、电阻、地址、波特率、上报配置 |
| `qx_do02` | QX-DO02 继电器 | Modbus RTU | 二路输出、自锁、点动、延时、PWM |

---

## Workflow Engine（工作流引擎）

顺序执行、条件分支、循环、延时、超时保护、自动设备连接/断开。

```python
from py_dev_comm.workflow import execute_pipeline, PipelineExecutor

# 简单 pipeline（自动创建设备连接，执行完自动断开）
results = execute_pipeline([
    {"device": "heater", "cmd": "set_temp", "value": 60},
    {"device": "pump",   "cmd": "flow",     "args": [1.2]},
    {"device": "ph",     "cmd": "read"},
], devices={"heater": dev1, "pump": dev2, "ph": dev3})

# 条件分支 + 循环 + 延时
executor = PipelineExecutor({"dev": dev})
executor.execute({
    "name": "titration",
    "steps": [
        {"type": "command", "device": "dev", "cmd": "set_temp", "args": [60]},
        {"type": "delay",   "duration": 5.0},
        {"type": "loop",    "count": 3, "steps": [
            {"device": "dev", "cmd": "read_ph"},
            {"type": "delay", "duration": 1.0},
        ]},
        {"type": "condition", "device": "dev", "cmd": "read_ph",
         "operator": "gt", "expected": 7.0,
         "then": [{"device": "dev", "cmd": "add_acid", "args": [0.5]}],
         "else": [{"device": "dev", "cmd": "add_base", "args": [0.5]}]},
    ],
}, step_timeout=10.0)  # 每步超时 10s
```

---

## Safety Layer（安全层）

温度/电压/流量/压力限值校验 + 急停。支持代理模式，不破坏原始设备对象。

```python
from py_dev_comm.safety import SafetyGuard, SafetyLimits, SafetyViolation

guard = SafetyGuard(SafetyLimits(temperature_max=100.0, voltage_max=24.0))

# 直接检查
guard.check_command("heater", "set_temp", {"value": 80})    # OK
guard.check_command("heater", "set_temp", {"value": 200})   # → SafetyViolation

# 代理包装（不修改原始 device 对象）
safe_dev = guard.wrap_device(dev)
safe_dev.set_temp(200)  # → SafetyViolation

# 急停
guard.emergency_stop()
guard.check_command("any", "any", {})  # → SafetyViolation
guard.reset()
```

---

## Data System（数据系统）

统一记录所有设备数据到 SQLite，支持 JSON 序列化、实验会话管理、回放。

```python
from py_dev_comm.data import SQLiteStore, DataRecorder, DataRecord
from datetime import datetime, timezone

# 写入
store = SQLiteStore("experiments.db")
record = DataRecord(timestamp=datetime.now(timezone.utc), device_id="dev1", capability="temp", command="read", raw_data=None, parsed_data=25.5)
store.write(record)

# 查询
results = store.query(device_id="dev1", limit=10)

# 自动记录（绑定到设备事件）
recorder = DataRecorder(store)
recorder.bind_device(dev, dev.events)
session = recorder.start_session()
dev.execute("ping")
dev.execute("echo", value=42)
recorder.finish_session()

# 回放
records = store.replay_session(session.session_id)
store.close()
```

---

## SerialExplorer（未知设备探查）

面向未知固件的交互式串口探查工具。不假设协议，裸操作传输层。

```bash
# CLI 交互模式
python labctl.py explore COM4

# 自动扫波特率
python labctl.py explore COM4 --scan-baud

# 全自动探测（多波特率 × 多协议帧）
python labctl.py explore COM4 --auto-detect

# 发送 HEX 帧
python labctl.py explore COM4 --send-hex "01 03 00 00 00 01 84 0A"

# 根据探查日志生成驱动骨架
python labctl.py explore COM4 --generate-driver my_device
```

```python
from py_dev_comm import SerialExplorer
from py_dev_comm.explorer import guess_protocol

with SerialExplorer("COM4") as exp:
    rates = exp.probe_baudrates()         # 扫波特率
    resp = exp.send_hex("01 03 00 00 00 01 84 0A")
    guesses = guess_protocol(resp)         # 自动猜协议
    exp.log_to_file("probe_log.json")
```

---

## Driver Studio（驱动开发工作室）

针对已知协议类型的高效扫描工具。

### Modbus 寄存器扫描

```python
from py_dev_comm.studio import ModbusScanner

with ModbusScanner("COM4", baudrate=9600, unit_id=1) as ms:
    holding = ms.scan_holding_registers(0, 100)  # 扫描 holding 寄存器
    inputs  = ms.scan_input_registers(0, 50)     # 扫描 input 寄存器
    coils   = ms.scan_coils(0, 20)               # 扫描线圈
    print(ms.summary())
    ms.generate_register_map("regmap.json")
```

### ASCII 命令模糊测试

```python
from py_dev_comm.studio import ASCIIFuzzer

with ASCIIFuzzer("COM4", baudrate=9600) as fz:
    results = fz.fuzz()            # 自动发送 25+ 常见命令
    print(fz.summary())
    # → *IDN?    -> MyDevice v1.0
    # → TEMP?    -> 25.3
    fz.save("cmd_map.json")
```

---

## 自动识别

```python
from py_dev_comm import DeviceManager

manager = DeviceManager()
manager.load_drivers()
detected = manager.auto_detect()
for item in detected:
    print(item.port.device, item.driver, item.confidence, item.reason)
    item.close()
```

## Mock 传输测试

```python
from py_dev_comm.manager import DeviceManager
from py_dev_comm.protocol import ModbusRTUProtocol
from py_dev_comm.types import DeviceConfig, SerialSettings

protocol = ModbusRTUProtocol()
config = DeviceConfig(name="pt100", driver="pta9b01", serial=SerialSettings(port="MOCK"), protocol="modbus-rtu", backend="mock", options={"unit_id": 1}, transport={"responses": [{"write_hex": protocol.read_holding_registers_request(1, 0, 1).hex(), "response_hex": protocol.encode(bytes.fromhex("01030200DB")).hex()}]})
device = DeviceManager().create_device(config)
device.connect()
assert device.read_temperature() == 21.9
```

## 配置文件

```json
{
  "devices": [{
    "name": "pt100", "driver": "pta9b01", "protocol": "modbus-rtu",
    "port": "COM4", "serial": {"port": "COM4", "baudrate": 9600, "timeout": 1.0},
    "options": {"unit_id": 1}
  }]
}
```

## 编写自定义驱动

```python
from py_dev_comm.devices.base import BaseDevice
from py_dev_comm.devices.registry import register_device
from py_dev_comm.commands import CommandRequest, CommandSpec
from typing import Any

@register_device
class MyDevice(BaseDevice):
    device_type = "my_device"

    def _build_command_specs(self):
        return {
            "read_temp": CommandSpec(name="read_temp"),
            "read_status": CommandSpec(name="read_status"),
        }

    def _execute_command(self, request: CommandRequest) -> Any:
        if request.name == "read_temp":
            resp = self._send(bytes.fromhex("01 04 00 01 00 01 60 0A"))
            return (resp[3] << 8 | resp[4]) / 10.0
        raise ValueError(f"unknown: {request.name}")
```

如果是 Modbus 设备，可以继承 `ModbusRTUDevice` 获得 CRC 计算和协议帧构建能力。

## 测试

```bash
# 核心模块集成测试
python tests/test_new_modules.py

# 全量测试
python -m unittest
```

## 项目结构

```
py_dev_comm/
├── transport/       # 传输层（Serial / Mock）
├── protocol/        # 协议层（Modbus RTU/ASCII / Custom）
├── devices/         # 设备抽象层（BaseDevice + Capability 建模）
│   ├── base.py      #   → call() / __getattr__ 语法糖
│   └── registry.py  #   → 插件注册与发现
├── drivers/         # 内置驱动
├── data/            # 数据系统（SQLite + JSON 序列化）
├── workflow/        # 工作流引擎（PipelineExecutor）
├── safety/          # 安全层（限值校验 + 急停）
├── explorer/        # 未知设备探查器（SerialExplorer）
├── studio/          # 驱动开发工作室（ModbusScanner / ASCIIFuzzer）
├── cli/             # CLI 命令
└── tests/           # 集成测试
labctl.py            # CLI 入口
```

## 许可证

MIT

---
*py-dev-comm — 通用串口设备控制库。支持 v0.2+*
