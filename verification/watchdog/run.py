"""Offline real-time I2C schedules on both simulators; no physical access."""
import argparse,json,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.read_watchdog_diagnostics import decode
from host.runtime_protocol import decode_status
D=ROOT/'reports/milestone6_4c9'
SOURCES=['verification/watchdog/watchdog_tb.sv','fpga/lifcl40/runtime_watchdog/watchdog_command_i2c.sv','fpga/lifcl40/runtime_watchdog/watchdog_diagnostic_bank.sv','fpga/lifcl40/runtime_config/capture_command_mailbox.sv','fpga/lifcl40/capture/capture_i2c.sv']
def validate(text,case):
    ds=[bytes.fromhex(l[5:]) for l in text.splitlines() if l.startswith('DIAG ')]
    raws=[bytes.fromhex(l[7:]) for l in text.splitlines() if l.startswith('STATUS ')]
    assert len(ds)==3 and ds[1]==ds[2]
    before,after,_=[decode(d) for d in ds]
    assert before['counters']==dict(zip(before['counters'],[0]*9+[1]))
    assert all(decode(d)['diagnostic_version']==2 for d in ds)
    expected=[2,1,1,1,1,128,128,0,1,1]
    if case in (8,9):expected=[4,2,2,2,2,256,256,0,2,1]
    if case==5:expected=[4,2,2,2,2,129,128,1,1,1]
    if case==6:expected=[3,1,2,1,1,128,128,0,1,1]
    if case==7:expected=[3,1,1,1,1,128,128,0,2,1]
    if case==10:expected=[3,2,1,1,1,128,128,1,1,1]
    assert list(after['counters'].values())==expected,(case,after,expected)
    assert after['last_fault_idle_cycles']==(1199999 if case in (5,10) else 0)
    assert after['last_fault_state']==(7 if case==5 else 4 if case==10 else 15)
    assert len(raws)==(2 if case in (5,8,9) else 1)
    for i,raw in enumerate(raws):
        if case==5 and i==0:assert raw==b'\xff'*128;continue
        status=decode_status(raw)
        transport_error=2 if case in (5,10) else 0
        assert raw==struct.pack('<32I',int.from_bytes(b'RT64','little'),1,0,0,transport_error,0,1,0,*([0]*24))
        assert status['ready']==1 and status['pending']==0
    assert text.count('RCAP PASS')==(3 if case==9 else 2)
    return dict(case=case,diagnostic=after,status_frames=len(raws))
def main():
    p=argparse.ArgumentParser();p.add_argument('--sim',choices=['icarus','verilator'],required=True);p.add_argument('--case',type=int);a=p.parse_args()
    D.mkdir(parents=True,exist_ok=True);B=ROOT/f'build/watchdog-{a.sim}';B.mkdir(parents=True,exist_ok=True)
    if a.sim=='icarus':args=['iverilog','-g2012','-s','watchdog_tb','-o',str(B/'sim'),*SOURCES];command=['vvp',str(B/'sim')]
    else:args=['verilator','--binary','--timing','-Wno-fatal','--top-module','watchdog_tb','--Mdir',str(B),'-o','sim',*SOURCES];command=[str(B/'sim')]
    with (D/f'compile-{a.sim}.log').open('w') as f:subprocess.run(args,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
    results=[]
    for case in range(11) if a.case is None else [a.case]:
        print(f'{a.sim} case {case}',flush=True)
        r=subprocess.run(command+[f'+CASE={case}'],cwd=ROOT,text=True,capture_output=True,timeout=180)
        (D/f'{a.sim}-{case}.log').write_text(r.stdout+r.stderr)
        assert r.returncode==0,r.stdout+r.stderr
        results.append(validate(r.stdout,case))
    (D/f'{a.sim}-results.json').write_text(json.dumps(results,indent=2)+'\n')
    print('PASS',len(results),flush=True)
if __name__=='__main__':main()
