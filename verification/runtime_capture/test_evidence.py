"""Negative evidence checks with explicitly synthetic unit fixtures, never hardware."""
import hashlib,json,struct,zlib
import pytest
from analysis.verify_runtime_capture import verify
from host.runtime_capture_protocol import encode,Op,Config
from verification.runtime_capture.test_capture_protocol import metadata,pack
from models.python.chirp import ChirpModel,ChirpConfig

@pytest.fixture
def evidence(tmp_path):
    cfg=Config(178956971,-12);model=ChirpModel();model.tick(ChirpConfig(cfg.start,cfg.step,cfg.length,cfg.repeat),start=True)
    raw=bytearray(b'RFC1'+bytes([1,1,0,4,4,14])+bytes(6))
    for _ in range(1024):
        r=model.tick();word=(r['i']&16383)|((r['q']&16383)<<14)|(1<<28)|(int(r['chirp_start'])<<29)|(int(r['chirp_end'])<<30);raw+=struct.pack('<I',word)
    def ack(op,seq):
        w=[0]*32;w[:12]=[int.from_bytes(b'RS64','little'),1,123,0,seq,op,4,0,0,0,1,2];w[12:20]=cfg.words();return pack(w)
    files={'request.bin':encode(Op.CAPTURE,2,123,config=cfg),'applied.bin':ack(8,2),'lock.bin':ack(9,3),'release.bin':ack(10,4),
           'lock_request.bin':encode(Op.LOCK,3,123,generation=3,config_id=2),'release_request.bin':encode(Op.RELEASE,4,123,generation=3,config_id=2,ticket=3),
           'metadata.bin':pack(metadata()),'metadata_after.bin':pack(metadata()),'capture.bin':bytes(raw),'capture_second.bin':bytes(raw)}
    for n,b in files.items():(tmp_path/n).write_bytes(b)
    manifest=dict(schema='RCAP-EVIDENCE-1',origin='SIMULATED',session=123,generation=3,config_id=2,sha256={n:hashlib.sha256(b).hexdigest() for n,b in files.items()})
    (tmp_path/'manifest.json').write_text(json.dumps(manifest));return tmp_path

def replace(d,name,data):
    (d/name).write_bytes(data);m=json.loads((d/'manifest.json').read_text());m['sha256'][name]=hashlib.sha256(data).hexdigest();(d/'manifest.json').write_text(json.dumps(m))

def test_exact(evidence):
    r,_=verify(evidence);assert r['result']=='PASS' and r['origin']=='SIMULATED' and r['max_absolute_error']==[0,0]

def test_numerical_error(evidence):
    b=bytearray((evidence/'capture.bin').read_bytes());b[20]^=1
    for n in ('capture.bin','capture_second.bin'):replace(evidence,n,b)
    r,_=verify(evidence);assert r['result']=='FAIL' and r['mismatches']['I']==1

@pytest.mark.parametrize('key',['generation','config_id','session'])
def test_stale(evidence,key):
    m=json.loads((evidence/'manifest.json').read_text());m[key]+=1;(evidence/'manifest.json').write_text(json.dumps(m))
    with pytest.raises(ValueError):verify(evidence)

def test_truncated(evidence):
    for n in ('capture.bin','capture_second.bin'):replace(evidence,n,(evidence/n).read_bytes()[:-4])
    with pytest.raises(ValueError):verify(evidence)

def test_hash(evidence):
    p=evidence/'capture.bin';p.write_bytes(p.read_bytes()[:-1])
    with pytest.raises(ValueError):verify(evidence)

def test_phase(evidence):
    w=metadata();w[8]=1
    for n in ('metadata.bin','metadata_after.bin'):replace(evidence,n,pack(w))
    with pytest.raises(ValueError):verify(evidence)

def test_lock_ticket(evidence):
    replace(evidence,'release_request.bin',encode(Op.RELEASE,4,123,generation=3,config_id=2,ticket=999))
    with pytest.raises(ValueError):verify(evidence)

def test_failed_release(evidence):
    w=list(struct.unpack('<32I',(evidence/'release.bin').read_bytes()));w[6]=5;w[7]=16;replace(evidence,'release.bin',pack(w))
    with pytest.raises(ValueError):verify(evidence)

def test_no_origin(evidence):
    m=json.loads((evidence/'manifest.json').read_text());del m['origin'];(evidence/'manifest.json').write_text(json.dumps(m))
    with pytest.raises(ValueError):verify(evidence)
