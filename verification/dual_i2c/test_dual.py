"""Shared ideal open-drain bus at 25 kHz; no physical access."""
import subprocess
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[2]
SOURCES=['verification/dual_i2c/dual_tb.sv','fpga/lifcl40/runtime_config/capture_command_i2c.sv','fpga/lifcl40/runtime_config/capture_command_mailbox.sv','fpga/lifcl40/capture/capture_i2c.sv']
@pytest.fixture(scope='module')
def executable(tmp_path_factory):
    out=tmp_path_factory.mktemp('dual')/'sim'
    p=subprocess.run(['iverilog','-g2012','-s','dual_tb','-o',str(out),*SOURCES],cwd=ROOT,capture_output=True,text=True)
    log=ROOT/'reports/milestone6_4c3';log.mkdir(exist_ok=True)
    (log/'compile-icarus.log').write_text(p.stdout+p.stderr)
    assert p.returncode==0,p.stderr
    return out
@pytest.mark.parametrize('case',range(17))
def test_dual(executable,case):
    p=subprocess.run(['vvp',str(executable),f'+CASE={case}'],capture_output=True,text=True,timeout=60)
    (ROOT/f'reports/milestone6_4c3/case-{case:02d}.log').write_text(p.stdout+p.stderr)
    assert p.returncode==0,p.stdout+p.stderr
    assert f'CASE {case} RECOVERY_PASS' in p.stdout
    validate_trace(case,p.stdout)

def validate_trace(case, trace):
    if case in (1,3,12,13):
        assert 'START_DETECTED cmd=0 legacy=0' in trace
        source='cmd_low=1 legacy_low=0' if case in (1,12) else 'cmd_low=0 legacy_low=1'
        assert f'PROBE byte=54 ack=1 {source}' in trace
        assert 'PROBE byte=11 ack=0 cmd_low=0 legacy_low=0' in trace
        assert 'PROBE_DATA' not in trace
    if case in (4,5,14):
        assert 'START_DETECTED cmd=1 legacy=1' in trace
        assert ' ack=0 ' not in trace
        assert 'PROBE_DATA 52434150010000000004000080000000' in trace
