import asyncio
import struct
import pytest
from scripts import read_watchdog_diagnostics as r


def frame():
    b=bytearray(64);b[:8]=b'ID27\x02\x00\x40\x00'
    struct.pack_into('<I',b,8,512);struct.pack_into('<I',b,12,1)
    struct.pack_into('<H',b,34,1);b[39]=15;return bytes(b)

class Port:
    def __init__(self,items):self.items=iter(items);self.calls=[]
    def exchange(self,*args,**kwargs):
        self.calls.append((args,kwargs));v=next(self.items)
        if isinstance(v,Exception):raise v
        return v

@pytest.mark.parametrize('kind',['ok','short','ff','inconsistent','nack','timeout'])
def test_attempt(kind):
    b=frame();other=bytearray(b);other[12]=2
    values={'ok':[b,b],'short':[b[:20]],'ff':[bytes([255])*64],
            'inconsistent':[b,bytes(other)],'nack':[type('I2cNackError',(Exception,),{})()],
            'timeout':[TimeoutError()]}
    p=Port(values[kind]);out=r.attempt(p)
    assert out['outcome']==dict(ok='PASS',short='SHORT_READ',ff='MALFORMED_RESPONSE',inconsistent='INCONSISTENT',nack='NACK',timeout='TIMEOUT')[kind]
    assert len(p.calls)==len(values[kind])
    assert all(c==((b'\x13\x00',64),dict(start=True,relax=True)) for c in p.calls)

@pytest.mark.parametrize('offset',[4,6,9,38,39,44])
def test_reserved(offset):
    b=bytearray(frame());b[offset]=255
    with pytest.raises(ValueError):r.decode(bytes(b))

class Fake:
    evidence_kind='SIMULATED'
    def __init__(self,fail=False):self.calls=[];self.fail=fail
    async def open(self):self.calls.append('open')
    async def read(self,*args):
        self.calls.append(args)
        if self.fail:raise TimeoutError()
        return r.attempt(Port([frame(),frame()]))
    async def close(self):self.calls.append('close')

@pytest.mark.parametrize('fail',[False,True])
def test_cleanup(fail):
    t=Fake(fail);out=asyncio.run(r.acquire(t))
    assert out['origin']=='SIMULATED' and out['outcome']==('TIMEOUT' if fail else 'PASS')
    assert t.calls==['open',(0x2a,0x1300,64),'close']

def test_no_implicit_access(monkeypatch,tmp_path):
    monkeypatch.setattr(r,'Transport',lambda:pytest.fail('hardware instantiation'))
    assert r.main([])==0
    p=tmp_path/'existing';p.write_text('evidence')
    with pytest.raises(FileExistsError):r.main(['--execute','--output',str(p)])
    assert p.read_text()=='evidence'

def test_read_only():
    t=r.Transport()
    with pytest.raises(ValueError):asyncio.run(t.write(0x2b,0x1280,b''))
    with pytest.raises(ValueError):asyncio.run(t.read(0x2b,0x1200,128))

def test_worker_target_and_one_pair(monkeypatch):
    import importlib.metadata
    import sys,types
    calls=[];p=Port([frame(),frame()])
    class Controller:
        def set_retry_count(self,n):calls.append(('attempts',n))
        def configure(self,*a,**kw):calls.append(('configure',a,kw))
        def get_port(self,a):calls.append(('address',a));return p
        def close(self):calls.append(('close',))
    class Pipe:
        def __init__(self):self.ops=iter([('read',(0x2a,0x1300,64)),('read',(0x2a,0x1300,64))]);self.results=[];self.closed=False
        def send(self,x):self.results.append(x)
        def recv(self):return next(self.ops)
        def close(self):self.closed=True
    monkeypatch.setattr(importlib.metadata,'version',lambda _: '0.57.2')
    monkeypatch.setitem(sys.modules,'pyftdi.i2c',types.SimpleNamespace(I2cController=Controller))
    pipe=Pipe();r.worker(pipe)
    assert pipe.results[0]==('ok',None) and pipe.results[1][1]['outcome']=='PASS'
    assert pipe.results[2][0]=='error' and pipe.closed
    assert len(p.calls)==2
    assert calls==[('attempts',1),('configure',(r.URL,),dict(frequency=25000,clockstretching=False)),('address',0x2a),('close',)]

def test_saved_simulator_frames():
    from pathlib import Path
    from verification.watchdog.run import validate
    root=Path(__file__).resolve().parents[2]
    for sim in ('icarus','verilator'):
        for case in range(11):
            text=(root/f'verification/watchdog/fixtures/{sim}-{case}.txt').read_text()
            validate(text,case)


def test_versions_and_wide_counter():
    from scripts.read_internal_i2c_diagnostics import decode as old_decode
    b=bytearray(frame());b[4]=1
    old=old_decode(bytes(b));new=r.decode(bytes(b));assert new.pop('diagnostic_version')==1 and new==old
    struct.pack_into('<I',b,40,1199999)
    with pytest.raises(ValueError):r.decode(bytes(b))
    b[4]=2
    assert r.decode(bytes(b))['last_fault_idle_cycles']==1199999
    with pytest.raises(ValueError):old_decode(bytes(b))
    b[4]=3
    with pytest.raises(ValueError):r.decode(bytes(b))


def test_physical_c8_evidence():
    import json
    from pathlib import Path
    for stem in ('owner-diag-before-01','owner-diag-after-01'):
        j=json.loads((Path(__file__).parent/'fixtures'/(stem+'.json')).read_text())
        for item in j['reads']:
            decoded=r.decode(bytes.fromhex(item['response_hex']))
            assert decoded.pop('diagnostic_version')==1 and decoded==item['decoded']
