"""设备驱动注册与动态加载。"""

from __future__ import annotations

import importlib
from importlib import metadata
import pkgutil
from typing import Any

from ..exceptions import DeviceNotFoundError, DriverLoadError
from ..types import DeviceConfig


class DeviceRegistry:
    """管理设备驱动类的注册表。"""

    def __init__(self) -> None:
        self._drivers: dict[str, type] = {}

    def register(self, driver_cls: type | None = None, *, name: str | None = None):
        """注册驱动类。"""

        def decorator(cls: type) -> type:
            driver_name = name or getattr(cls, "device_type", cls.__name__).lower()
            self._drivers[driver_name] = cls
            return cls

        if driver_cls is None:
            return decorator
        return decorator(driver_cls)

    def get(self, driver_name: str) -> type:
        """按名称获取驱动类。"""

        try:
            return self._drivers[driver_name]
        except KeyError as exc:
            raise DeviceNotFoundError(f"未注册的驱动: {driver_name}") from exc

    def list(self) -> list[str]:
        """列出已注册驱动名。"""

        return sorted(self._drivers)

    def items(self):
        """返回已注册驱动项视图。"""

        return self._drivers.items()

    def classes(self) -> list[type]:
        """返回全部已注册驱动类。"""

        return list(self._drivers.values())

    def discover(self, package_name: str = "py_dev_comm.drivers") -> None:
        """自动导入驱动包中的模块，并加载入口点插件。"""

        package = importlib.import_module(package_name)
        for module_info in pkgutil.iter_modules(package.__path__, package.__name__ + "."):
            try:
                importlib.import_module(module_info.name)
            except Exception as exc:  # pragma: no cover - 插件异常路径
                raise DriverLoadError(f"加载驱动失败: {module_info.name}") from exc
        self._load_entry_points()

    def _load_entry_points(self, group: str = "py_dev_comm.drivers") -> None:
        """加载第三方入口点驱动。"""

        try:
            entry_points = metadata.entry_points()
            candidates = entry_points.select(group=group)
        except AttributeError:  # pragma: no cover - 旧版 Python 兼容
            candidates = metadata.entry_points().get(group, [])  # type: ignore[call-arg]
        for entry_point in candidates:
            try:
                entry_point.load()
            except Exception as exc:  # pragma: no cover - 插件异常路径
                raise DriverLoadError(f"加载入口点驱动失败: {entry_point.name}") from exc

    def create(
        self,
        config: DeviceConfig,
        *,
        protocol: Any | None = None,
        transport: Any | None = None,
        connection: Any | None = None,
    ):
        """根据配置实例化驱动。"""

        driver_cls = self.get(config.driver)
        active_transport = transport if transport is not None else connection
        return driver_cls(config, transport=active_transport, protocol=protocol)


_DEFAULT_REGISTRY = DeviceRegistry()


def default_registry() -> DeviceRegistry:
    """返回默认驱动注册表。"""

    return _DEFAULT_REGISTRY


def register_device(driver_cls: type | None = None, *, name: str | None = None):
    """注册设备驱动的装饰器。"""

    return _DEFAULT_REGISTRY.register(driver_cls, name=name)
