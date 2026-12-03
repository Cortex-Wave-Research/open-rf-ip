"""Mock device behind the real process adapter/client; never connects USB."""
import asyncio,functools,json,struct,sys,time
from types import SimpleNamespace
from pathlib import Path
import pytest
from host.ft2232h_transport import Ft2232hTransport,_worker
from host.runtime_capture_protocol import Op,decode_request
from verification.runtime_capture.test_capture_protocol import pack
from models.python.chirp import ChirpModel,ChirpConfig
from scripts.run_physical_runtime import run

class MockNack(Exception):pass

def worker(connection,device,root,mode):
    p=Path(device)
    s=json.loads(p.read_text()) if p.exists() else dict(session=0,epoch=0,generation=0,config=[0]*8,frames=[],seq=0,op=0,capture_seq=0)
    def persist():p.write_text(json.dumps(s))
    class Port:
        def __init__(self,address):self.address=address;self.pointer=0;self.raw_reads=0
        def write(self,data,**kw):
            assert self.address==0x2b and data[:2]==b'\x12\x80' and kw==dict(start=True,relax=True)
            self.pointer=0x1280;self.pending_polls=1;r=decode_request(data[2:])
            journal=json.loads((Path(root)/'state.json').read_text())
            assert journal['pending_hex']==data[2:].hex() and journal['phase']=='IN_FLIGHT'
            if r['opcode']!=Op.OPEN:
                assert r['session']==s['session'] and r['sequence']==s['seq']+1
            s['frames'].append(data[2:].hex());s['seq']=r['sequence'];s['op']=r['opcode'];persist()
            if mode=='nack':raise MockNack('injected NACK')
            if r['opcode']==Op.OPEN:s['session']=r['session']
            if r['opcode']==Op.CAPTURE:
                s['config']=list(struct.unpack('<8I',data[26:58]));s['epoch']+=1;s['generation']+=1;s['capture_seq']=r['sequence']
            persist()
            if mode=='uncertain':raise OSError('disconnected after execution')
        def exchange(self,pointer,count,**kw):
            assert kw==dict(start=True,relax=True)
            self.pointer=int.from_bytes(pointer,'big');return self.read(count,**kw)
        def read(self,count,**kw):
            if mode=='disconnect':raise OSError('injected USB disconnection')
            if mode=='status_failure' and self.address==0x2b:return bytes([255])*count
            if mode=='timeout' and s['frames']:time.sleep(60)
            if self.address==0x2b:
                if self.pointer in (0x1200,0x1280):
                    epoch=0 if mode=='reset' else s['epoch']
                    pending=getattr(self,'pending_polls',0)
                    self.pending_polls=0
                    return struct.pack('<32I',int.from_bytes(b'RT64','little'),1,4 if s['frames'] else 0,pending,0,epoch,1,0,*([0]*24))
                assert self.pointer==0x1300
                w=[0]*32;w[:12]=[int.from_bytes(b'RS64','little'),1,s['session']&0xffffffff,s['session']>>32,s['seq'],s['op'],4,0,0,0,int(s['epoch']>0),s['epoch']];w[12:20]=s['config']
                if mode=='config' and s['op']==Op.CAPTURE:w[14]+=1
                if mode=='session':w[2]+=1
                if mode=='expired' and s['op']==Op.RELEASE:w[6:8]=[6,16]
                return pack(w)
            if self.pointer==0x1180:return struct.pack('<4sIII',b'RCAP',1,1024,128)
            if self.pointer==0x1200:
                w=[0]*32;w[:12]=[int.from_bytes(b'RC64','little'),1,s['generation']+(mode=='stale'),s['capture_seq'],s['session']&0xffffffff,s['session']>>32,s['epoch'],1,0,1024,3,0];w[12:20]=s['config'];w[20:24]=[0x600d600d,14,32,12000000];return pack(w)
            assert self.pointer==0 and count==4112
            self.raw_reads+=1
            if mode=='download':raise OSError('download interrupted')
            cfg=s['config'];model=ChirpModel();model.tick(ChirpConfig(cfg[2],cfg[3],cfg[4],cfg[5]),start=True)
            raw=bytearray(b'RFC1'+bytes([1,1,0,4,4,14])+bytes(6))
            for _ in range(1024):
                r=model.tick();raw+=struct.pack('<I',(r['i']&16383)|((r['q']&16383)<<14)|(1<<28)|(int(r['chirp_start'])<<29)|(int(r['chirp_end'])<<30))
            if mode=='different' and self.raw_reads==2:raw[-1]^=1
            if mode=='numerical':raw[20]^=1
            return bytes(raw)
    class Controller:
        def configure(self,url,**kw):assert kw==dict(frequency=25000,clockstretching=False,rdoptim=False)
        def set_retry_count(self,n):assert n==1
        def get_port(self,a):assert a in (0x2a,0x2b);return Port(a)
        def close(self):persist()
    sys.modules['pyftdi.i2c']=SimpleNamespace(I2cController=Controller,I2cNackError=MockNack)
    _worker(connection,read_optimization=False)

def adapter(tmp_path,mode='normal',root=None):
    t=Ft2232hTransport(timeout=.5,open_timeout=3,read_optimization=False);t.evidence_kind='SIMULATED'
    t._worker_target=functools.partial(worker,device=str(tmp_path/'device.json'),root=str(root or tmp_path/'run'),mode=mode)
    return t

def test_three_separate_invocations(tmp_path):
    previous=None
    for f in (500,1000,2000):
        root=tmp_path/f'run-{f}'
        t=adapter(tmp_path,root=root);r=asyncio.run(run(root,123,f,t,previous_run=previous))
        previous=root
        assert r['result']=='PASS' and r['origin']=='SIMULATED' and r['max_absolute_error']==[0,0]
        assert t._process is None
    state=json.loads((previous/'state.json').read_text())
    assert state['completed']==[500,1000,2000] and state['next_sequence']==10 and state['last_generation']==3
    frames=[decode_request(bytes.fromhex(f)) for f in json.loads((tmp_path/'device.json').read_text())['frames']]
    assert [f['opcode'] for f in frames]==[1,8,9,10,8,9,10,8,9,10]
    assert [f['sequence'] for f in frames]==list(range(10))

@pytest.mark.parametrize('mode',['nack','uncertain','timeout','config','session','expired','stale','download','different','numerical'])
def test_stop_and_preserve_no_replay(tmp_path,mode):
    t=adapter(tmp_path,mode)
    with pytest.raises(Exception):asyncio.run(run(tmp_path/'run',123,500,t))
    assert t._process is None
    state=json.loads((tmp_path/'run/state.json').read_text());assert state['phase']=='BLOCKED' and state['completed']==[]
    before=(tmp_path/'device.json').read_bytes()
    with pytest.raises(FileExistsError,match='output exists'):asyncio.run(run(tmp_path/'run',123,500,adapter(tmp_path)))
    assert (tmp_path/'device.json').read_bytes()==before
    assert list((tmp_path/'run/500khz/events').glob('*.json'))
    if mode in ('nack','uncertain','timeout'):assert state['pending_hex']

def test_reset_before_second_capture(tmp_path):
    asyncio.run(run(tmp_path/'run',123,500,adapter(tmp_path)))
    before=json.loads((tmp_path/'device.json').read_text())['frames']
    with pytest.raises(ValueError,match='reset'):asyncio.run(run(tmp_path/'next',123,1000,adapter(tmp_path,'reset',tmp_path/'next'),previous_run=tmp_path/'run'))
    assert json.loads((tmp_path/'device.json').read_text())['frames']==before

def test_wrong_session_and_order_never_open(tmp_path):
    asyncio.run(run(tmp_path/'run',123,500,adapter(tmp_path)))
    for session,f in ((124,1000),(123,2000),(123,500)):
        t=adapter(tmp_path)
        with pytest.raises(ValueError):asyncio.run(run(tmp_path/'next',session,f,t,previous_run=tmp_path/'run'))
        assert t._process is None
