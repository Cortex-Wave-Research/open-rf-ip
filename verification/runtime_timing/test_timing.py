"""Ideal 25 kHz phases and explicit unmeasured USB-gap fault injections."""
import subprocess
import struct
from pathlib import Path
import pytest
from host.runtime_protocol import decode_status
ROOT=Path(__file__).resolve().parents[2]
SOURCES=['verification/runtime_timing/timing_tb.sv','fpga/lifcl40/runtime_config/capture_command_i2c.sv','fpga/lifcl40/runtime_config/capture_command_mailbox.sv','fpga/lifcl40/capture/capture_i2c.sv']
# where: after read ACK, byte32, W address, pointerHI, pointerLO,
# reset after R ACK, invalid pointer, unexpected STOP, repeated chunk gaps.
CASES=[(0,0),(1_000_000,0),(9_000_000,0),(11_000_000,0),(11_000_000,1),
       (11_000_000,2),(11_000_000,3),(16_000_000,4),(0,5),(0,6),(0,7),(1_000_000,8)]
@pytest.fixture(scope='module')
def executable(tmp_path_factory):
    out=tmp_path_factory.mktemp('timing')/'sim'
    p=subprocess.run(['iverilog','-g2012','-s','timing_tb','-o',str(out),*SOURCES],cwd=ROOT,capture_output=True,text=True)
    (ROOT/'reports/milestone6_4c6/icarus-build.log').write_text(p.stdout+p.stderr)
    assert p.returncode==0,p.stderr
    return out

def validate(text,gap,where):
    if where in (2,3):
        assert 'NACK' in text  # watchdog during write phase: cannot complete exchange
        return
    frames=[bytes.fromhex(l[5:]) for l in text.splitlines() if l.startswith('DATA ')]
    assert len(frames)==2 and all(len(r)==128 for r in frames)
    raw=frames[0]
    if where==0 and gap>10_000_000 or where==5:
        assert raw==bytes([255])*128
        with pytest.raises(ValueError,match='status framing'):decode_status(raw)
    elif where==1:
        assert raw[32:]==bytes([255])*96
        with pytest.raises(ValueError):decode_status(raw)
    elif where==6:
        assert raw==bytes(128)  # unmapped pointer produces zero, not FF
    elif where==7:
        assert raw==b'\xa5'+bytes([255])*127
        with pytest.raises(ValueError,match='status framing'):decode_status(raw)
    else:
        assert decode_status(raw)['ready']==1
        assert raw==struct.pack('<32I',int.from_bytes(b'RT64','little'),1,0,0,0,0,1,0,*([0]*24))
    second=decode_status(frames[1])
    assert second['ready']==1
    expected=struct.pack('<32I',int.from_bytes(b'RT64','little'),1,0,0,second['transport_error'],0,1,0,*([0]*24))
    assert frames[1]==expected

@pytest.mark.parametrize('gap,where',CASES)
def test_timing(executable,gap,where):
    p=subprocess.run(['vvp',str(executable),f'+GAP={gap}',f'+WHERE={where}'],text=True,capture_output=True,timeout=60)
    (ROOT/f'reports/milestone6_4c6/icarus-{gap}-{where}.log').write_text(p.stdout+p.stderr)
    assert (p.returncode!=0)==(where in (2,3)),p.stdout
    validate(p.stdout,gap,where)
