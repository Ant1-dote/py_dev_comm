"""库内统一异常定义。"""


class DeviceCommError(Exception):
    """设备通信失败时抛出。"""


class SerialConnectionError(DeviceCommError):
    """串口打开、读写或重连失败时抛出。"""


class ProtocolError(DeviceCommError):
    """协议编码、解码或校验失败时抛出。"""


class ConfigError(DeviceCommError):
    """配置文件解析或校验失败时抛出。"""


class DriverLoadError(DeviceCommError):
    """驱动加载、注册或发现失败时抛出。"""


class DeviceNotFoundError(DeviceCommError):
    """请求的设备未在注册表或管理器中找到时抛出。"""
