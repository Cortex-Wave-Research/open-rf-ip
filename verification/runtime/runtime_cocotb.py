"""Actual serial host -> VexRiscv firmware -> Wishbone; independent per-edge model."""
import json,os,struct,zlib
from pathlib import Path
import cocotb
from cocotb.triggers import Timer
from models.python.control_plane import ControlPlane
from models.python.chirp import ChirpModel,ChirpConfig
from models.python import control_registers as R
from verification.cpu.wishbone_observer import csr_state
from verification.cpu.dbus_observer import DBusObserver
from host.runtime_protocol import Config,Op,State,Error,encode,decode_result,decode_status
from fpga.lifcl40.capture.capture_format import decode

class Serial:
    def __init__(self,d):self.d=d;self.half=50
    async def wait(self):await Timer(self.half,unit='ns')
    async def start(self):
        d=self.d;d.scl.value=0;d.master_low.value=0;await self.wait()
        d.scl.value=1;await self.wait();d.master_low.value=1;await self.wait();d.scl.value=0;await self.wait()
    async def stop(self):
        d=self.d;d.scl.value=0;d.master_low.value=1;await self.wait();d.scl.value=1;await self.wait()
        d.master_low.value=0;await self.wait()
    async def send(self,x,ack=True):
        d=self.d
        for b in range(7,-1,-1):
            d.scl.value=0;d.master_low.value=not bool(x&(1<<b));await self.wait();d.scl.value=1;await self.wait()
        d.scl.value=0;d.master_low.value=0;await self.wait();d.scl.value=1;await self.wait()
        assert (int(d.sda.value)==0)==ack, (x,ack,int(d.sda.value))
        d.scl.value=0;await self.wait()
    async def receive(self,more):
        d=self.d;x=0;d.master_low.value=0
        for _ in range(8):
            d.scl.value=0;await self.wait();d.scl.value=1;await self.wait();x=(x<<1)|int(d.sda.value)
        d.scl.value=0;d.master_low.value=more;await self.wait();d.scl.value=1;await self.wait()
        d.scl.value=0;await self.wait();d.master_low.value=0;return x
    async def write(self,data,pointer=0x1280,stop=True):
        await self.start();await self.send(0x56);await self.send(pointer>>8);await self.send(pointer&255)
        for i,x in enumerate(data):await self.send(x,ack=i<64)
        if stop:await self.stop()
    async def read(self,pointer,count,address=0x2b):
        await self.start();await self.send(address*2);await self.send(pointer>>8);await self.send(pointer&255)
        await self.start();await self.send(address*2+1)
        data=bytes([await self.receive(i<count-1) for i in range(count)])
        await self.stop();return data

class Observer:
    def __init__(self,d):
        self.d=d;self.cycles=0;self.samples=0;self.commits=0;self.resets=0;self.starts=0
        self.tuples=[];self.counts={};self.error=None;self.first=[];self.states=set();self.wb=[];self.inject_reset_hold=False;self.running=True
    async def clock(self):
        d=self.d;s=d.core.system;c=s.controlled.control
        model=ControlPlane(False,1);engine=ChirpModel();busy=False;previous=None
        last_reset=False;queue=[];owned=None;answer_pending=None;dbus=DBusObserver()
        while self.running:
            d.clk.value=0
            if self.inject_reset_hold and int(d.core.mailbox_regs.reset_count.value):d.core.mailbox_regs.reset_count.value=4
            await Timer(5,unit='ns')
            global_reset=bool(d.rst.value);reset=global_reset or bool(d.core.wave_reset.value)
            if reset and not last_reset:self.resets+=1
            last_reset=reset
            if not global_reset:self.states.add(int(d.core.mailbox_regs.command_state.value))
            request=None
            if not global_reset:
                dbus.check(s,self.cycles)
                if self.cycles%4096==0:dbus.events.clear()  # No unused multi-million-entry trace.
                assert not int(s.bus_fault.value) and not int(d.core.fault.value)
                if int(s.d_valid.value) and int(s.d_ready.value) and int(s.d_address.value)>>16==0x4000:
                    wr=int(s.d_wr.value);queue.append((int(s.d_address.value)&65535,wr,int(s.d_data.value) if wr else 0,int(s.d_mask.value)))
                if int(s.wb_cyc.value):
                    if owned is None:
                        assert queue;owned=queue.pop(0)
                    assert (int(s.wb_addr.value),int(s.wb_we.value),int(s.wb_sel.value))==(owned[0],owned[1],owned[3])
                    if owned[1]:assert int(s.wb_wdata.value)==owned[2]
                    if int(s.wb_ack.value) or int(s.wb_err.value):
                        assert answer_pending is not None
                        req,ans=answer_pending
                        assert int(s.wb_err.value)==int(ans[1])
                        if not req[1] or ans[1]:assert int(s.wb_rdata.value)==ans[0]
                        dbus.wishbone(req,ans);owned=None;answer_pending=None
                if int(c.req.value):
                    wr=int(c.we.value);request=(int(c.addr.value),bool(wr),int(c.wdata.value) if wr else 0,int(c.sel.value))
                    self.wb.append([self.cycles,*request])
            step=model.pair(R.ADDR_CHIRP_STEP_LO,True)
            if step & (1<<63):step-=1<<64
            config=ChirpConfig(model.pair(R.ADDR_CHIRP_START_LO,True),step,model.active[R.ADDR_CHIRP_LENGTH],bool(model.active[R.ADDR_CHIRP_CONFIG]&1))
            start=model.start;run=model.run and model.valid
            exp=engine.tick(config,start=start,enable=run,rst=reset)
            done=bool(previous and previous['valid'] and previous['chirp_end'])
            if start and not reset:self.starts+=1;self.tuples.append([config.start_word,config.step,config.length,config.repeat])
            oldseq=model.sequence
            answer=model.tick(request,busy=busy,completion=done,reset=reset)
            if request:answer_pending=(request,answer)
            if model.sequence!=oldseq and not reset:self.commits+=1
            if reset:busy=False
            else:
                if done and not config.repeat:busy=False
                if start:busy=True
            d.clk.value=1;await Timer(5,unit='ns')
            if request or reset or start or done or self.cycles%257==0:csr_state(c.csr,model)
            actual=(d.core.i_out.value.to_signed(),d.core.q_out.value.to_signed(),int(d.core.sample_valid.value),int(d.core.chirp_start.value),int(d.core.chirp_end.value))
            assert actual==tuple(int(exp[k]) for k in ('i','q','valid','chirp_start','chirp_end')), (self.cycles,actual,exp)
            if exp['valid']:
                self.samples+=1;key=str(config);self.counts[key]=self.counts.get(key,0)+1
                if len(self.first)<1024:self.first.append((len(self.first),*actual))
            previous=exp;self.cycles+=1

@cocotb.test()
async def runtime_commands_real_cpu(d):
    d.clk.value=0;d.rst.value=1;d.scl.value=1;d.master_low.value=0
    obs=Observer(d);task=cocotb.start_soon(obs.clock());bus=Serial(d)
    await Timer(100,unit='ns');d.rst.value=0
    async def wait_ready():
        for _ in range(1000):
            if int(d.core.ready.value):return
            await Timer(100,unit='ns')
        raise AssertionError('firmware boot timeout')
    await wait_ready()
    responses=[];session=0x123456789abcdef0
    async def exchange(raw,expected=Error.OK):
        await bus.write(raw)
        # Mailbox is frozen: another address+W must be NACKed while executing.
        if int(d.core.pending.value):
            await bus.start();await bus.send(0x56,ack=False);await bus.stop()
            # Read-after-submit alias exposes command state while pointer writes NACK.
            await bus.start();await bus.send(0x57)
            status=decode_status(bytes([await bus.receive(i<127) for i in range(128)]))
            await bus.stop()
            assert status['pending']==1 and status['state'] in (1,2,3)
            assert status['ready']==1 and status['fault']==0
            await bus.start();await bus.send(0x57)
            status=decode_status(bytes([await bus.receive(i<127) for i in range(128)]))
            await bus.stop()
            assert status['pending'] in (0,1) and status['ready']==1
        for _ in range(100000):
            if not int(d.core.pending.value) and int(d.core.mailbox_regs.command_state.value) in (4,5,6):break
            await Timer(100,unit='ns')
        else:raise AssertionError(('command firmware timeout', {k:int(getattr(d.core.commands,k).value) for k in ('state','count','trailing','diagnostic','writing','frame_valid')},int(d.core.pending.value),int(d.core.mailbox_regs.command_state.value),hex(int(d.core.system.i_pc.value))))
        data=await bus.read(0x1300,128);r=decode_result(data)
        assert r['sequence']==int.from_bytes(raw[16:20],'little')
        assert r['error']==expected,r
        assert r['state']==(State.APPLIED if not expected else (State.ERROR if expected==Error.TIMEOUT else State.REJECTED)),r
        d._log.info('Completed sequence %d opcode %d error %d',r['sequence'],r['opcode'],r['error'])
        responses.append(r);return r
    seq=0
    async def command(op,config=None,run=None,expected=Error.OK):
        nonlocal seq
        seq+=1;return await exchange(encode(op,seq,session,config,run),expected)
    await exchange(encode(Op.OPEN,0,session))
    # Same 240 system cycles per SCL half-period as nominal 12 MHz / 25 kHz.
    # Simulation accelerates all clocks by 8.333x; synchronous behavior is unchanged.
    bus.half=2400
    status=decode_status(await bus.read(0x1200,128))
    assert status['ready']==1 and status['pending']==0 and status['fault']==0
    bus.half=50
    await command(Op.RESTART,Config(1,0,1),expected=Error.STATE)
    assert obs.commits==0 and obs.resets==1

    # A: first capture is actual CPU-configured chirp, and preserves legacy readback.
    cfg=Config(178956971,53687)
    await command(Op.RESTART,cfg)
    await Timer(11000,unit='ns')
    assert int(d.core.done.value)
    raw=await bus.read(0,4112,address=0x2a)
    assert decode(raw)==obs.first
    frozen=raw
    # B,C,D: repeated frequencies and duration/slope without CPU reset.
    for cfg in [Config(357913941,0),Config(715827883,0),Config(178956971,-12345,2048),Config(715827883,13579,1500)]:
        r=await command(Op.RESTART,cfg);assert r['config'][2:6]==cfg.words()[2:6]
    # F: busy APPLY rejected, previous active tuple/epoch/commits untouched.
    before=(obs.commits,obs.resets)
    await command(Op.APPLY,Config(1,1),expected=Error.BUSY)
    assert before==(obs.commits,obs.resets)
    bad=bytearray(encode(Op.RESTART,seq+1,session,Config(1,1)));bad[40:44]=bytes(4);bad[60:]=struct.pack('<I',zlib.crc32(bad[:60]));seq+=1
    await exchange(bytes(bad),Error.CONFIG);assert before==(obs.commits,obs.resets)
    # G: incomplete STOP, repeated-START, timeout, extra full byte, bad CRC.
    good=encode(Op.RESTART,seq+1,session,Config(5,0))
    for n in [1,15,63]:await bus.write(good[:n])
    # A high-bit pointer alias must not reach the command buffer.
    await bus.start();await bus.send(0x56);await bus.send(0x32);await bus.send(0x80)
    await bus.send(0,ack=False);await bus.stop()
    await bus.write(good[:20],stop=False);await bus.start();await bus.send(0x50,ack=False);await bus.stop()
    await bus.write(good[:8],stop=False);await Timer(1200100,unit='ns');await bus.stop()
    await bus.write(good+b'\0')
    assert before==(obs.commits,obs.resets)
    broken=bytearray(good);broken[26]^=1;await exchange(bytes(broken),Error.CRC)
    assert before==(obs.commits,obs.resets)
    # E,H: stop, configure idle, output enable and start; retry/conflict/stale.
    await command(Op.STOP);assert not int(d.core.sample_valid.value)
    cfg=Config(357913941,0,1200,False,False)
    await command(Op.APPLY,cfg)
    r=await command(Op.SET_RUN,run=1)
    assert r["config"][6]==1
    rawcmd=encode(Op.START,seq+1,session);seq+=1
    r=await exchange(rawcmd);before=(obs.commits,obs.resets,obs.starts)
    assert await exchange(rawcmd)==r;assert before==(obs.commits,obs.resets,obs.starts)
    conflict=encode(Op.STOP,seq,session);await exchange(conflict,Error.CONFLICT)
    await exchange(encode(Op.STOP,seq-1,session),Error.STALE)
    # Pause does not enable busy reconfiguration.
    await command(Op.RESTART,Config(178956971,20000))
    r=await command(Op.SET_RUN,run=0)
    assert r["config"][6]==0
    await command(Op.APPLY,Config(1,1),expected=Error.BUSY)
    await command(Op.SET_RUN,run=1)
    # I: unsupported operation and wrong session rejected, then valid request.
    bad=bytearray(encode(Op.STOP,seq+1,session));bad[20:22]=b'\xff\x00';bad[60:]=struct.pack('<I',zlib.crc32(bad[:60]));seq+=1
    await exchange(bytes(bad),Error.OPCODE)
    await exchange(encode(Op.STOP,seq+1,session+1),Error.SESSION)
    await command(Op.RESTART,Config(715827883,-17,4096))
    # Bounded firmware reset-timeout path: testbench holds the reset sequencer
    # active (fault injection only), never substitutes CPU firmware/commands.
    obs.inject_reset_hold=True
    await command(Op.STOP,expected=Error.TIMEOUT)
    obs.inject_reset_hold=False
    await Timer(100,unit='ns')
    await command(Op.RESTART,Config(357913941,37,2048))
    # Smallest duration and negative step endpoint after first capture is frozen.
    await command(Op.RESTART,Config(0xffffffff,-2147483648,1,False))
    r=await command(Op.CLEAR)
    assert not r['csr_errors'] and not (r['status'] & R.STATUS_DONE_STICKY)
    # Capture remains the FIRST waveform despite many successful changes.
    assert await bus.read(0,4112,address=0x2a)==frozen
    assert {1,2,3,4,5,6}<=obs.states
    assert obs.starts>=9 and obs.commits>=9
    obs.running=False
    await task
    out=Path(os.environ['RUNTIME_OUT'])
    (out/'result.json').write_text(json.dumps(dict(result='PASS',physical_validation='NOT_PERFORMED',
        cycles=obs.cycles,exact_samples=obs.samples,commits=obs.commits,starts=obs.starts,
        waveform_resets=obs.resets-1,configurations=obs.tuples,samples_per_configuration=obs.counts,
        command_responses=responses,legacy_capture_exact=True,all_iq_flag_mismatches=0),indent=2)+'\n')
