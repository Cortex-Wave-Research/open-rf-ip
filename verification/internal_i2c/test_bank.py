import subprocess
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[2]
@pytest.mark.parametrize('sim',['icarus','verilator'])
def test_bank(tmp_path,sim):
    src=['verification/internal_i2c/bank_tb.sv','fpga/lifcl40/runtime_diagnostic/i2c_diagnostic_bank.sv']
    if sim=='icarus':
        compile=['iverilog','-g2012','-s','bank_tb','-o',str(tmp_path/'sim'),*src]
        run=['vvp',str(tmp_path/'sim')]
    else:
        compile=['verilator','--binary','--timing','-Wno-fatal','--top-module','bank_tb','--Mdir',str(tmp_path/'obj'),'-o','sim',*src]
        run=[str(tmp_path/'obj/sim')]
    p=subprocess.run(compile,cwd=ROOT,capture_output=True,text=True,timeout=60)
    log=p.stdout+p.stderr
    assert p.returncode==0,log
    p=subprocess.run(run,cwd=ROOT,capture_output=True,text=True,timeout=20)
    log+=p.stdout+p.stderr
    (ROOT/f'reports/milestone6_4c7/bank-{sim}.log').write_text(log)
    assert p.returncode==0 and 'BANK PASS' in p.stdout,log
