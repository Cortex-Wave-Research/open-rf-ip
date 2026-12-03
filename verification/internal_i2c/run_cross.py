"""Run Verilator timing bench and compare every returned byte with Icarus logs."""
import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from verification.internal_i2c.test_internal import SOURCES,validate
D=ROOT/'reports/milestone6_4c7'
B=ROOT/'build/internal_i2c_verilator'
B.mkdir(parents=True,exist_ok=True)
with (D/'compile-verilator.log').open('w') as f:
 subprocess.run(['verilator','--binary','--timing','-Wno-fatal','--top-module','internal_tb','--Mdir',str(B),'-o','sim',*SOURCES],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
results=[]
for case in range(6):
 p=subprocess.run([str(B/'sim'),f'+CASE={case}'],capture_output=True,text=True,timeout=60,check=True)
 (D/f'verilator-{case}.log').write_text(p.stdout+p.stderr)
 result=validate(p.stdout,case)
 old=(D/f'icarus-{case}.log').read_text()
 validate(old,case)
 frames=lambda text:[l for l in text.splitlines() if l.startswith(('DIAG ','STATUS '))]
 assert frames(old)==frames(p.stdout),(case,'cross simulator mismatch')
 results.append(result)
(D/'cross-results.json').write_text(json.dumps(dict(result='PASS',cases=results,identical_frames=True),indent=2)+'\n')
print('PASS: six scenarios, all status and diagnostic bytes identical across simulators')
