"""One owner-selected runtime tone per invocation. Import/help never open hardware."""
import argparse,asyncio,fcntl,hashlib,json,os,sys
from importlib.metadata import version
from contextlib import ExitStack
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from host.ft2232h_transport import Ft2232hTransport
from host.runtime_capture_client import Client
from host.runtime_capture_protocol import Config,Op,decode_request,decode_result,decode_status,decode_metadata
from analysis.verify_runtime_capture import verify
IMAGE='build/lifcl40/runtime_watchdog/watchdog.bit'
IMAGE_SHA='21ce404b8ce75096c0c52afe2aab4396a2250641d1de2795e06c6cf86cbc933e'
WORDS={500:178956971,1000:357913941,2000:715827883}
ORDER=list(WORDS)

def durable(path,data):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())

def save_state(root,state):
    p=root/'state.tmp'
    durable(p,(json.dumps(state,indent=2)+'\n').encode())
    os.replace(p,root/'state.json')
    fd=os.open(root,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)

class Journal:
    def __init__(self,t,root,state,attempt,cfg):
        self.t=t;self.root=root;self.s=state;self.out=attempt;self.cfg=cfg
        self.evidence_kind=t.evidence_kind;self.number=0;self.capture_seq=None
    def now(self):return self.t.now()
    async def sleep(self,s):await self.t.sleep(s)
    def event(self,kind,**data):
        n=self.number;self.number+=1
        durable(self.out/f'{n:04d}-{kind}.json',(json.dumps(data,indent=2)+'\n').encode());return n
    async def write(self,address,pointer,data):
        r=decode_request(data)
        if r['session']!=self.s['session']:raise ValueError('session mismatch before write')
        if r['opcode'] not in (Op.OPEN,Op.CAPTURE,Op.LOCK,Op.RELEASE):raise ValueError('workflow opcode')
        if r['sequence']!=(0 if r['opcode']==Op.OPEN else self.s['next_sequence']):raise ValueError('sequence mismatch before write')
        self.s.update(phase='IN_FLIGHT',pending_hex=data.hex(),next_sequence=r['sequence']+1 if r['sequence'] else self.s['next_sequence'])
        save_state(self.root,self.s)  # durable identity/bytes BEFORE submission
        self.event('write-intent',address=address,pointer=pointer,frame_hex=data.hex())
        if r['opcode']==Op.CAPTURE:self.capture_seq=r['sequence']
        await self.t.write(address,pointer,data)
        self.event('write-returned',sequence=r['sequence'],note='not execution acknowledgement')
    async def read(self,address,pointer,count):
        n=self.event('read-intent',address=address,pointer=pointer,count=count)
        raw=await self.t.read(address,pointer,count)
        durable(self.out/f'{n:04d}-response.bin',raw)
        if len(raw)!=count:raise ValueError('short read')
        if address==0x2b and pointer in (0x1200,0x1280):
            s=decode_status(raw)
            if s['transport_error'] or s['fault'] or not s['ready']:raise ValueError('runtime status error/not ready')
        if address==0x2a and pointer==0x1200:
            m=decode_metadata(raw)
            if (m['session'],m['generation'],m['config_id'],m['epoch'],m['config'].words())!=(self.s['session'],self.s['last_generation']+1,self.capture_seq,self.s['epoch']+1,self.cfg.words()):raise ValueError('stale/reset/inconsistent capture metadata')
        return raw

def validated_previous(root,session,origin,depth=0):
    """Read-only validation of legacy journals and linked, single-run journals."""
    root=Path(root).resolve()
    if depth>2:raise ValueError('previous-run chain too long or cyclic')
    if (root/'state.tmp').exists():raise RuntimeError('interrupted previous journal')
    raw=(root/'state.json').read_bytes();s=json.loads(raw)
    if s['phase']!='READY' or s['pending_hex'] is not None:raise RuntimeError('previous outcome uncertain or not READY')
    if s['schema']!='OPENRF-OWNER-RUNTIME-1' or s['image_sha256']!=IMAGE_SHA:raise ValueError('previous schema/image mismatch')
    if s['session']!=session or s['origin']!=origin:raise ValueError('previous session/origin mismatch')
    completed=s['completed'];n=len(completed)
    if not 1<=n<=3 or completed!=ORDER[:n]:raise ValueError('previous stage order')
    if (s['next_sequence'],s['last_generation'],s['epoch'])!=(3*n+1,n,n):raise ValueError('previous sequence/generation/epoch mismatch')
    frequencies=completed
    if 'previous_run' in s:
        parent,parent_hash=validated_previous(s['previous_run'],session,origin,depth+1)
        if parent_hash!=s['previous_state_sha256'] or parent['completed']!=completed[:-1]:raise ValueError('previous chain changed')
        frequencies=completed[-1:]
    for f in frequencies:
        attempt=root/f'{f}khz';capture=attempt/'capture'
        report,_=verify(capture)
        if report['result']!='PASS' or report['origin']!=origin or report!=json.loads((attempt/'comparison.json').read_text()):raise ValueError('previous evidence not PASS or comparison changed')
        m=decode_metadata((capture/'metadata.bin').read_bytes());i=ORDER.index(f)+1
        if (m['session'],m['generation'],m['config_id'],m['epoch'],m['config'].words())!=(session,i,3*i-2,i,Config(WORDS[f],0).words()):raise ValueError('previous capture identity/configuration mismatch')
        for name,sequence in (('applied.bin',3*i-2),('lock.bin',3*i-1),('release.bin',3*i)):
            ack=decode_result((capture/name).read_bytes())
            if (ack['sequence'],ack['epoch'],ack['csr_errors'],ack['config_sequence'],ack['config'])!=(sequence,i,0,1,m['config'].words()):raise ValueError('previous acknowledgement sequence/configuration mismatch')
    if s['last_ack_hex']!=(root/f'{completed[-1]}khz/capture/release.bin').read_bytes().hex():raise ValueError('previous acknowledgement mismatch')
    return s,hashlib.sha256(raw).hexdigest()

async def run(root,session,frequency,transport=None,previous_run=None):
    """Fresh output only. Previous runs are read and locked, never modified."""
    if not 0<session<2**64 or frequency not in WORDS:raise ValueError('session/frequency')
    root=Path(root)
    if root.exists():raise FileExistsError('output exists; preserve journal, no automatic recovery or replay')
    if previous_run is None:
        if frequency!=500:raise ValueError('first capture must be 500 kHz; continuation requires --previous-run')
        return await _run(root,session,frequency,transport)
    previous=Path(previous_run).resolve()
    if root.resolve().is_relative_to(previous):raise ValueError('output must be outside previous evidence directory')
    # Existing read-only lock file: no modification of previous physical evidence.
    with ExitStack() as locks:
        # Serialize descendants as well as siblings of the same session chain.
        ancestor=previous;seen=set()
        while True:
            if ancestor in seen or len(seen)>=3:raise ValueError('previous-run chain too long or cyclic')
            seen.add(ancestor)
            guard=locks.enter_context((ancestor/'owner.lock').open('rb'))
            fcntl.flock(guard,fcntl.LOCK_EX|fcntl.LOCK_NB)
            parent=json.loads((ancestor/'state.json').read_text()).get('previous_run')
            if parent is None:break
            ancestor=Path(parent).resolve()
        origin=transport.evidence_kind if transport is not None else 'HARDWARE_READBACK'
        state,digest=validated_previous(previous,session,origin)
        n=len(state['completed'])
        if n>=3 or frequency!=ORDER[n]:raise ValueError('continuation must be next frequency')
        state.update(previous_run=str(previous),previous_state_sha256=digest)
        return await _run(root,session,frequency,transport,state)

async def _run(root,session,frequency,transport=None,initial_state=None):
    """transport injection is for offline mocks; no automatic reconnect or replay."""
    if not 0<session<2**64 or frequency not in WORDS:raise ValueError('session/frequency')
    root=Path(root)
    t=transport if transport is not None else Ft2232hTransport(read_optimization=False)
    root.mkdir(parents=True,mode=0o700)
    save_state(root,initial_state if initial_state is not None else dict(schema='OPENRF-OWNER-RUNTIME-1',session=session,next_sequence=1,phase='READY',pending_hex=None,completed=[],last_generation=0,epoch=0,origin=t.evidence_kind,image_sha256=IMAGE_SHA))
    # One process can own this journal. A different journal is not permission
    # to operate a second client on the same board/session.
    lock=(root/'owner.lock').open('a')
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (root/'state.tmp').exists():raise RuntimeError('interrupted journal update; owner review required')
        state=json.loads((root/'state.json').read_text())
        if state['phase']!='READY' or state['pending_hex'] is not None:raise RuntimeError('blocked or unresolved journal; no automatic recovery')
        if state['session']!=session or state['origin']!=t.evidence_kind:raise ValueError('session/origin mismatch')
        if state['completed']!=ORDER[:len(state['completed'])] or len(state['completed'])>=3 or frequency!=ORDER[len(state['completed'])]:raise ValueError('one configuration at a time in verified order')
        attempt=root/f'{frequency}khz';attempt.mkdir(mode=0o700)
        events=attempt/'events';events.mkdir(mode=0o700)
        state['phase']='IN_PROGRESS';save_state(root,state)
        cfg=Config(WORDS[frequency],0,10000,True,True)
        j=Journal(t,root,state,events,cfg);c=Client(j,session,state['next_sequence'],timeout=10)
        try:
            if hashlib.sha256((ROOT/IMAGE).read_bytes()).hexdigest()!=IMAGE_SHA:raise ValueError('candidate image hash')
            if version('pyftdi')!='0.57.2':raise ValueError('workflow requires reviewed PyFtdi 0.57.2')
            j.event('profile',pyftdi='0.57.2',read_optimization=False,frequency_hz=25000,
                    image_sha256=IMAGE_SHA,origin=t.evidence_kind)
            await t.open()
            identity=await c.identify();s=identity['status']
            if s['pending'] or s['epoch']!=state['epoch'] or s['state']!=(4 if state['completed'] else 0):raise ValueError('unexpected/reset/busy preflight state')
            if state['completed']:
                last=await j.read(0x2b,0x1300,128)
                if last.hex()!=state['last_ack_hex']:raise ValueError('session/reset/last-result mismatch')
            else:
                await c.command(Op.OPEN)
                opened=decode_result(c.last_ack)
                if opened['epoch']!=0 or opened['csr_errors'] or any(opened['config']):raise ValueError('unexpected OPEN result')
            out=await c.acquire(cfg,attempt/'capture')
            comparison,_=verify(out)
            durable(attempt/'comparison.json',(json.dumps(comparison,indent=2)+'\n').encode())
            if comparison['result']!='PASS':raise ValueError('numerical comparison FAIL')
            meta=decode_metadata((out/'metadata.bin').read_bytes())
            if comparison['origin']!=t.evidence_kind:raise ValueError('evidence origin mismatch')
            await t.close()  # do not mark READY if resource release fails
            state.update(phase='READY',pending_hex=None,next_sequence=c.next_sequence,
                         last_generation=meta['generation'],epoch=meta['epoch'],last_ack_hex=c.last_ack.hex(),
                         completed=state['completed']+[frequency])
            save_state(root,state)
            return comparison
        except BaseException as exc:
            state.update(phase='BLOCKED',pending_hex=c.pending.hex() if c.pending else None,
                         next_sequence=c.next_sequence,error_type=type(exc).__name__,error=str(exc),
                         last_ack_hex=c.last_ack.hex() if c.last_ack else state.get('last_ack_hex'))
            try:save_state(root,state)
            finally:
                # Even a full disk or failed journal fsync must release USB.
                try:await t.close()
                except Exception as cleanup:j.event('cleanup-error',error_type=type(cleanup).__name__)
            raise
    finally:lock.close()

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--execute',action='store_true');p.add_argument('--run-dir',type=Path)
    p.add_argument('--previous-run',type=Path,help='Previous successful journal; required for 1 MHz/2 MHz, with a fresh --run-dir')
    p.add_argument('--session',type=lambda x:int(x,0));p.add_argument('--frequency-khz',type=int,choices=ORDER)
    a=p.parse_args(argv)
    if not a.execute:p.print_help();return 0
    if a.run_dir is None or a.session is None or a.frequency_khz is None:p.error('--run-dir, --session and --frequency-khz required')
    print(json.dumps(asyncio.run(run(a.run_dir,a.session,a.frequency_khz,previous_run=a.previous_run)),indent=2));return 0
if __name__=='__main__':raise SystemExit(main())
