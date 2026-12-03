"""25 kHz bus / nominal 12 MHz target, no physical access."""
import subprocess
import struct
from pathlib import Path
import pytest
from host.runtime_protocol import decode_status
ROOT=Path(__file__).resolve().parents[2]
@pytest.fixture(scope='module')
def executable(tmp_path_factory):
    out=tmp_path_factory.mktemp('status')/'sim'
    sources=['verification/status_framing/status_tb.sv',
             'fpga/lifcl40/runtime_config/capture_command_i2c.sv',
             'fpga/lifcl40/runtime_config/capture_command_mailbox.sv',
             'fpga/lifcl40/capture/capture_i2c.sv']
    subprocess.run(['iverilog','-g2012','-s','status_tb','-o',str(out),*sources],cwd=ROOT,check=True,capture_output=True)
    return out
@pytest.mark.parametrize('gap,where',[(0,0),(100_000,0),(1_000_000,1),(9_000_000,0),(11_000_000,0),(11_000_000,1)])
def test_read(executable,gap,where):
    run=subprocess.run(['vvp',str(executable),f'+GAP={gap}',f'+WHERE={where}'],capture_output=True,text=True,check=True,timeout=60)
    (ROOT/f'reports/milestone6_4c2/read-{gap}-{where}.log').write_text(run.stdout)
    frames=[bytes.fromhex(line[5:]) for line in run.stdout.splitlines() if line.startswith('DATA ')]
    assert len(frames)==2
    for raw in frames:
        assert len(raw)==128
        if gap<10_000_000:
            expected=struct.pack('<32I',int.from_bytes(b'RT64','little'),1,0,0,0,0,1,0,*([0]*24))
            assert raw==expected
            assert decode_status(raw)['ready']==1
        elif where==0:
            assert raw==bytes([255])*128
            with pytest.raises(ValueError,match='status framing'):decode_status(raw)
        else:
            assert raw[32:]==bytes([255])*96
            with pytest.raises(ValueError,match='status version/reserved'):decode_status(raw)
