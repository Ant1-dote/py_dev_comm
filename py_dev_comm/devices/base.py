"""设备驱动抽象基类。"""

from __future__ import annotations

from abc import ABC, abstractmethod
from time import monotonic, sleep
from typing import Any

from ..capabilities import DeviceCapability
from ..commands import CommandRequest, CommandResult, CommandSpec
from ..fingerprint import DeviceFingerprint
from ..events import DeviceEvent, EventEmitter
from ..exceptions import DeviceCommError, SerialConnectionError
from ..log import get_logger
from ..retry import RetryPolicy
from ..transport.base import TransportBase
from ..types import DeviceConfig


class BaseDevice(ABC):
    """所有设备驱动的统一基类。"""

    device_type = "base"
    device_fingerprint: DeviceFingerprint | None = None

    def __init__(
        self,
        config: DeviceConfig,
        *,
        transport: TransportBase | None = None,
        connection: TransportBase | None = None,
        protocol: Any | None = None,
        retry_policy: RetryPolicy | None = None,
        events: EventEmitter | None = None,
    ) -> None:
        self.config = config
        self.transport = transport or connection
        self.protocol = protocol
        self.retry_policy = retry_policy or RetryPolicy()
        self.events = events or EventEmitter()
        self.logger = get_logger(self.__class__.__name__)
        self._connected = False
        self._command_specs = self._build_command_specs()

    @property
    def connection(self) -> TransportBase | None:
        """兼容旧接口的连接属性。"""

        return self.transport

    @connection.setter
    def connection(self, value: TransportBase | None) -> None:
        self.transport = value

    @property
    def name(self) -> str:
        """设备实例名。"""

        return self.config.name

    @property
    def is_connected(self) -> bool:
        """设备是否已连接。"""

        if self.transport is None:
            return self._connected
        return self.transport.is_open

    @property
    def command_specs(self) -> dict[str, CommandSpec]:
        """设备支持的命令定义。"""

        return dict(self._command_specs)

    def available_commands(self) -> tuple[str, ...]:
        """列出可执行命令。"""

        return tuple(sorted(self._command_specs))

    def capabilities(self) -> tuple[DeviceCapability, ...]:
        """返回设备能力。"""

        built = self._build_capabilities()
        if built:
            return tuple(built)
        commands = self.available_commands()
        if not commands:
            return ()
        return (DeviceCapability(name=self.device_type, commands=commands),)

    def supports(self, command: str) -> bool:
        """判断设备是否支持指定命令。"""

        return command in self._command_specs

    def connect(self) -> None:
        """建立设备连接并执行初始化。"""

        if self.transport is not None and not self.transport.is_open:
            self.transport.open()
        self._initialize()
        self._connected = True
        self.events.emit(DeviceEvent(name="connected", device=self.name))

    def disconnect(self) -> None:
        """断开设备连接。"""

        try:
            self._teardown()
        finally:
            if self.transport is not None and self.transport.is_open:
                self.transport.close()
            self._connected = False
            self.events.emit(DeviceEvent(name="disconnected", device=self.name))

    def execute(self, command: str | CommandSpec | CommandRequest, **kwargs: Any) -> Any:
        """执行设备命令。"""

        request = self._make_request(command, kwargs)
        if self.transport is not None and not self.transport.is_open:
            raise SerialConnectionError("设备尚未连接")

        policy = self._resolve_retry_policy(request)
        started = monotonic()
        last_error: Exception | None = None
        self.events.emit(
            DeviceEvent(
                name="command_start",
                device=self.name,
                payload={"command": request.name, "arguments": dict(request.arguments)},
            )
        )
        for delay in [0.0, *policy.delays()]:
            if delay:
                sleep(delay)
            try:
                value = self._execute_command(request)
                elapsed_ms = (monotonic() - started) * 1000.0
                result = CommandResult(
                    command=request.name,
                    success=True,
                    value=value,
                    elapsed_ms=elapsed_ms,
                )
                self.events.emit(
                    DeviceEvent(
                        name="command_success",
                        device=self.name,
                        payload={"command": request.name, "result": result},
                    )
                )
                return value
            except Exception as exc:  # pragma: no cover - 驱动异常由子类和测试覆盖
                last_error = exc
                self.events.emit(
                    DeviceEvent(
                        name="command_error",
                        device=self.name,
                        payload={"command": request.name, "error": exc},
                    )
                )
                self.logger.warning("命令执行失败: %s (%s)", request.name, exc)
        if last_error is not None:
            raise last_error
        raise DeviceCommError("命令执行失败")

    def call(self, command: str, *args: Any, **kwargs: Any) -> Any:
        """统一命令调用 API：device.call('set_temp', 60)。"""
        if args:
            kwargs["value"] = args[0]
        return self.execute(command, **kwargs)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)
        specs = getattr(self, "_command_specs", None)
        if specs is not None and name in specs:
            def method(**kw: Any) -> Any:
                return self.execute(name, **kw)
            return method
        raise AttributeError(f"'{type(self).__name__}' has no command '{name}'")

    def _send(self, request: bytes, *, response_size: int | None = None) -> bytes:
        """发送原始协议帧并读取响应。"""

        if self.transport is None:
            raise DeviceCommError("当前驱动未绑定串口连接")
        self.transport.write(request)
        if response_size == 0:
            return b""
        if response_size is None:
            return self.transport.read_all()
        return self.transport.read(response_size)

    def _build_command_specs(self) -> dict[str, CommandSpec]:
        """构建设备命令定义。"""

        return {}

    def _build_capabilities(self) -> tuple[DeviceCapability, ...]:
        """构建设备能力。"""

        return ()

    def probe(self) -> Any | None:
        """执行只读探测，用于自动识别设备。"""

        return None

    def _initialize(self) -> None:
        """驱动初始化钩子。"""

    def _teardown(self) -> None:
        """驱动释放钩子。"""

    @abstractmethod
    def _execute_command(self, request: CommandRequest) -> Any:
        """执行具体设备命令。"""

    def _make_request(
        self,
        command: str | CommandSpec | CommandRequest,
        arguments: dict[str, Any],
    ) -> CommandRequest:
        """标准化命令请求。"""

        if isinstance(command, CommandRequest):
            if arguments:
                raise ValueError("CommandRequest 不能再附加参数")
            return command

        if isinstance(command, CommandSpec):
            spec = command
        else:
            spec = self._command_specs.get(command)
            if spec is None:
                spec = CommandSpec(name=command)
        return CommandRequest(spec=spec, arguments=dict(arguments))

    def _resolve_retry_policy(self, request: CommandRequest) -> RetryPolicy:
        """合并命令重试策略。"""

        retries = request.spec.retries
        if retries <= 0:
            return self.retry_policy
        return RetryPolicy(
            attempts=max(retries, 1),
            delay=self.retry_policy.delay,
            backoff=self.retry_policy.backoff,
            max_delay=self.retry_policy.max_delay,
        )
