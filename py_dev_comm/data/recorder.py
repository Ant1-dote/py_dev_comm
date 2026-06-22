"""自动数据记录器。"""

from __future__ import annotations

from typing import Any

from .models import DataRecord, ExperimentSession, record_from_result
from .store import DataStore
from ..events import DeviceEvent


class DataRecorder:
    """自动监听设备事件并写入数据存储。"""

    def __init__(self, store: DataStore, session: ExperimentSession | None = None) -> None:
        self.store = store
        self.session = session

    def on_device_event(self, event: DeviceEvent) -> None:
        """事件回调：自动记录命令执行结果。"""
        payload = event.payload
        result_obj = payload.get("result")
        elapsed = result_obj.elapsed_ms if result_obj is not None and hasattr(result_obj, "elapsed_ms") else 0.0
        record = record_from_result(
            device_id=event.device,
            command=payload.get("command", ""),
            capability=payload.get("capability", ""),
            parsed_data=payload.get("result"),
            status="success" if event.name == "command_success" else "error",
            error_message=str(payload.get("error", "")) if event.name == "command_error" else None,
            session_id=self.session.session_id if self.session else None,
            elapsed_ms=elapsed,
        )
        self.store.write(record)

    def bind_device(self, device: Any, event_emitter: Any) -> None:
        """绑定到设备的事件发射器。"""
        for evt_name in ("command_success", "command_error"):
            event_emitter.on(evt_name, self.on_device_event)

    def start_session(self) -> ExperimentSession:
        """开始新的实验会话。"""
        session = ExperimentSession(
            session_id=f"sess_{id(self):x}",
            name=self.session.name if self.session else "auto",
        )
        self.session = session
        self.store.create_session(session)
        return session

    def finish_session(self, status: str = "completed") -> None:
        """结束当前实验会话。"""
        if self.session is None:
            return
        self.session.status = status
        self.store.update_session(self.session)

    def close(self) -> None:
        """关闭记录器。"""
        self.store.close()
