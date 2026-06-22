"""失败恢复策略。返回 `Step` 对象列表供 PipelineExecutor 重新执行。"""
from __future__ import annotations
from typing import Any
from .schema import PipelineDefinition, StepResult


def make_recovery_plan(
    pipeline: PipelineDefinition,
    results: list[StepResult],
) -> list[Any]:
    failed_indices = [i for i, r in enumerate(results) if not r.success]
    if not failed_indices:
        return []
    remaining = pipeline.steps[failed_indices[0]:]
    if pipeline.on_error == "skip":
        return list(remaining)
    if pipeline.on_error == "retry":
        return list(remaining[:1]) + list(remaining[:1]) + list(remaining[1:])
    return []
