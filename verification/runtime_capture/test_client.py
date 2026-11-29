"""Client error-path unit tests. Actual CPU tests are separate cocotb runs."""
import asyncio,struct
import pytest
from host.runtime_capture_client import Client
from host.runtime_capture_protocol import Op,Config
from verification.runtime_capture.test_evidence import evidence
from verification.runtime_capture.test_capture_protocol import pack

class Transport:
    evidence_kind='SIMULATED'
    def __init__(self,evidence):self.e=evidence;self.time=0;self.frames=[];self.pending=0;self.count=0;self.corrupt=False
    def now(self):return self.time
    async def sleep(self,s):self.time+=s
    async def write(self,address,pointer,data):self.frames.append(data)
    async def read(self,address,pointer,count):
        if address==0x2b and pointer in (0x1280,0x1200):
            w=[int.from_bytes(b'RT64','little'),1,4,self.pending,0,2,1,0]+[0]*24;return struct.pack('<32I',*w)
        if address==0x2b:
            f=self.frames[-1];op=int.from_bytes(f[20:22],'little');seq=int.from_bytes(f[16:20],'little')
            w=list(struct.unpack('<32I',(self.e/'applied.bin').read_bytes()));w[4]=seq;w[5]=op;return pack(w)
        if pointer==0x1180:return struct.pack('<4sIII',b'RCAP',1,1024,128)
        if pointer==0x1200:return (self.e/'metadata.bin').read_bytes()
        self.count+=1;b=(self.e/'capture.bin').read_bytes()
        return b[:-1]+bytes([b[-1]^1]) if self.corrupt and self.count==2 else b

def test_acquire(evidence,tmp_path):
    t=Transport(evidence);c=Client(t,123,2);out=tmp_path/'new'
    asyncio.run(c.acquire(Config(178956971,-12),out))
    from analysis.verify_runtime_capture import verify
    assert verify(out)[0]['result']=='PASS'
    with pytest.raises(FileExistsError):asyncio.run(c.acquire(Config(178956971,-12),out))

def test_reject_inconsistent(evidence,tmp_path):
    t=Transport(evidence);t.corrupt=True;c=Client(t,123,2);out=tmp_path/'bad'
    with pytest.raises(ValueError,match='inconsistent'):asyncio.run(c.acquire(Config(178956971,-12),out))
    assert not out.exists()
    assert int.from_bytes(t.frames[-1][20:22],'little')==Op.LOCK

def test_timeout_retry(evidence):
    t=Transport(evidence);t.pending=1;c=Client(t,123,2,timeout=.001)
    with pytest.raises(TimeoutError):asyncio.run(c.command(Op.CAPTURE,config=Config(178956971,-12)))
    frame=c.pending
    with pytest.raises(RuntimeError):asyncio.run(c.command(Op.STOP))
    t.pending=0;asyncio.run(c.retry());assert t.frames[-1]==frame and c.pending is None

def test_serialization(evidence):
    c=Client(Transport(evidence),123);c.busy=True
    with pytest.raises(RuntimeError):asyncio.run(c.command(Op.STOP))

def test_identification(evidence):
    c=Client(Transport(evidence),123);assert asyncio.run(c.identify())['feature']['samples']==1024

def test_download_deadline(evidence,tmp_path):
    class Slow(Transport):
        async def read(self,address,pointer,count):
            result=await super().read(address,pointer,count)
            if count==4112:self.time+=6
            return result
    c=Client(Slow(evidence),123,2);out=tmp_path/'late'
    with pytest.raises(TimeoutError):asyncio.run(c.acquire(Config(178956971,-12),out))
    assert not out.exists()

def test_retry_waits_for_mailbox(evidence):
    class Executing(Transport):
        async def write(self,address,pointer,data):
            assert not self.pending, 'must not write to executing mailbox'
            await super().write(address,pointer,data)
        async def sleep(self,s):
            await super().sleep(s);self.pending=0
    t=Executing(evidence);c=Client(t,123,2)
    from host.runtime_capture_protocol import encode
    c.pending=encode(Op.CAPTURE,2,123,config=Config(178956971,-12));t.pending=1
    asyncio.run(c.retry());assert len(t.frames)==1
