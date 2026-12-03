"""Validate saved Icarus overread trace; no hardware access."""
import json,struct
from pathlib import Path
from host.runtime_protocol import decode_status
from scripts.read_watchdog_diagnostics import decode as decode_bank
p=Path('reports/milestone6_4c11/overread.log')
lines=p.read_text().splitlines()
raw=bytes.fromhex(next(x[7:] for x in lines if x.startswith('STATUS ')))
expected=struct.pack('<32I',int.from_bytes(b'RT64','little'),1,0,0,0,0,1,0,*([0]*24))
assert len(raw)==142 and raw[:128]==expected and raw[128:]==expected[:14]
decode_status(raw[:128])
banks=[decode_bank(bytes.fromhex(x[5:])) for x in lines if x.startswith('DIAG ')]
assert banks[-1]==banks[-2]
c=banks[-1]['counters']
assert c['byte_start']==c['byte_complete']==142 and c['watchdog']==0 and c['sampled_reset']==1
assert banks[-1]['last_pointer']==0x128d
Path('reports/milestone6_4c11/overread-result.json').write_text(json.dumps(dict(result='PASS',origin='SIMULATED',returned_bytes=142,first_128_exact=True,diagnostics=banks[-1]),indent=2)+'\n')
print('PASS: full RT64 frame, 142 TX events, pointer 0x128D, no watchdog/reset increment')
