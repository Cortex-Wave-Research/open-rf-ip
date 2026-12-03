import subprocess
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[2]
D=ROOT/'reports/milestone6_4c9'
RTL='fpga/lifcl40/runtime_watchdog/watchdog_command_i2c.sv'
@pytest.mark.parametrize('sim',['icarus','verilator'])
def test_parameters(tmp_path,sim):
    src=['verification/watchdog/parameter_tb.sv',RTL]
    if sim=='icarus':args=['iverilog','-g2012','-s','parameter_tb','-o',str(tmp_path/'sim'),*src];run=['vvp',str(tmp_path/'sim')]
    else:args=['verilator','--binary','--timing','-Wno-fatal','--top-module','parameter_tb','--Mdir',str(tmp_path/'obj'),'-o','sim',*src];run=[str(tmp_path/'obj/sim')]
    p=subprocess.run(args,cwd=ROOT,text=True,capture_output=True,timeout=120)
    (D/f'parameter-{sim}-compile.log').write_text(p.stdout+p.stderr)
    assert p.returncode==0,p.stderr
    p=subprocess.run(run,cwd=ROOT,text=True,capture_output=True,timeout=15)
    (D/f'parameter-{sim}.log').write_text(p.stdout+p.stderr)
    assert p.returncode==0 and p.stdout.count('PARAM PASS')==10,p.stdout+p.stderr
@pytest.mark.parametrize('value',[-1,0,12000001,2147483647])
def test_invalid_parameter(tmp_path,value):
    # The guard is a constant generate branch; invalid elaborations must fail.
    args=['iverilog','-g2012','-s','watchdog_command_i2c','-P',f'watchdog_command_i2c.TIMEOUT_CYCLES={value}','-o',str(tmp_path/'sim'),RTL]
    p=subprocess.run(args,cwd=ROOT,text=True,capture_output=True,timeout=15);assert p.returncode==0,p.stderr
    p=subprocess.run(['vvp',str(tmp_path/'sim')],cwd=ROOT,text=True,capture_output=True,timeout=15)
    (D/f'invalid-{value}.log').write_text(p.stdout+p.stderr)
    assert p.returncode!=0 and 'TIMEOUT_CYCLES must be in 1..12000000' in p.stdout
