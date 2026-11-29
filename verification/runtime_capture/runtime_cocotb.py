"""Real CPU, serial commands, repeated frozen captures; entirely SIMULATED."""
import json,os,struct,zlib
from pathlib import Path
import cocotb
from cocotb.triggers import Timer
from cocotb.utils import get_sim_time
from verification.runtime.runtime_cocotb import Serial
from host.runtime_capture_protocol import Config,Op,Error,encode,decode_metadata
from host.runtime_capture_client import Client,CommandRejected
from analysis.verify_runtime_capture import verify

class Transport:
    evidence_kind='SIMULATED'
    def __init__(self,bus):self.bus=bus
    def now(self):return get_sim_time(unit='sec')
    async def sleep(self,seconds):await Timer(seconds,unit='sec')
    async def recover_bus(self):
        # Abandoned ACKed read can leave target driving SDA. Release master SDA,
        # clock through one byte/ACK with NACK, then issue a real STOP.
        d=self.bus.d;d.master_low.value=0
        for _ in range(9):
            d.scl.value=0;await self.bus.wait();d.scl.value=1;await self.bus.wait()
        await self.bus.stop()
        assert int(d.sda.value)==1
    async def write(self,address,pointer,data):
        assert address==0x2b;await self.bus.write(data,pointer)
    async def read(self,address,pointer,count):
        # Status alias permits read polling while mailbox is occupied.
        if address==0x2b and pointer==0x1280:
            await self.bus.start();await self.bus.send(0x57)
            data=bytes([await self.bus.receive(i<count-1) for i in range(count)])
            await self.bus.stop();return data
        return await self.bus.read(pointer,count,address)

@cocotb.test()
async def runtime(d):
    running=True
    async def clock():
        while running:
            d.clk.value=0;await Timer(5,unit='ns')
            d.clk.value=1;await Timer(5,unit='ns')
    task=cocotb.start_soon(clock());d.rst.value=1;d.scl.value=1;d.master_low.value=0
    await Timer(100,unit='ns');d.rst.value=0
    # Actual compiled firmware startup, bounded by simulation time.
    for _ in range(1000):
        if int(d.core.ready.value):break
        await Timer(100,unit='ns')
    else:raise AssertionError('firmware not ready')
    bus=Serial(d);t=Transport(bus);client=Client(t,0x6432643264326432)
    out=Path(os.environ['RUNTIME_OUT']);reports=[]
    await client.identify();await client.command(Op.OPEN)
    configs=[Config(178956971,0),Config(357913941,0),Config(715827883,0),
             Config(178956971,53687),Config(178956971,-12000,4096),
             Config(357913941,12345,1024,False),Config(715827883,0),Config(178956971,53687)]
    for n,c in enumerate(configs):
        path=await client.acquire(c,out/f'capture-{n:02d}')
        r,rows=verify(path);assert r['result']=='PASS',r;reports.append(r)
        assert r['generation']==n+1
        csr=d.core.system.controlled.control.csr
        assert int(csr.active_start_o.value)==c.start
        assert int(csr.active_step_o.value)==c.step & ((1<<64)-1)
        assert int(csr.active_length_o.value)==c.length
        assert int(csr.active_repeat_o.value)==c.repeat
        assert int(d.core.system.mailbox_o.value)==0x600d600d
        d._log.info('capture %d exact 1024-sample PASS',n)
    # Protect completed samples, even if latest waveform settings change.
    m=decode_metadata(await t.read(0x2a,0x1200,128));ids=dict(generation=m['generation'],config_id=m['config_id'])
    lock=await client.command(Op.LOCK,**ids)
    async def rejected(op,error,**kw):
        try:await client.command(op,**kw)
        except CommandRejected as e:assert e.result['error']==error,e.result
        else:raise AssertionError('expected rejection')
    await rejected(Op.CAPTURE,Error.LOCKED,config=configs[0])
    await rejected(Op.LOCK,Error.STALE_CAPTURE,generation=m['generation']-1,config_id=m['config_id'])
    await rejected(Op.RELEASE,Error.STALE_CAPTURE,**ids,ticket=lock['sequence']+1)
    # Interrupted payload read; STOP, then reread the complete image under same lock.
    await bus.start();await bus.send(0x54);await bus.send(0);await bus.send(16)
    await bus.start();await bus.send(0x55);await bus.receive(True);await bus.stop()
    await t.recover_bus()
    raw=await t.read(0x2a,0,4112)
    assert raw==(out/'capture-07/capture.bin').read_bytes()
    await client.command(Op.RESTART,config=configs[1])
    assert await t.read(0x2a,0x1200,128)==(out/'capture-07/metadata.bin').read_bytes()
    assert await t.read(0x2a,0,4112)==raw
    await client.command(Op.RELEASE,**ids,ticket=lock['sequence'])
    # Valid CRC with invalid waveform payload reaches real firmware validation.
    bad=bytearray(encode(Op.CAPTURE,client.next_sequence,client.session,config=configs[0]));bad[40:44]=bytes(4);bad[60:]=struct.pack('<I',zlib.crc32(bad[:60]));client.next_sequence+=1
    try:await client._execute(bytes(bad))
    except CommandRejected as e:assert e.result['error']==Error.CONFIG
    else:raise AssertionError('invalid tuple accepted')
    assert await t.read(0x2a,0,4112)==raw
    # Incomplete command must never reach firmware or alter generation.
    incomplete=encode(Op.CAPTURE,client.next_sequence,client.session,config=configs[0])
    await bus.write(incomplete[:23]);await Timer(1000,unit='ns')
    assert int(d.core.capture.generation.value)==8
    # Explicit fault injection accelerates the 60-second lease; this is not normal timing evidence.
    lock=await client.command(Op.LOCK,**ids)
    d.core.capture.lease_remaining.value=1;await Timer(50,unit='ns')
    await rejected(Op.RELEASE,Error.LOCK_EXPIRED,**ids,ticket=lock['sequence'])
    lock=await client.command(Op.LOCK,**ids);await client.command(Op.RELEASE,**ids,ticket=lock['sequence'])
    await rejected(Op.LOCK,Error.STALE_CAPTURE,generation=m['generation'],config_id=m['config_id']-1)
    # Cached duplicate result must not increment capture generation.
    frame=encode(Op.CAPTURE,client.next_sequence,client.session,config=configs[0]);client.next_sequence+=1
    await client._execute(frame);gen=int(d.core.capture.generation.value)
    await client._execute(frame);assert int(d.core.capture.generation.value)==gen
    # Force the capture watchdog to expire before acquisition; real firmware
    # must report TIMEOUT and accept a subsequent good command.
    async def expire_capture():
        for _ in range(100000):
            if int(d.core.capture.state.value)==2:
                d.core.capture.watchdog.value=0;return
            await Timer(10,unit='ns')
        raise AssertionError('capture arm not observed')
    injection=cocotb.start_soon(expire_capture())
    await rejected(Op.CAPTURE,Error.TIMEOUT,config=configs[0]);await injection
    assert int(d.core.capture.metadata_valid.value)==0
    path=await client.acquire(configs[2],out/'capture-recovered');r,_=verify(path);assert r['result']=='PASS';reports.append(r)
    assert not int(d.core.fault.value) and not int(d.core.bus_fault.value)
    (out/'result.json').write_text(json.dumps(dict(result='PASS',origin='SIMULATED',captures=len(reports),unique_configurations=6,samples_compared=sum(r['samples'] for r in reports),comparisons=reports),indent=2)+'\n')
    running=False;await task
