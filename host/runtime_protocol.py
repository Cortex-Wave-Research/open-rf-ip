"""Protocol v1 codecs only: no USB imports or device access."""
from dataclasses import dataclass
from enum import IntEnum
import struct
import zlib

class Op(IntEnum):
    OPEN=1; APPLY=2; START=3; SET_RUN=4; STOP=5; RESTART=6; CLEAR=7
class State(IntEnum):
    IDLE=0; RECEIVED=1; VALIDATED=2; APPLYING=3; APPLIED=4; REJECTED=5; ERROR=6
class Error(IntEnum):
    OK=0; FRAME=1; CRC=2; SESSION=3; STALE=4; CONFLICT=5; OPCODE=6
    CONFIG=7; BUSY=8; CSR=9; TIMEOUT=10; BUS=11; STATE=12; CAPTURE_BUSY=13

@dataclass(frozen=True)
class Config:
    start: int
    step: int
    length: int=10000
    repeat: bool=True
    enable: bool=True
    def words(self):
        if not 0<=self.start<2**32 or not -(2**31)<=self.step<2**31 or not 1<=self.length<2**32:
            raise ValueError('configuration outside compact integer ranges')
        if self.repeat not in (False,True) or self.enable not in (False,True):
            raise ValueError('Boolean required')
        return (1,0,self.start,self.step & 0xffffffff,self.length,int(self.repeat),int(self.enable),0)

def encode(op, sequence, session, config=None, run=None):
    op=Op(op)
    if not 0<session<2**64 or not 0<=sequence<2**32: raise ValueError('session/sequence range')
    if (op==Op.OPEN)!=(sequence==0): raise ValueError('OPEN must use sequence zero')
    payload=(0,)*8
    if op in (Op.APPLY,Op.RESTART):
        if config is None: raise ValueError('configuration required')
        payload=config.words()
        if op==Op.RESTART and not config.enable: raise ValueError('restart requires output enable')
    elif config is not None: raise ValueError('unexpected configuration')
    if op==Op.SET_RUN:
        if run not in (0,1): raise ValueError('run Boolean required')
        payload=(int(run),)+(0,)*7
    elif run is not None: raise ValueError('unexpected run')
    raw=struct.pack('<4sHHQIHH8II',b'OR64',1,64,session,sequence,op,0,*payload,0)
    return raw+struct.pack('<I',zlib.crc32(raw))

def decode_request(raw):
    if len(raw)!=64: raise ValueError('frame length')
    if zlib.crc32(raw[:60])!=int.from_bytes(raw[60:],'little'): raise ValueError('CRC')
    magic,version,length,session,seq,op,flags,*tail=struct.unpack('<4sHHQIHH8III',raw)
    if magic!=b'OR64' or version!=1 or length!=64 or flags or tail[8]: raise ValueError('envelope')
    return dict(session=session,sequence=seq,opcode=op,payload=tuple(tail[:8]))

def decode_result(raw):
    if len(raw)!=128 or raw[:4]!=b'RS64': raise ValueError('result framing')
    w=struct.unpack('<32I',raw)
    if w[1]!=1 or any(w[20:31]) or zlib.crc32(raw[:124])!=w[31]: raise ValueError('result version/reserved/CRC')
    return dict(session=w[2]|w[3]<<32,sequence=w[4],opcode=w[5],state=State(w[6]),error=Error(w[7]),
                status=w[8],csr_errors=w[9],config_sequence=w[10],epoch=w[11],config=w[12:20])

def decode_status(raw):
    if len(raw)!=128 or raw[:4]!=b'RT64': raise ValueError('status framing')
    w=struct.unpack('<32I',raw)
    if w[1]!=1 or any(w[8:]): raise ValueError('status version/reserved')
    return dict(state=State(w[2]),pending=w[3],transport_error=w[4],epoch=w[5],ready=w[6],fault=w[7])
