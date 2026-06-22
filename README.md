# py-dev-comm

通用串口设备控制库。目标是把常见串口设备的连接、协议帧、寄存器读写和复杂功能封装成稳定的 Python API。

## 核心能力

- 串口扫描、连接、关闭、自动重连。
- 协议层支持 Modbus RTU、Modbus ASCII、自定义 ASCII、自定义二进制帧。
- 插件式设备驱动，支持包扫描和 Python entry points。
- 命令对象模型：设备声明命令、能力和可调用方法。
- 统一传输层：真实串口和 mock 传输使用同一接口。
- 事件回调：连接、断开、命令开始、命令成功、命令失败。
- 重试策略：命令级和设备级重试参数。
- JSON/YAML 配置加载。

## 已内置驱动

| 驱动名 | 来源 | 协议 | 能力 |
| --- | --- | --- | --- |
| `loopback` | 测试驱动 | 无硬件 | `ping`、`echo`、`status` |
| `lcus8_relay` | 艾尔赛 LCUS-8 八路 USB 继电器 PDF | 自定义 HEX | 8 路继电器开关、状态查询 |
| `pta9b01` | PTA9B01 PT100 温度传感器设置协议 PDF | Modbus RTU | 温度、电阻、地址、波特率、上报配置 |
| `qx_do02` | QX-DO02 Product manual PDF | Modbus RTU | 二路输出、自锁、点动、延时、PWM、掉电记忆 |

## 快速扫描串口

```bash
python main.py
```

## 直接使用设备驱动

```python
from py_dev_comm import DeviceManager
from py_dev_comm.types import DeviceConfig, SerialSettings

manager = DeviceManager()
manager.load_drivers()

config = DeviceConfig(
    name="relay1",
    driver="lcus8_relay",
    serial=SerialSettings(port="COM3", baudrate=9600),
    protocol="custom",
)

relay = manager.create_device(config)
relay.connect()
relay.turn_on(1)
states = relay.read_states()
relay.disconnect()
```

## 使用简单命令

```python
temperature = manager.run("pt100", "temperature.read")
manager.run("relay1", "relay.set", channel=1, state=True)
manager.run("qx", "mode.set", channel=1, mode="pwm")
```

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

config = DeviceConfig(
    name="pt100",
    driver="pta9b01",
    serial=SerialSettings(port="MOCK"),
    protocol="modbus-rtu",
    backend="mock",
    options={"unit_id": 1},
    transport={
        "responses": [
            {
                "write_hex": protocol.read_holding_registers_request(1, 0, 1).hex(),
                "response_hex": protocol.encode(bytes.fromhex("01030200DB")).hex()
            }
        ]
    },
)

device = DeviceManager().create_device(config)
device.connect()
assert device.read_temperature() == 21.9
```

## 配置文件示例

```json
{
  "devices": [
    {
      "name": "pt100",
      "driver": "pta9b01",
      "protocol": "modbus-rtu",
      "port": "COM4",
      "serial": {
        "port": "COM4",
        "baudrate": 9600,
        "timeout": 1.0
      },
      "options": {
        "unit_id": 1
      }
    }
  ]
}
```

## 新驱动开发规范

1. 驱动文件放在 `py_dev_comm/drivers/`，命名为 `device_<设备类型>.py`。
2. 驱动类继承 `BaseDevice` 或 `ModbusRTUDevice`。
3. 使用 `@register_device` 注册驱动。
4. 实现 `_build_command_specs()` 声明命令。
5. 实现 `_execute_command()` 完成具体协议调用。
6. 对常用功能提供显式方法，例如 `read_temperature()`、`turn_on()`。

## 当前测试

```bash
.\.venv\Scripts\python.exe -m unittest
```

## 测试

```bash
python tests/test_new_modules.py
```
