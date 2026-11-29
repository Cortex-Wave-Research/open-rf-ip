import struct,zlib
import pytest
from host.runtime_capture_protocol import *

@pytest.mark.parametrize('op',[Op.CAPTURE,Op.LOCK,Op.RELEASE,Op.ABORT_CAPTURE])
def test_extension(op):
    args={Op.CAPTURE:dict(config=Config(178956971,-2)),Op.LOCK:dict(generation=3,config_id=2),Op.RELEASE:dict(generation=3,config_id=2,ticket=7),Op.ABORT_CAPTURE:{}}[op]
    r=decode_request(encode(op,8,123,**args));assert r['opcode']==op and r['sequence']==8

@pytest.mark.parametrize('length',[0,1,1023,2**32])
def test_short(length):
    with pytest.raises(ValueError):encode(Op.CAPTURE,1,123,config=Config(1,0,length))

@pytest.mark.parametrize('seq',[0,-1,2**32])
def test_sequence(seq):
    with pytest.raises(ValueError):encode(Op.CAPTURE,seq,1,config=Config(1,0))

def metadata():
    w=[0]*32;w[:12]=[int.from_bytes(b'RC64','little'),1,3,2,123,0,2,1,0,1024,3,0]
    w[12:20]=Config(178956971,-12).words();w[20:24]=[0x600d600d,14,32,12000000]
    return w

def pack(w):
    raw=struct.pack('<31I',*w[:31]);return raw+struct.pack('<I',zlib.crc32(raw))

def test_metadata():
    m=decode_metadata(pack(metadata()));assert m['config'].step==-12 and m['generation']==3

@pytest.mark.parametrize('index,value',[(1,2),(2,0),(3,0),(6,0),(7,0),(8,1),(9,1023),(10,1),(11,1),(12,0),(13,1),(16,1023),(17,2),(18,0),(19,1),(20,0),(21,12),(22,16),(23,24000000),(24,1)])
def test_metadata_rejection(index,value):
    w=metadata();w[index]=value
    with pytest.raises(ValueError):decode_metadata(pack(w))

def test_crc():
    b=bytearray(pack(metadata()));b[40]^=1
    with pytest.raises(ValueError):decode_metadata(b)

def test_legacy_byte_identity():
    from host.runtime_protocol import encode as old
    for op in (Op.OPEN,Op.STOP,Op.CLEAR):assert encode(op,0 if op==Op.OPEN else 1,123)==old(op,0 if op==Op.OPEN else 1,123)
