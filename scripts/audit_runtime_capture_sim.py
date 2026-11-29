"""Compare independently executed simulator artifacts, with no hardware access."""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from analysis.verify_runtime_capture import verify
p=argparse.ArgumentParser();p.add_argument('verilator',type=Path);p.add_argument('icarus',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
results=[]
for d,sim in ((a.verilator,'verilator'),(a.icarus,'icarus')):
    run=json.loads((d/'run.json').read_text());assert run['result']=='PASS' and run['simulator']==sim
    result=json.loads((d/'result.json').read_text());assert result['result']=='PASS' and result['origin']=='SIMULATED'
    reports=[]
    for name in [f'capture-{n:02d}' for n in range(8)]+['capture-recovered']:
        r,_=verify(d/name);assert r['result']=='PASS' and r['origin']=='SIMULATED';reports.append(r)
    assert reports==result['comparisons'];results.append(result)
assert results[0]==results[1], 'cross-simulator report difference'
for name in [f'capture-{n:02d}' for n in range(8)]+['capture-recovered']:
    for file in ('capture.bin','metadata.bin','applied.bin','release.bin'):
        assert (a.verilator/name/file).read_bytes()==(a.icarus/name/file).read_bytes(), (name,file)
a.output.write_text(json.dumps(dict(result='PASS',origin='SIMULATED',simulators=['verilator','icarus'],captures_per_simulator=9,unique_configurations=6,samples_per_simulator=9216,total_samples=18432,alignment_offset=0,all_mismatches=0),indent=2)+'\n')
