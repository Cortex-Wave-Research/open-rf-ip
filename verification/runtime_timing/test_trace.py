import json,logging,struct
from unittest.mock import Mock
import pytest
from scripts import diagnose_runtime_trace as trace
GOOD=struct.pack('<32I',int.from_bytes(b'RT64','little'),1,0,0,0,0,1,0,*([0]*24))
@pytest.mark.parametrize('bad',[False,True])
def test_trace(bad):
    logger=logging.getLogger('pyftdi.i2c');before=(logger.level,logger.propagate,list(logger.handlers))
    class I2cNackError(Exception):pass
    class Port:
        def exchange(self,pointer,n,**kw):
            assert pointer==b'\x12\x00' and n==128 and kw==dict(start=True,relax=True)
            for message in ('prolog 0x2b','- write 2 bytes: payload','prolog 0x2b','- read 128 byte(s)','unrelated secret'):
                logger.debug(message)
            logger.debug('epilog')
            if bad:raise I2cNackError()
            return GOOD
    result=trace.traced_attempt(Port())
    assert result['outcome']==('NACK' if bad else 'PASS')
    assert len(result['host_stage_events'])==5
    assert 'secret' not in json.dumps(result) and 'payload' not in json.dumps(result)
    assert before==(logger.level,logger.propagate,list(logger.handlers))

def test_output_protection(tmp_path,monkeypatch):
    mock=Mock(side_effect=AssertionError('no opening'));monkeypatch.setattr(trace,'experiment',mock)
    path=tmp_path/'existing';path.write_text('preserve')
    with pytest.raises(FileExistsError):trace.main(['--execute','--output',str(path)])
    mock.assert_not_called();assert path.read_text()=='preserve'

def test_no_execute(monkeypatch):
    mock=Mock(side_effect=AssertionError('no opening'));monkeypatch.setattr(trace,'experiment',mock)
    assert trace.main([])==0;mock.assert_not_called()

def mock_trace_worker(connection):
    import sys
    from types import SimpleNamespace
    class Controller:
        def set_retry_count(self,n):assert n==1
        def configure(self,url,**options):
            assert url==trace.base.URL
            assert options==dict(frequency=25000,clockstretching=False)  # latency remains default
        def get_port(self,a):assert a==0x2b;return self
        def exchange(self,pointer,n,**kw):
            assert pointer==b'\x12\x00' and n==128
            assert kw==dict(start=True,relax=True)
            log=logging.getLogger('pyftdi.i2c')
            for label in ('prolog 0x2b','- write 2 bytes','prolog 0x2b','- read 128 byte(s)','epilog'):log.debug(label)
            return GOOD
        def close(self):pass
    sys.modules['pyftdi.i2c']=SimpleNamespace(I2cController=Controller)
    trace.base._worker(connection,runtime_status=True,trace_timing=True)

def test_trace_worker(tmp_path,monkeypatch):
    import asyncio
    transport=trace.base.DiagnosticTransport(runtime_status=True)
    transport.evidence_kind='SIMULATED';transport._worker_target=mock_trace_worker
    result=asyncio.run(trace.base.diagnose(transport,runtime_status=True))
    assert result['outcome']=='PASS' and result['origin']=='SIMULATED'
    assert result['response_hex']==GOOD.hex(' ')
    assert len(result['host_stage_events'])==5
    assert transport._process is None
    async def fake():return result
    monkeypatch.setattr(trace,'experiment',fake)
    path=tmp_path/'result.json'
    assert trace.main(['--execute','--output',str(path)])==0
    assert json.loads(path.read_text())==result
