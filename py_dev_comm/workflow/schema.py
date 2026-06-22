from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class StepResult:
    step_index: int
    step_type: str
    success: bool
    output: Any = None
    error: str | None = None
    elapsed_ms: float = 0.0
    skipped: bool = False


@dataclass(slots=True)
class CommandStep:
    type: str = "command"
    device: str = ""
    command: str = ""
    args: tuple[Any, ...] = ()
    kwargs: dict[str, Any] = field(default_factory=dict)
    timeout: float | None = None
    retries: int = 0
    description: str = ""


@dataclass(slots=True)
class DelayStep:
    type: str = "delay"
    duration: float = 1.0
    description: str = ""


@dataclass(slots=True)
class ConditionStep:
    type: str = "condition"
    device: str = ""
    command: str = ""
    operator: str = "gt"
    expected: Any = None
    then_branch: list[Any] = field(default_factory=list)
    else_branch: list[Any] = field(default_factory=list)
    description: str = ""


@dataclass(slots=True)
class LoopStep:
    type: str = "loop"
    count: int = 1
    steps: list[Any] = field(default_factory=list)
    description: str = ""


@dataclass(slots=True)
class PipelineDefinition:
    name: str = "unnamed"
    description: str = ""
    steps: list[Any] = field(default_factory=list)
    on_error: str = "abort"


Step = CommandStep | DelayStep | ConditionStep | LoopStep


def step_from_dict(data: dict) -> Step:
    t = data.get("type", "command")
    if t == "command":
        return CommandStep(device=data.get("device",""), command=data.get("cmd","") or data.get("command",""), args=tuple(data.get("args",[])), kwargs=data.get("kwargs",{}))
    if t == "delay":
        return DelayStep(duration=float(data.get("duration",1.0)))
    if t == "condition":
        return ConditionStep(device=data.get("device",""), command=data.get("command",""), operator=data.get("operator","gt"), expected=data.get("expected"), then_branch=[step_from_dict(s) for s in data.get("then",[])], else_branch=[step_from_dict(s) for s in data.get("else",[])])
    if t == "loop":
        return LoopStep(count=int(data.get("count",1)), steps=[step_from_dict(s) for s in data.get("steps",[])])
    return CommandStep(device=data.get("device",""), command=data.get("cmd","") or data.get("command",""))


def pipeline_from_dict(data: dict) -> PipelineDefinition:
    return PipelineDefinition(name=data.get("name","unnamed"), description=data.get("description",""), steps=[step_from_dict(s) for s in data.get("steps",[])], on_error=data.get("on_error","abort"))
