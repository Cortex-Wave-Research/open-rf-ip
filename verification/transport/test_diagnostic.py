"""No hardware worker: mock PyFtdi inside the spawned production diagnostic worker."""
import asyncio
import functools
import struct
import sys
import time
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from scripts import diagnose_runtime_i2c as diag

GOOD=struct.pack('<4sIII',b'RCAP',1,1024,128)
STATUS=struct.pack('<32I',int.from_bytes(b'RT64','little'),1,4,0,2,7,1,0,*([0]*24))
class I2cNackError(Exception): pass

def mock_worker(connection, mode, trace, runtime_status=False):
    def record(line):
        with open(trace,'a') as f:f.write(line+'\n')
    class Controller:
        def set_retry_count(self,n):
            assert n==1;record('one_attempt')
        def configure(self,url,**kw):
            assert url==diag.URL and kw==dict(frequency=25000,clockstretching=False)
            record('open')
            if mode=='open_error':raise OSError('mock')
        def get_port(self,a):
            assert a==(0x2b if runtime_status else 0x2a);record('port2b' if runtime_status else 'port2a');return self
        def exchange(self,pointer,n,**kw):
            assert pointer==(b'\x12\x00' if runtime_status else b'\x11\x80')
            assert n==(128 if runtime_status else 16)
            assert kw==dict(start=True,relax=True)
            record('exchange')
            if mode=='nack':raise I2cNackError()
            if mode=='timeout':raise TimeoutError()
            if mode=='hang':time.sleep(60)
            raw = STATUS if runtime_status else GOOD
            if mode=='short':return raw[:-1]
            if mode=='malformed':return bytes(len(raw))
            if mode=='ff':return bytes([255])*len(raw)
            if mode=='reserved':return raw[:-1]+b'\x01'
            if mode=='version':return raw[:4]+b'\x02'+raw[5:]
            if mode=='state':return raw[:8]+bytes([255])*4+raw[12:]
            if mode=='not_ready':return raw[:24]+bytes(4)+raw[28:]
            return raw
        def close(self):record('close')
    sys.modules['pyftdi.i2c']=SimpleNamespace(I2cController=Controller)
    diag._worker(connection, runtime_status=runtime_status)

@pytest.mark.parametrize('mode,outcome',[('success','PASS'),('nack','NACK'),('short','MALFORMED_RESPONSE'),('malformed','MALFORMED_RESPONSE'),('timeout','TIMEOUT'),('hang','TIMEOUT'),('open_error','IO_ERROR')])
def test_attempt(mode,outcome,tmp_path):
    trace=tmp_path/'calls'
    t=diag.DiagnosticTransport(timeout=.3,open_timeout=3)
    t.evidence_kind='SIMULATED'
    t._worker_target=functools.partial(mock_worker,mode=mode,trace=str(trace))
    result=asyncio.run(diag.diagnose(t))
    assert result['outcome']==outcome
    assert result['origin']=='SIMULATED'
    calls=trace.read_text().splitlines()
    assert calls.count('exchange')==(0 if mode=='open_error' else 1)
    if mode!='hang':assert calls[-1]=='close'
    assert t._process is None
    if mode=='short':assert result['received_length']==15 and result['response_hex']==GOOD[:-1].hex(' ')
    if mode=='success':assert result['response_hex']==GOOD.hex(' ')
    if mode not in ('hang','open_error'):assert result['transaction_duration_ns']>=0
    else:assert result['transaction_duration_ns'] is None
    assert result['total_duration_ns']>0

def test_no_replay_allowed(tmp_path):
    async def run():
        t=diag.DiagnosticTransport()
        t._worker_target=functools.partial(mock_worker,mode='success',trace=str(tmp_path/'trace'))
        async with t:
            await t.read(0x2a,0x1180,16)
            with pytest.raises(OSError):await t.read(0x2a,0x1180,16)
        assert (tmp_path/'trace').read_text().count('exchange')==1
    asyncio.run(run())

def test_existing_output_never_opens(tmp_path,monkeypatch):
    p=tmp_path/'result.json';p.write_text('preserve')
    factory=Mock(side_effect=AssertionError('hardware must not open'))
    monkeypatch.setattr(diag,'DiagnosticTransport',factory)
    with pytest.raises(FileExistsError):diag.main(['--execute','--output',str(p)])
    assert p.read_text()=='preserve';factory.assert_not_called()

def test_save_and_exit(tmp_path,monkeypatch):
    async def fake():return {'outcome':'NACK','origin':'SIMULATED'}
    monkeypatch.setattr(diag,'diagnose',fake)
    p=tmp_path/'result.json'
    assert diag.main(['--execute','--output',str(p)])==1
    assert 'NACK' in p.read_text()

def test_inert_import_and_help():
    import subprocess
    code="import sys; from scripts import diagnose_runtime_i2c as d; d.main([]); assert not any(n.startswith(('pyftdi','usb')) for n in sys.modules)"
    subprocess.run([sys.executable,'-c',code],check=True,capture_output=True)

def test_other_target_rejected_before_io(tmp_path):
    async def run():
        trace=tmp_path/'calls';t=diag.DiagnosticTransport()
        t._worker_target=functools.partial(mock_worker,mode='success',trace=str(trace))
        async with t:
            with pytest.raises(OSError):await t.read(0x2b,0x1200,128)
        assert 'exchange' not in trace.read_text()
    asyncio.run(run())

def test_cleanup_error_is_not_pass():
    class Transport:
        evidence_kind='SIMULATED'
        async def open(self):pass
        async def read(self,*args):return dict(outcome='PASS',response_hex=GOOD.hex(' '))
        async def close(self):raise TimeoutError()
    result=asyncio.run(diag.diagnose(Transport()))
    assert result['outcome']=='CLEANUP_ERROR'
    assert result['cleanup']=='failed: TimeoutError'


@pytest.mark.parametrize('mode,outcome',[('success','PASS'),('short','SHORT_READ'),('malformed','FRAMING_ERROR'),('ff','FRAMING_ERROR'),('reserved','INVALID_STATUS'),('version','INVALID_STATUS'),('state','INVALID_STATUS'),('not_ready','PASS'),('nack','NACK'),('timeout','TIMEOUT'),('hang','TIMEOUT')])
def test_runtime_status(mode,outcome,tmp_path):
    trace=tmp_path/'calls'
    t=diag.DiagnosticTransport(runtime_status=True,timeout=.3,open_timeout=3)
    t.evidence_kind='SIMULATED'
    t._worker_target=functools.partial(mock_worker,mode=mode,trace=str(trace),runtime_status=True)
    r=asyncio.run(diag.diagnose(t,runtime_status=True))
    calls=trace.read_text().splitlines()
    assert calls.count('exchange')==1 and calls.count('port2b')==1
    assert 'port2a' not in calls
    assert r['outcome']==outcome and r['origin']=='SIMULATED'
    assert r['address']=='0x2B' and r['pointer']=='0x1200' and r['requested_length']==128
    assert t._process is None
    if mode!='hang':assert calls[-1]=='close'
    if mode=='success':
        assert bytes.fromhex(r['response_hex'])==STATUS and r['received_length']==128
        assert r['decoded_status']==dict(state=4,state_name='APPLIED',pending=0,transport_error=2,epoch=7,ready=1,fault=0)
        assert r['transaction_duration_ns']>=0
    if mode=='not_ready':assert r['decoded_status']['ready']==0  # valid read, not readiness claim
    if mode=='short':assert bytes.fromhex(r['response_hex'])==STATUS[:-1]
    if mode=='reserved':assert bytes.fromhex(r['response_hex'])==STATUS[:-1]+b'\x01'


def test_runtime_replay_and_other_address_rejected(tmp_path):
    async def run():
        for other in (False,True):
            trace=tmp_path/str(other);t=diag.DiagnosticTransport(runtime_status=True)
            t._worker_target=functools.partial(mock_worker,mode='success',trace=str(trace),runtime_status=True)
            async with t:
                await t.read(0x2b,0x1200,128)
                with pytest.raises(OSError):
                    await t.read(*((0x2a,0x1180,16) if other else (0x2b,0x1200,128)))
            assert trace.read_text().count('exchange')==1
    asyncio.run(run())


def test_runtime_cli_saves_all_bytes(tmp_path,monkeypatch):
    import json
    async def fake(*,runtime_status=False):
        assert runtime_status
        return dict(outcome='PASS',origin='SIMULATED',response_hex=STATUS.hex(' '),decoded_status={'ready':1})
    monkeypatch.setattr(diag,'diagnose',fake)
    path=tmp_path/'result.json'
    assert diag.main(['--execute','--runtime-status','--output',str(path)])==0
    assert bytes.fromhex(json.loads(path.read_text())['response_hex'])==STATUS
    with pytest.raises(FileExistsError):diag.main(['--execute','--runtime-status','--output',str(path)])
