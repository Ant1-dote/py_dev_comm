"""新模块集成测试。"""
import sys, tempfile, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from py_dev_comm.data import DataRecord, SQLiteStore
from py_dev_comm.safety import SafetyLimits, SafetyGuard, SafetyViolation
from py_dev_comm.workflow import PipelineExecutor, execute_pipeline
from py_dev_comm.types import DeviceConfig, SerialSettings
from datetime import datetime, timezone
_PASS = 0; _FAIL = 0
import traceback
def test(name, func):
    global _PASS, _FAIL
    try: func(); _PASS += 1; print(f"  PASS: {name}")
    except Exception as e:
        _FAIL += 1
        print(f"  FAIL: {name}: {e}")
        traceback.print_exc()
    except BaseException as e:
        _FAIL += 1
        print(f"  FAIL(base): {name}: {e}")
def tdr():
    r = DataRecord(timestamp=datetime.now(timezone.utc),device_id="t",capability="temp",command="read",raw_data=None,parsed_data=25.5)
    assert r.status=="success"
def tss():
    with tempfile.NamedTemporaryFile(suffix=".db",delete=False) as f: p=f.name
    try:
        s=SQLiteStore(p)
        r=DataRecord(timestamp=datetime.now(timezone.utc),device_id="d1",capability="temp",command="read",raw_data=b"\x01",parsed_data=25.5)
        s.write(r)
        assert len(s.query(device_id="d1"))==1
        s.close()
    finally:
        try: os.unlink(p)
        except: pass
def tsl():
    lim=SafetyLimits(temperature_max=100.0)
    assert lim.check("temperature",50)is None
    assert lim.check("temperature",150)is not None
def tsg():
    g=SafetyGuard(SafetyLimits(temperature_max=100.0))
    g.check_command("d","set_temp",{"value":50})
    try: g.check_command("d","set_temp",{"value":200}); assert False
    except SafetyViolation: pass
    g.emergency_stop()
    assert g.is_emergency_stop
    try: g.check_command("d","read",{}); assert False
    except SafetyViolation: pass
    g.reset()
    assert not g.is_emergency_stop
def tpe():
    from py_dev_comm.manager import DeviceManager
    from py_dev_comm.drivers.device_loopback import LoopbackDevice
    mgr=DeviceManager()
    mgr.registry.register(LoopbackDevice,name='loopback')
    c=DeviceConfig(name='lb1',driver='loopback',serial=SerialSettings(port='MOCK'),protocol='custom',backend='mock')
    d=mgr.create_device(c)
    d.connect()
    results=execute_pipeline([{'device':'lb1','cmd':'ping'},{'device':'lb1','cmd':'echo','value':'hello'}],devices={'lb1':d})
    assert len(results)==2
    assert results[0].success
    d.disconnect()
if __name__=="__main__":
    for n,f in [("DataRecord",tdr),("SQLiteStore",tss),("SafetyLimits",tsl),("SafetyGuard",tsg),("Pipeline",tpe)]:
        test(n,f)
    print(f"\n{_PASS} passed, {_FAIL} failed")
    sys.exit(1 if _FAIL else 0)
