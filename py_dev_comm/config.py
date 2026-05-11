"""配置文件读取与转换。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .exceptions import ConfigError
from .types import DeviceConfig


def load_mapping(path: str | Path) -> dict[str, Any]:
    """读取 JSON 或 YAML 配置文件。"""

    config_path = Path(path)
    if not config_path.exists():
        raise ConfigError(f"配置文件不存在: {config_path}")

    suffix = config_path.suffix.lower()
    if suffix in {".json", ""}:
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ConfigError(f"JSON 配置解析失败: {config_path}") from exc
        if not isinstance(data, dict):
            raise ConfigError("配置文件顶层必须是对象")
        return data

    if suffix in {".yaml", ".yml"}:
        try:
            import yaml  # type: ignore
        except ModuleNotFoundError as exc:
            raise ConfigError("未安装 PyYAML，无法读取 YAML 配置") from exc
        try:
            data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        except Exception as exc:  # pragma: no cover - YAML 解析错误路径
            raise ConfigError(f"YAML 配置解析失败: {config_path}") from exc
        if not isinstance(data, dict):
            raise ConfigError("配置文件顶层必须是对象")
        return data

    raise ConfigError(f"不支持的配置格式: {config_path.suffix}")


def load_device_configs(path: str | Path) -> list[DeviceConfig]:
    """从配置文件构建设备配置列表。"""

    config_path = Path(path)
    mapping = load_mapping(config_path)
    devices = mapping.get("devices", [])
    if not isinstance(devices, list):
        raise ConfigError("devices 字段必须是数组")
    if not all(isinstance(item, dict) for item in devices):
        raise ConfigError("devices 数组元素必须是对象")
    return [DeviceConfig.from_mapping(item, config_path=config_path) for item in devices]
