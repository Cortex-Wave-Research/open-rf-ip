import struct,zlib
import pytest
from host.runtime_protocol import Config,Op,encode,decode_request,decode_result

@pytest.mark.parametrize('start',[0,178956971,357913941,715827883,0xffffffff])
@pytest.mark.parametrize('step',[-2147483648,-1,0,53687,2147483647])
def test_integer_roundtrip(start,step):
    config=Config(start,step)
    raw=encode(Op.RESTART,1,0x123456789abcdef0,config)
    assert len(raw)==64
    decoded=decode_request(raw)
    assert decoded['payload']==config.words()
    assert raw[:8]==b'OR64\x01\0\x40\0'
    assert raw[8:16]==bytes.fromhex('f0debc9a78563412')

@pytest.mark.parametrize('offset',[0,4,6,8,16,20,22,24,56,60,63])
def test_corrupt_byte_fails_crc(offset):
    raw=bytearray(encode(Op.OPEN,0,1));raw[offset]^=1
    with pytest.raises(ValueError):decode_request(raw)

@pytest.mark.parametrize('n',[0,1,63,65,128])
def test_bad_length(n):
    with pytest.raises(ValueError):decode_request(bytes(n))

@pytest.mark.parametrize('config',[Config(-1,0),Config(1<<32,0),Config(1,1<<31),Config(1,-(1<<31)-1),Config(1,0,0),Config(1,0,1<<32)])
def test_invalid_config(config):
    with pytest.raises(ValueError):encode(Op.APPLY,1,1,config)

def test_crc_and_result():
    assert zlib.crc32(b'123456789')==0xcbf43926
    words=[0]*32;words[:8]=[0x34365352,1,1,0,1,6,4,0]
    raw=struct.pack('<31I',*words[:31]);raw+=struct.pack('<I',zlib.crc32(raw))
    assert decode_result(raw)['sequence']==1
    with pytest.raises(ValueError):decode_result(raw[:-1]+b'\0')
