"""Offline RCAP evidence validation and exact independent fixed-point comparison."""
import argparse,csv,hashlib,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from host.runtime_capture_protocol import decode_metadata,decode_result,decode_request
from models.python.chirp import ChirpModel,ChirpConfig
from fpga.lifcl40.capture.capture_format import decode

def verify(directory):
    d=Path(directory);manifest=json.loads((d/'manifest.json').read_text())
    if manifest.get('schema')!='RCAP-EVIDENCE-1' or manifest.get('origin') not in ('SIMULATED','HARDWARE_READBACK'):raise ValueError('acquisition provenance required')
    names=('request.bin','applied.bin','lock.bin','release.bin','metadata.bin','metadata_after.bin','capture.bin','capture_second.bin','lock_request.bin','release_request.bin')
    files={n:(d/n).read_bytes() for n in names}
    if set(manifest['sha256'])!=set(names):raise ValueError('manifest file set')
    for n,b in files.items():
        if hashlib.sha256(b).hexdigest()!=manifest['sha256'][n]:raise ValueError(f'hash mismatch: {n}')
    if files['capture.bin']!=files['capture_second.bin'] or files['metadata.bin']!=files['metadata_after.bin']:raise ValueError('double-read consistency')
    m=decode_metadata(files['metadata.bin']);req=decode_request(files['request.bin']);a=decode_result(files['applied.bin']);lock=decode_result(files['lock.bin']);release=decode_result(files['release.bin'])
    for r,op in ((a,8),(lock,9),(release,10)):
        if r['session']!=m['session'] or r['opcode']!=op or r['state']!=4 or r['error']!=0:raise ValueError('command acceptance proof')
    for name,result,opcode,payload in (
        ('lock_request.bin',lock,9,(m['generation'],m['config_id'],0,0,0,0,0,0)),
        ('release_request.bin',release,10,(m['generation'],m['config_id'],lock['sequence'],0,0,0,0,0))):
        request=decode_request(files[name])
        if (request['session'],request['sequence'],request['opcode'],request['payload'])!=(m['session'],result['sequence'],opcode,payload):raise ValueError('download lock identity proof')
    if not a['sequence']<lock['sequence']<release['sequence']:raise ValueError('acknowledgement order')
    if (req['session'],req['sequence'],req['opcode'],req['payload'])!=(m['session'],m['config_id'],8,m['config'].words()):raise ValueError('capture request association')
    if (a['sequence'],a['epoch'],a['config_sequence'],a['config'])!=(m['config_id'],m['epoch'],m['csr_sequence'],m['config'].words()):raise ValueError('applied configuration association')
    if any(manifest[k]!=m[k] for k in ('session','generation','config_id')):raise ValueError('stale manifest identity')
    rows=decode(files['capture.bin'])
    if len(rows)!=1024:raise ValueError('incomplete capture')
    if (d/'capture.csv').exists():
        with (d/'capture.csv').open(newline='') as f:
            reader=csv.reader(f)
            if next(reader)!=['index','I','Q','valid','chirp_start','chirp_end']:raise ValueError('CSV schema')
            saved=[tuple(map(int,row)) for row in reader]
        if saved!=[tuple(row) for row in rows]:raise ValueError('raw/CSV inequality')
    c=m['config'];model=ChirpModel();model.tick(ChirpConfig(c.start,c.step,c.length,c.repeat),start=True)
    fields=('I','Q','valid','chirp_start','chirp_end');bad=[0]*5;maxerr=[0,0];squares=[0,0];records=0
    for idx,row in enumerate(rows):
        if row[0]!=idx:raise ValueError('sample index alignment')
        ref=model.tick();expected=(ref['i'],ref['q'],int(ref['valid']),int(ref['chirp_start']),int(ref['chirp_end']))
        diffs=[int(x)-int(y) for x,y in zip(row[1:],expected)]
        records+=any(diffs)
        for j,v in enumerate(diffs):bad[j]+=v!=0
        for j in (0,1):maxerr[j]=max(maxerr[j],abs(diffs[j]));squares[j]+=diffs[j]*diffs[j]
    report=dict(result='PASS' if not records else 'FAIL',origin=manifest['origin'],samples=1024,
                generation=m['generation'],config_id=m['config_id'],alignment_offset=0,
                mismatches=dict(zip(fields,bad)),mismatched_records=records,max_absolute_error=maxerr,
                rms_error=[math.sqrt(x/1024) for x in squares],raw_equality=True,
                qualification='Offline simulation evidence' if manifest['origin']=='SIMULATED' else 'Owner acquisition provenance required; bytes alone do not authenticate physical hardware')
    return report,rows

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    report,rows=verify(a.directory)
    a.output.mkdir(parents=True,exist_ok=False)
    (a.output/'comparison.json').write_text(json.dumps(report,indent=2)+'\n')
    with (a.output/'capture.csv').open('x',newline='') as f:
        w=csv.writer(f);w.writerow(('index','I','Q','valid','chirp_start','chirp_end'));w.writerows(rows)
    print(json.dumps(report,indent=2))
    if report['result']!='PASS':raise SystemExit(1)
if __name__=='__main__':main()
