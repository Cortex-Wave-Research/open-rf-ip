"""One read-only RT64 exchange with public PyFtdi stage logging; not a bus trace."""
import argparse
import asyncio
from functools import partial
import json
import logging
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from scripts import diagnose_runtime_i2c as base

class StageLog(logging.Handler):
    def __init__(self):
        super().__init__();self.started=time.monotonic_ns();self.events=[]
    def emit(self,record):
        text=record.getMessage().strip()
        # Bounded whitelist of stage labels, not arbitrary formatted payloads.
        stage=next((label for prefix,label in (
            ('prolog ', 'address_start'),('- write ', 'pointer_write_start'),
            ('- read ', 'read_progress'),('epilog', 'stop_epilogue_start'),
            ('NACK', 'nack_reported')) if text.startswith(prefix)),None)
        if stage and len(self.events)<64:
            self.events.append(dict(stage=stage,elapsed_ns=time.monotonic_ns()-self.started))

def traced_attempt(port,runtime_status=True):
    logger=logging.getLogger('pyftdi.i2c');handler=StageLog()
    old_level,old_propagate=logger.level,logger.propagate
    logger.addHandler(handler);logger.setLevel(logging.DEBUG);logger.propagate=False
    try:
        result=base._attempt(port,runtime_status)
        result.update(host_stage_events=handler.events,trace_kind='HOST_LOG_EVENTS_NOT_SCL_TIMING',
                      assumed_default_usb_latency_ms=16,
                      note='Logging can perturb scheduling; event timestamps are not electrical edges.')
        return result
    finally:
        logger.removeHandler(handler);logger.setLevel(old_level);logger.propagate=old_propagate

async def experiment():
    transport=base.DiagnosticTransport(runtime_status=True)
    transport._worker_target=partial(base._worker,runtime_status=True,trace_timing=True)
    return await base.diagnose(transport,runtime_status=True)

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true');parser.add_argument('--output',type=Path)
    args=parser.parse_args(argv)
    if not args.execute:parser.print_help();return 0
    if args.output is None:parser.error('--execute requires --output')
    with args.output.open('x') as out:
        json.dump({'outcome':'IN_PROGRESS','note':'Do not infer whether hardware was accessed.'},out);out.flush()
        result=asyncio.run(experiment())
        out.seek(0);json.dump(result,out,indent=2);out.write('\n');out.truncate()
        print(json.dumps(result,indent=2))
    return 0 if result['outcome']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
