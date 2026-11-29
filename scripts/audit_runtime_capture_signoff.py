"""Offline milestone gate audit. Reads only local evidence; never accesses hardware."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'reports/milestone6_4b2'
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if a.output.exists():raise FileExistsError('preserving previous audit')
tests={
 'baseline.xml':247,'host-tests-signoff.xml':100,'legacy-parser.xml':40,
 'legacy-cpu-verilator/results.xml':2,'legacy-cpu-icarus/results.xml':2,
 'session-verilator-02/results.xml':1,'session-icarus-02/results.xml':1,
 'cpu-verilator-02/results.xml':1,'cpu-icarus-01/results.xml':1,
 'recovery-verilator-01/results.xml':1,'recovery-icarus-01/results.xml':1}
for name,count in tests.items():
    cases=ET.parse(D/name).findall('.//testcase')
    assert len(cases)==count,(name,len(cases))
    assert not any(c.find(t) is not None for c in cases for t in ('failure','error','skipped')),name
for name in ('legacy-cpu-verilator','legacy-cpu-icarus','cpu-verilator-02','cpu-icarus-01','recovery-verilator-01','recovery-icarus-01'):
    assert json.loads((D/name/'run.json').read_text())['result']=='PASS'
cross=json.loads((D/'cross-simulator.json').read_text());assert cross['result']=='PASS'
assert json.loads((D/'recovery-cross.json').read_text())['result']=='PASS'
build=json.loads((ROOT/'build/lifcl40/runtime_capture/audit.json').read_text())
assert build['result']=='PASS_OFFLINE_BUILD' and build['target_mhz']==12 and build['fmax_mhz']>=12
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(ROOT/build['bitstream'])==build['bitstream_sha256']
assert all(sha(ROOT/n)==h for n,h in build['source_hashes'].items())
original=json.loads((D/'preserved_before.json').read_text())
changed=[n for n,h in original.items() if sha(ROOT/n)!=h]
assert changed==['PROJECT_MEMORY.md'],changed
assert sha(ROOT/'build/lifcl40/cpu_capture/cpu_capture.bit')=='9d46b166c9f3ffbd9069760e72de896fc2b101d9f42f1c3e9ac63052681e78fb'
assert sha(ROOT/'build/lifcl40/runtime_config/runtime.bit')==sha(D/'b1_build/runtime.bit')
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert head=='34fdd8a233282df7633eec7b379020163212693a'
branch=subprocess.check_output(['git','branch','--show-current'],cwd=ROOT,text=True).strip()
result=dict(result='OFFLINE_VERIFIED',physical_validation='NOT_PERFORMED',head=head,branch=branch,
            tests=tests,serial_capture_cross_verification=cross,
            focused_ram_samples_per_simulator=2048,total_complex_samples_across_both_simulators=22528,
            distinct_serial_configurations=6,additional_direct_ram_configurations=2,
            build={k:build[k] for k in ('device','target_mhz','fmax_mhz','setup_slack_ns','utilization','bitstream','bitstream_sha256')},
            preserved_files=len(original)-1,intentionally_updated_preserved_files=changed,
            original_bitstreams_preserved=True,limitations=['No physical transport adapter or hardware qualification','Phase-zero prefix captures only','Single persisted session; global-reset IDs restart','No full new formal proof or long-duration soak'])
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
