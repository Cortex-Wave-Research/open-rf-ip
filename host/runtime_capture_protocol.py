"""RCAP v1 extension codecs. No hardware imports or transport side effects."""
import struct
import zlib
from enum import IntEnum
from host.runtime_protocol import Config, State, decode_request, decode_status, encode as encode_v1

class Op(IntEnum):
    OPEN=1; APPLY=2; START=3; SET_RUN=4; STOP=5; RESTART=6; CLEAR=7
    CAPTURE=8; LOCK=9; RELEASE=10; ABORT_CAPTURE=11

class Error(IntEnum):
    OK=0; FRAME=1; CRC=2; SESSION=3; STALE=4; CONFLICT=5; OPCODE=6
    CONFIG=7; BUSY=8; CSR=9; TIMEOUT=10; BUS=11; STATE=12; CAPTURE_BUSY=13
    LOCKED=14; STALE_CAPTURE=15; LOCK_EXPIRED=16; CAPTURE_ERROR=17

def encode(op,sequence,session,config=None,run=None,generation=None,config_id=None,ticket=None):
    op=Op(op)
    if op<8:
        if any(v is not None for v in (generation,config_id,ticket)):raise ValueError('unexpected capture identity')
        return encode_v1(op,sequence,session,config,run)
    if not 0<session<2**64 or not 0<sequence<2**32:raise ValueError('session/sequence range')
    if run is not None:raise ValueError('unexpected run')
    payload=(0,)*8
    if op==Op.CAPTURE:
        if config is None or not config.enable or config.length<1024:raise ValueError('capture needs enabled configuration and length >=1024')
        if any(v is not None for v in (generation,config_id,ticket)):raise ValueError('unexpected capture identity')
        payload=config.words()
    else:
        if config is not None:raise ValueError('unexpected configuration')
        if op in (Op.LOCK,Op.RELEASE):
            if any(v is None or not 0<v<2**32 for v in (generation,config_id)):raise ValueError('capture identity range')
            if op==Op.RELEASE and (ticket is None or not 0<ticket<2**32):raise ValueError('ticket range')
            if op==Op.LOCK and ticket is not None:raise ValueError('LOCK ticket is command sequence')
            payload=(generation,config_id,ticket or 0)+(0,)*5
        elif any(v is not None for v in (generation,config_id,ticket)):raise ValueError('unexpected capture identity')
    raw=struct.pack('<4sHHQIHH8II',b'OR64',1,64,session,sequence,op,0,*payload,0)
    return raw+struct.pack('<I',zlib.crc32(raw))

def decode_result(raw):
    if len(raw)!=128 or raw[:4]!=b'RS64':raise ValueError('result framing')
    w=struct.unpack('<32I',raw)
    if w[1]!=1 or any(w[20:31]) or zlib.crc32(raw[:124])!=w[31]:raise ValueError('result version/reserved/CRC')
    return dict(session=w[2]|w[3]<<32,sequence=w[4],opcode=w[5],state=State(w[6]),error=Error(w[7]),status=w[8],csr_errors=w[9],config_sequence=w[10],epoch=w[11],config=w[12:20])

def decode_feature(raw):
    if raw!=struct.pack('<4sIII',b'RCAP',1,1024,128):raise ValueError('RCAP capability mismatch')
    return dict(version=1,samples=1024,metadata_bytes=128)

def decode_metadata(raw):
    if len(raw)!=128 or raw[:4]!=b'RC64':raise ValueError('metadata framing')
    w=struct.unpack('<32I',raw)
    if w[1]!=1 or zlib.crc32(raw[:124])!=w[31] or any(w[24:31]):raise ValueError('metadata version/reserved/CRC')
    if not w[2] or not w[3] or not (w[4]|w[5]) or not w[6] or w[7]!=1:raise ValueError('metadata identity/commit')
    if w[8]!=0 or w[9]!=1024 or w[10]!=3 or w[11]!=0:raise ValueError('incomplete capture or phase contract')
    if w[20:24]!=(0x600d600d,14,32,12000000):raise ValueError('firmware/numerical contract')
    cfg=Config(w[14],w[15] if w[15]<2**31 else w[15]-2**32,w[16],w[17],w[18])
    if cfg.words()!=w[12:20] or not cfg.enable or cfg.length<1024:raise ValueError('metadata configuration')
    return dict(generation=w[2],config_id=w[3],session=w[4]|w[5]<<32,epoch=w[6],csr_sequence=w[7],phase=w[8],count=w[9],config=cfg,firmware=w[20])
