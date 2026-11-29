"""Focused actual-CPU abort and duplicate-capture test; direct RAM comparison.

This complements full I²C downloads in runtime_cocotb; it does not claim a host
readback acquisition. All samples are SIMULATED and observed directly in RAM.
"""
import json,os
from pathlib import Path
import cocotb
from cocotb.triggers import Timer
from verification.runtime.runtime_cocotb import Serial
from verification.runtime_capture.runtime_cocotb import Transport
from host.runtime_capture_protocol import Config,Op,Error,encode,decode_metadata
from host.runtime_capture_client import Client,CommandRejected
from models.python.chirp import ChirpModel,ChirpConfig

@cocotb.test()
async def abort_duplicate(d):
    running=True
    async def clock():
        while running:
            d.clk.value=0;await Timer(5,unit='ns');d.clk.value=1;await Timer(5,unit='ns')
    task=cocotb.start_soon(clock());d.rst.value=1;d.scl.value=1;d.master_low.value=0
    await Timer(100,unit='ns');d.rst.value=0
    for _ in range(1000):
        if int(d.core.ready.value):break
        await Timer(100,unit='ns')
    else:raise AssertionError('boot timeout')
    t=Transport(Serial(d));c=Client(t,0x642642,timeout=.02);await c.command(Op.OPEN)
    def compare(cfg):
        model=ChirpModel();model.tick(ChirpConfig(cfg.start,cfg.step,cfg.length,cfg.repeat),start=True)
        words=[]
        for k in range(1024):
            r=model.tick();expected=(r['i']&16383)|((r['q']&16383)<<14)|(1<<28)|(int(r['chirp_start'])<<29)|(int(r['chirp_end'])<<30)
            actual=int(d.core.capture.store.ram[k].value)
            assert actual==expected,(k,actual,expected);words.append(actual)
        return words
    cfg=Config(178956971,0,1024,False)
    frame=encode(Op.CAPTURE,c.next_sequence,c.session,config=cfg);c.next_sequence+=1
    await c._execute(frame);words=compare(cfg)
    meta=decode_metadata(await t.read(0x2a,0x1200,128));assert meta['generation']==1
    await c._execute(frame);assert compare(cfg)==words and int(d.core.capture.generation.value)==1
    ids=dict(generation=1,config_id=meta['config_id']);lock=await c.command(Op.LOCK,**ids)
    try:await c.command(Op.ABORT_CAPTURE)
    except CommandRejected as e:assert e.result['error']==Error.LOCKED
    else:raise AssertionError('abort must respect protected download')
    assert compare(cfg)==words
    await c.command(Op.RELEASE,**ids,ticket=lock['sequence'])
    await c.command(Op.ABORT_CAPTURE)
    assert int(d.core.capture.capture_error.value)==3 and not int(d.core.capture.metadata_valid.value)
    cfg2=Config(715827883,53687,2048,True);await c.command(Op.CAPTURE,config=cfg2);compare(cfg2)
    assert int(d.core.capture.generation.value)==2
    assert not int(d.core.fault.value) and not int(d.core.bus_fault.value)
    Path(os.environ['RUNTIME_OUT'],'result.json').write_text(json.dumps(dict(result='PASS',origin='SIMULATED',observation='direct capture RAM, not host readback',captures=2,samples_compared=2048,all_mismatches=0,duplicate_no_reexecute=True,locked_abort_rejected=True,abort_recovery=True),indent=2)+'\n')
    running=False;await task
