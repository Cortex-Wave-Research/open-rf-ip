"""Experimental C9 ID27 v1/v2 bank reader. No hardware access on import or without --execute."""
import argparse
import asyncio
import json
from pathlib import Path
import struct
import sys
import time
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from host.ft2232h_transport import Ft2232hTransport,URL,FREQUENCY
NAMES=('address_accept','pointer_complete','owned_start','read_accept','status_snapshot',
       'byte_start','byte_complete','watchdog','owned_stop','sampled_reset')


def decode(raw):
    if len(raw)!=64 or raw[:4]!=b'ID27' or raw[4:6] not in (b'\x01\x00',b'\x02\x00') or raw[6:8]!=b'\x40\x00':raise ValueError('ID27 framing/version/length')
    flags=int.from_bytes(raw[8:12],'little')
    if flags>>10 or raw[38]>15 or raw[39]>15 or (raw[4]==1 and int.from_bytes(raw[40:44],'little')>>17) or any(raw[44:]):
        raise ValueError('ID27 reserved fields')
    counts=struct.unpack_from('<10H',raw,16)
    if flags!=sum(1<<n for n,c in enumerate(counts) if c):raise ValueError('ID27 counters/sticky inconsistent')
    return dict(diagnostic_version=int.from_bytes(raw[4:6],'little'),counters=dict(zip(NAMES,counts)),sticky=flags,event_cycles=int.from_bytes(raw[12:16],'little'),
                last_pointer=int.from_bytes(raw[36:38],'little'),last_event_state=raw[38],
                last_fault_state=raw[39],last_fault_idle_cycles=int.from_bytes(raw[40:44],'little'),
                reset_state_sentinel=15,counter_saturation=65535)


def attempt(port):
    """Two explicit consistency reads, never an automatic retry or a 0x2B access."""
    result=dict(outcome='IO_ERROR',reads=[])
    try:
        for _ in range(2):
            begin=time.monotonic_ns()
            raw=bytes(port.exchange(b'\x13\x00',64,start=True,relax=True))
            item=dict(response_hex=raw.hex(' '),received_length=len(raw),duration_ns=time.monotonic_ns()-begin)
            result['reads'].append(item)
            if len(raw)!=64:
                result['outcome']='SHORT_READ';return result
            try:item['decoded']=decode(raw)
            except ValueError:
                result['outcome']='MALFORMED_RESPONSE';return result
        result['outcome']='PASS' if result['reads'][0]['response_hex']==result['reads'][1]['response_hex'] else 'INCONSISTENT'
    except Exception as exc:
        name=type(exc).__name__
        result.update(outcome='NACK' if name=='I2cNackError' else 'TIMEOUT' if isinstance(exc,TimeoutError) or name in ('USBTimeoutError','I2cTimeoutError') else 'IO_ERROR',error_type=name)
    return result


def worker(connection):
    controller=None
    try:
        from importlib.metadata import version
        if version('pyftdi')!='0.57.2':raise RuntimeError('requires inspected PyFtdi 0.57.2')
        from pyftdi.i2c import I2cController
        controller=I2cController();controller.set_retry_count(1)
        controller.configure(URL,frequency=FREQUENCY,clockstretching=False)
        port=controller.get_port(0x2a)
        connection.send(('ok',None));used=False
        while True:
            op,args=connection.recv()
            if op=='close':
                controller.close();controller=None;connection.send(('ok',None));return
            if op!='read' or args!=(0x2a,0x1300,64) or used:raise RuntimeError('only one diagnostic read pair permitted')
            used=True;connection.send(('ok',attempt(port)))
    except (EOFError,BrokenPipeError):pass
    except Exception as exc:
        try:connection.send(('error',type(exc).__name__))
        except (BrokenPipeError,OSError):pass
    finally:
        try:
            if controller is not None:controller.close()
        finally:connection.close()


class Transport(Ft2232hTransport):
    _worker_target=staticmethod(worker)
    async def read(self,address,pointer,count):
        if (address,pointer,count)!=(0x2a,0x1300,64):raise ValueError('ID27 bank only')
        return await self._transaction('read',address,pointer,count)
    async def write(self,*args):raise ValueError('read-only diagnostic')


async def acquire(transport=None):
    t=transport if transport is not None else Transport()
    result=dict(schema='OPENRF-INTERNAL-I2C-DIAGNOSTIC-1',origin=t.evidence_kind,
                started_utc=datetime.now(timezone.utc).isoformat(),address='0x2A',pointer='0x1300',
                count=64,consistency_reads=2,automatic_retries=0,url=URL,frequency_hz=FREQUENCY,
                qualification='EXPERIMENTAL WATCHDOG BUILD — NOT PRODUCTION VERIFIED')
    try:
        await t.open();result.update(await t.read(0x2a,0x1300,64))
    except Exception as exc:
        result.update(outcome='TIMEOUT' if isinstance(exc,TimeoutError) else 'IO_ERROR',error_type=type(exc).__name__)
    finally:
        try:await t.close();result['cleanup']='closed; electrical bus idle not verified'
        except Exception as exc:
            result['cleanup']=type(exc).__name__
            if result.get('outcome')=='PASS':result['outcome']='CLEANUP_ERROR'
    return result


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--execute',action='store_true');p.add_argument('--output',type=Path)
    args=p.parse_args(argv)
    if not args.execute:p.print_help();return 0
    if args.output is None:p.error('--output required')
    with args.output.open('x') as f:
        json.dump({'outcome':'IN_PROGRESS'},f);f.flush()
        result=asyncio.run(acquire());f.seek(0);json.dump(result,f,indent=2);f.write('\n');f.truncate()
    print(json.dumps(result,indent=2));return 0 if result['outcome']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
