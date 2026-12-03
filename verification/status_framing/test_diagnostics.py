import asyncio
import struct
import pytest
from host.runtime_capture_client import Client
from host.runtime_protocol import decode_status
from host.identification_diagnostics import decode_identification
@pytest.mark.parametrize('raw,detail',[(bytes(128),'all_zero=True'),(bytes([255])*128,'all_ff=True'),(b'RS64'+bytes(124),'RS64@0'),(b'xRT64'+bytes(123),'RT64@1'),(b'RT64','length=4'),(b'RT64'+bytes(124),'status version/reserved')])
def test_invalid_status(raw,detail):
    class Transport:
        evidence_kind='SIMULATED'
        async def read(self,a,p,n):
            if a==0x2a:return struct.pack('<4sIII',b'RCAP',1,1024,128)
            return raw
    client=Client(Transport(),1)
    with pytest.raises(ValueError) as caught:asyncio.run(client.identify())
    msg=str(caught.value)
    assert detail in msg
    assert 'device=0x2B register=0x1200 expected=RT64' in msg
    assert f'first16={raw[:16].hex(" ")}' in msg
    assert not client.busy

def test_no_unrelated_bytes_printed():
    raw=bytes(16)+b'SECRET_NOT_PUBLIC'+bytes(96)
    with pytest.raises(ValueError) as caught:decode_identification(raw,0x2b,0x1200,decode_status)
    assert 'SECRET' not in str(caught.value)

def test_protocol_error_distinct_from_framing():
    raw=struct.pack('<32I',int.from_bytes(b'RT64','little'),2,*([0]*30))
    with pytest.raises(ValueError,match='status version/reserved'):decode_identification(raw,0x2b,0x1200,decode_status)
