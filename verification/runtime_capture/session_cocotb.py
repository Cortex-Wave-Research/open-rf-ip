"""Capture ownership tests; no waveform or firmware claims from this unit test."""
import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def ownership(d):
    running=True
    async def clock():
        while running:
            d.clk.value=0;await Timer(5,unit='ns')
            d.clk.value=1;await Timer(5,unit='ns')
    task=cocotb.start_soon(clock())
    async def cycles(n=1): await Timer(n*10,unit='ns')
    async def write(a,v):
        d.addr.value=a;d.wdata.value=v;d.we.value=1;d.req.value=1
        await cycles();d.req.value=0;d.we.value=0;await cycles()
    async def read(a):
        d.addr.value=a;await cycles();return int(d.rdata.value)
    async def action(v):
        await write(0x220,v);return await read(0x224)
    async def begin(seq):
        assert await action(1)==0
        await write(0x234,seq);assert await action(3)==0
    async def samples():
        for i in range(1024):
            d.valid.value=1;d.chirp_start.value=int(i==0)
            d.i_sample.value=i;d.q_sample.value=-i
            await cycles()
        d.valid.value=0;d.chirp_start.value=0;await cycles(3)
        assert await read(0x200)==4
        assert await read(0x218)==1024
    async def publish():
        assert await action(2)==12
        for n in range(32):await write(0x280+4*n,0x10203000+n)
        assert await action(2)==0
        for n in range(128):
            d.byte_address.value=0x1200+n;await cycles(2)
            assert int(d.read_data.value)==((0x10203000+n//4)>>(8*(n%4)))&255
    for n in ('req','we','addr','wdata','valid','chirp_start','chirp_end','byte_address','i_sample','q_sample'):getattr(d,n).value=0
    d.access_ok.value=1;d.rst.value=1;await cycles(5);d.rst.value=0;await cycles(2)
    await begin(7);await samples();await publish()
    await write(0x228,1);await write(0x22c,7);await write(0x230,9)
    assert await action(5)==0
    assert await action(1)==14
    assert await action(4)==14
    await write(0x230,10);assert await action(6)==15
    await write(0x230,9);assert await action(6)==0
    await write(0x230,11);assert await action(5)==0
    await cycles(400);assert await action(6)==16
    await write(0x230,12);assert await action(5)==0
    assert await action(6)==0
    await begin(8);assert await read(0x204)==2
    assert await read(0x21c)==0
    d.valid.value=1;d.chirp_start.value=1;await cycles();d.valid.value=0;d.chirp_start.value=0
    await cycles(5);assert await read(0x208)==1
    assert await read(0x218)==1
    await begin(9);await cycles(2200);assert await read(0x208)==2
    assert await action(4)==0
    await begin(10);await samples();await publish()
    assert await read(0x204)==4
    running=False;await task
