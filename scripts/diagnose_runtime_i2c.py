"""One explicit owner-operated RCAP or RT64 read. Import and --help never access USB."""
import argparse
import asyncio
from datetime import datetime, timezone
from functools import partial
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from host.ft2232h_transport import Ft2232hTransport, URL, FREQUENCY
from host.runtime_capture_protocol import decode_feature
from host.runtime_protocol import decode_status


def _target(runtime_status):
    return (0x2b, 0x1200, 128, "RT64") if runtime_status else (0x2a, 0x1180, 16, "RCAP")


def _attempt(port, runtime_status=False):
    """One public exchange, including its STOP epilogue; never retry."""
    _, pointer, count, signature = _target(runtime_status)
    started = time.monotonic_ns()
    result = dict(outcome='IO_ERROR', received_length=None, response_hex=None,
                  failed_phase=None, error_type=None, transaction_duration_ns=None)
    try:
        raw = bytes(port.exchange(pointer.to_bytes(2, 'big'), count, start=True, relax=True))
        result['transaction_duration_ns'] = time.monotonic_ns() - started
        result.update(received_length=len(raw), response_hex=raw[:count].hex(' '))
        try:
            if runtime_status:
                decoded = decode_status(raw)
                result['decoded_status'] = {**decoded, 'state': int(decoded['state']),
                                            'state_name': decoded['state'].name}
                result['status_version'] = 1
            else:
                decode_feature(raw)
            result['outcome'] = 'PASS'
        except ValueError:
            outcome = 'MALFORMED_RESPONSE'
            if runtime_status:
                outcome = ('SHORT_READ' if len(raw) < count else
                           'FRAMING_ERROR' if len(raw) != count or raw[:4] != b'RT64'
                           else 'INVALID_STATUS')
            result.update(outcome=outcome, failed_phase='response_validation')
    except Exception as exc:
        name = type(exc).__name__
        outcome = ('NACK' if name == 'I2cNackError' else
                   'TIMEOUT' if isinstance(exc, TimeoutError) or name in ('USBTimeoutError', 'I2cTimeoutError')
                   else 'IO_ERROR')
        result.update(outcome=outcome, error_type=name,
                      failed_phase='exchange; exact wire phase unavailable')
    finally:
        if result['transaction_duration_ns'] is None:
            result['transaction_duration_ns'] = time.monotonic_ns() - started
    return result


def _worker(connection, runtime_status=False, trace_timing=False):
    """Only called by explicit opening; PyFtdi and USB live in this process."""
    controller = None
    address, pointer, count, _ = _target(runtime_status)
    try:
        from importlib.metadata import version
        if version('pyftdi') != '0.57.2':
            raise RuntimeError('diagnostic requires inspected PyFtdi 0.57.2')
        from pyftdi.i2c import I2cController
        controller = I2cController()
        controller.set_retry_count(1)  # one attempt, not one extra retry
        controller.configure(URL, frequency=FREQUENCY, clockstretching=False)
        port = controller.get_port(address)  # Only the selected target, never both.
        connection.send(('ok', None))
        attempted = False
        while True:
            operation, args = connection.recv()
            if operation == 'close':
                controller.close()
                controller = None
                connection.send(('ok', None))
                return
            if operation != 'read' or args != (address, pointer, count) or attempted:
                raise RuntimeError('only one selected identification read is permitted')
            attempted = True
            if trace_timing:
                from scripts.diagnose_runtime_trace import traced_attempt
                result = traced_attempt(port, runtime_status)
            else:
                result = _attempt(port, runtime_status)
            connection.send(('ok', result))
    except (EOFError, BrokenPipeError):
        pass
    except Exception as exc:
        try:
            # Exception type only: no arbitrary USB/host metadata disclosure.
            connection.send(('error', type(exc).__name__))
        except (BrokenPipeError, OSError):
            pass
    finally:
        try:
            if controller is not None:
                controller.close()
        finally:
            connection.close()


class DiagnosticTransport(Ft2232hTransport):
    """Reuse bounded process ownership, not the general two-target worker."""
    def __init__(self, *, runtime_status=False, **kwargs):
        super().__init__(**kwargs)
        self._worker_target = partial(_worker, runtime_status=runtime_status)


async def diagnose(transport=None, *, runtime_status=False):
    """Return a bounded result for exactly one read; transport injection is offline."""
    transport = transport if transport is not None else DiagnosticTransport(runtime_status=runtime_status)
    address, pointer, count, signature = _target(runtime_status)
    result = dict(schema='OPENRF-I2C-DIAGNOSTIC-1',
                  origin=transport.evidence_kind,
                  started_utc=datetime.now(timezone.utc).isoformat(),
                  url=URL, frequency_hz=FREQUENCY, pyftdi_required_version='0.57.2',
                  address=f'0x{address:02X}', pointer=f'0x{pointer:04X}',
                  requested_length=count, expected_signature=signature, automatic_retries=0,
                  transaction_duration_ns=None, received_length=None, response_hex=None,
                  wire_phase_identification='not supported by public exchange API',
                  physical_root_cause='UNDETERMINED')
    stage='open'
    begin=time.monotonic_ns()
    try:
        await transport.open()
        stage='exchange'
        call_start=time.monotonic_ns()
        try:
            result.update(await transport.read(address, pointer, count))
        finally:
            result['host_read_call_duration_ns']=time.monotonic_ns()-call_start
    except Exception as exc:
        result.update(outcome='TIMEOUT' if isinstance(exc, TimeoutError) else 'IO_ERROR',
                      failed_phase=stage, error_type=type(exc).__name__)
    finally:
        try:
            await transport.close()
            result['cleanup']='closed (electrical STOP/idle not verified)'
        except Exception as exc:
            result['cleanup']='failed: '+type(exc).__name__
            if result.get('outcome')=='PASS':
                result['outcome']='CLEANUP_ERROR'
        result['total_duration_ns']=time.monotonic_ns()-begin
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true', help='explicitly open hardware for one selected identification read')
    parser.add_argument('--runtime-status', action='store_true', help='select only 0x2B:0x1200 RT64 (default: only 0x2A RCAP)')
    parser.add_argument('--output', type=Path, help='new JSON result path; existing paths are rejected before USB access')
    args=parser.parse_args(argv)
    if not args.execute:
        parser.print_help()
        return 0
    if args.output is None:
        parser.error('--execute requires --output')
    # Reserve output before opening hardware; failed invocations cannot overwrite evidence.
    with args.output.open('x') as stream:
        json.dump({'outcome':'IN_PROGRESS', 'note':'No completed result; do not infer whether hardware was accessed.'},stream)
        stream.flush()
        result=asyncio.run(diagnose(runtime_status=True) if args.runtime_status else diagnose())
        stream.seek(0)
        json.dump(result,stream,indent=2)
        stream.write('\n')
        stream.truncate()
        print(json.dumps(result,indent=2))
    return 0 if result['outcome']=='PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
