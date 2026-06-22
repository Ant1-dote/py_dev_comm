"""Pipeline 执行引擎。"""
from __future__ import annotations
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from typing import Any
from .schema import PipelineDefinition, StepResult, step_from_dict, pipeline_from_dict
from ..log import get_logger
from ..exceptions import SerialConnectionError
class PipelineContext:
    def __init__(self, devices: dict[str, Any]) -> None:
        self.devices = devices
        self.results: list[StepResult] = []
        self.variables: dict[str, Any] = {}
        self.should_abort = False
        self.current_step = 0
    def get_device(self, name: str) -> Any:
        if name in self.devices: return self.devices[name]
        raise KeyError(f"Pipeline device not found: {name}")
class PipelineExecutor:
    def __init__(self, devices: dict[str, Any] | None = None) -> None:
        self.devices: dict[str, Any] = {}
        if devices: self.devices.update(devices)
        self._connected_by: set[str] = set()
        self.logger = get_logger(self.__class__.__name__)
    def add_device(self, name: str, device: Any) -> None:
        self.devices[name] = device
    def execute(self, pipeline, session_name="", step_timeout=None):
        if isinstance(pipeline, list):
            from .schema import PipelineDefinition as PD
            pipeline = PD(name=session_name or "inline", steps=[step_from_dict(s) for s in pipeline])
        elif isinstance(pipeline, dict):
            pipeline = pipeline_from_dict(pipeline)
        ctx = PipelineContext(self.devices)
        self._connected_by.clear()
        self.logger.info("Pipeline: %s (%d steps)", pipeline.name, len(pipeline.steps))
        for i, step in enumerate(pipeline.steps):
            if ctx.should_abort: break
            r = self._run_step(ctx, step, i, step_timeout)
            ctx.results.append(r)
        for name in list(self._connected_by):
            try: self.devices[name].disconnect()
            except Exception: pass
        return ctx.results
    def _run_step(self, ctx, step, index, timeout):
        if timeout is None or timeout <= 0:
            return self._exec_step(ctx, step, index)
        with ThreadPoolExecutor(max_workers=1) as pool:
            fut = pool.submit(self._exec_step, ctx, step, index)
            try: return fut.result(timeout=timeout)
            except TimeoutError:
                ctx.should_abort = True
                return StepResult(step_index=index, step_type=getattr(step,"type","command"), success=False, error=f"Timeout {timeout}s", elapsed_ms=timeout*1000.0)
    def _exec_step(self, ctx, step, index):
        start = time.monotonic()
        try:
            result = self._dispatch(step, ctx)
            el = (time.monotonic()-start)*1000.0
            return StepResult(step_index=index, step_type=getattr(step,"type","command"), success=True, output=result, elapsed_ms=el)
        except Exception as e:
            el = (time.monotonic()-start)*1000.0
            return StepResult(step_index=index, step_type=getattr(step,"type","command"), success=False, error=str(e), elapsed_ms=el)
    def _dispatch(self, step, ctx):
        t = getattr(step,"type","") or (step.get("type","") if isinstance(step,dict) else "command")
        if t=="delay":
            d = float(getattr(step,"duration",1.0) or step.get("duration",1.0))
            time.sleep(d)
            return {"delayed":d}
        if t=="loop": return self._exec_loop(step,ctx)
        if t=="condition": return self._exec_condition(step,ctx)
        return self._exec_command(step,ctx)
    def _exec_command(self, step, ctx):
        is_dict = isinstance(step,dict)
        dn = getattr(step,"device","") or (step.get("device","") if is_dict else "")
        cmd = getattr(step,"command","") or (step.get("cmd","") if is_dict else "") or (step.get("command","") if is_dict else "")
        raw_args = getattr(step,"args",())
        if is_dict and not raw_args: raw_args = step.get("args",())
        args = raw_args if isinstance(raw_args,(list,tuple)) else (raw_args,)
        kw = getattr(step,"kwargs",{}) or (step.get("kwargs",{}) if is_dict else {})
        dev = ctx.get_device(dn)
        if not dev.is_connected:
            try: dev.connect(); self._connected_by.add(dn)
            except Exception as e: raise SerialConnectionError(f"Pipeline connect {dn}: {e}")
        return dev.execute(cmd, *args, **kw)
    def _exec_condition(self, step, ctx):
        result = self._exec_command(step,ctx)
        op = getattr(step,"operator","gt") or step.get("operator","gt")
        exp = getattr(step,"expected",None) or step.get("expected",None)
        actual = float(result) if isinstance(result,(int,float)) else float(result.get("value",0)) if isinstance(result,dict) else 0.0
        ev = float(exp) if exp is not None else 0.0
        matched = {"gt":actual>ev,"lt":actual<ev,"eq":actual==ev,"neq":actual!=ev,"gte":actual>=ev,"lte":actual<=ev}.get(op,False)
        branch = getattr(step,"then_branch",[]) if matched else getattr(step,"else_branch",[])
        if isinstance(step,dict): branch = step.get("then",[]) if matched else step.get("else",[])
        br = []
        for s in branch: br.append(self._exec_step(ctx,s,ctx.current_step))
        return {"matched":matched,"results":br}
    def _exec_loop(self, step, ctx):
        c = int(getattr(step,"count",1) or step.get("count",1))
        steps = list(getattr(step,"steps",[]) or step.get("steps",[]))
        all_r = []
        for _ in range(c):
            for s in steps: all_r.append(self._exec_step(ctx,s,ctx.current_step))
        return {"count":c,"results":all_r}
def execute_pipeline(steps, devices=None, executor=None):
    if executor is None: executor = PipelineExecutor(devices or {})
    elif devices:
        for n,d in devices.items(): executor.add_device(n,d)
    return executor.execute(steps)
