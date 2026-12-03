"""Continuation tests use the real workflow/adapter with a substituted USB worker."""
import asyncio,hashlib,json
from pathlib import Path
import pytest
from scripts.run_physical_runtime import run,validated_previous
from verification.physical_runtime.test_workflow import adapter


def hashes(root):
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file()}

@pytest.fixture
def prior(tmp_path):
    root=tmp_path/'run'
    asyncio.run(run(root,123,500,adapter(tmp_path)))
    return root

@pytest.mark.parametrize('bad',['missing','not_pass','session','sequence','epoch','generation','uncertain','pending','temporary','ack','raw','image'])
def test_invalid_previous_never_opens(tmp_path,prior,bad):
    session=123;source=prior
    state=json.loads((prior/'state.json').read_text())
    if bad=='missing':source=tmp_path/'missing'
    elif bad=='session':session=124
    elif bad=='not_pass':
        p=prior/'500khz/comparison.json';r=json.loads(p.read_text());r['result']='FAIL';p.write_text(json.dumps(r))
    elif bad=='temporary':(prior/'state.tmp').write_text('interrupted')
    elif bad=='raw':
        p=prior/'500khz/capture/capture.bin';p.write_bytes(b'bad')
    else:
        changes={'sequence':('next_sequence',5),'epoch':('epoch',2),'generation':('last_generation',2),
                 'uncertain':('phase','BLOCKED'),'pending':('pending_hex','00'),'ack':('last_ack_hex','00'),
                 'image':('image_sha256','bad')}
        key,value=changes[bad];state[key]=value;(prior/'state.json').write_text(json.dumps(state))
    before=hashes(prior);device=(tmp_path/'device.json').read_bytes()
    target=tmp_path/'next';t=adapter(tmp_path,root=target)
    with pytest.raises((ValueError,RuntimeError,FileNotFoundError)):
        asyncio.run(run(target,session,1000,t,previous_run=source))
    assert t._process is None and not target.exists()
    assert hashes(prior)==before and (tmp_path/'device.json').read_bytes()==device

@pytest.mark.parametrize('bad',['reset','stale_epoch','sequence','session','config','disconnect','status_failure'])
def test_live_reconciliation_no_commands(tmp_path,prior,bad):
    p=tmp_path/'device.json';device=json.loads(p.read_text())
    mode='normal'
    if bad in ('reset','disconnect','status_failure'):mode=bad
    else:
        key={'stale_epoch':'epoch','sequence':'seq','session':'session','config':'config'}[bad]
        if key=='config':device[key][2]+=1
        else:device[key]+=1
        p.write_text(json.dumps(device))
    before=hashes(prior);frames=device['frames'][:];target=tmp_path/'next'
    t=adapter(tmp_path,mode,root=target)
    with pytest.raises(Exception):asyncio.run(run(target,123,1000,t,previous_run=prior))
    assert t._process is None
    assert json.loads(p.read_text())['frames']==frames
    assert json.loads((target/'state.json').read_text())['phase']=='BLOCKED'
    assert hashes(prior)==before


def test_fresh_output_and_parent_preserved(tmp_path,prior):
    before=hashes(prior);target=tmp_path/'next';target.mkdir();(target/'keep').write_text('owner data')
    t=adapter(tmp_path,root=target)
    with pytest.raises(FileExistsError):asyncio.run(run(target,123,1000,t,previous_run=prior))
    assert t._process is None and (target/'keep').read_text()=='owner data' and hashes(prior)==before


def test_uncertain_continuation_not_replayed(tmp_path,prior):
    before=hashes(prior);target=tmp_path/'next';t=adapter(tmp_path,'uncertain',root=target)
    with pytest.raises(Exception):asyncio.run(run(target,123,1000,t,previous_run=prior))
    state=json.loads((target/'state.json').read_text())
    assert state['phase']=='BLOCKED' and state['next_sequence']==5 and state['pending_hex']
    device=(tmp_path/'device.json').read_bytes();after=hashes(target)
    with pytest.raises(FileExistsError):asyncio.run(run(target,123,1000,adapter(tmp_path),previous_run=prior))
    with pytest.raises(RuntimeError):asyncio.run(run(tmp_path/'third',123,2000,adapter(tmp_path),previous_run=target))
    assert (tmp_path/'device.json').read_bytes()==device and hashes(target)==after and hashes(prior)==before


def test_three_fresh_runs_chain_and_exact_results(tmp_path):
    previous=None;snapshots={}
    for number,f in enumerate((500,1000,2000),1):
        root=tmp_path/f'run-{number}';t=adapter(tmp_path,root=root)
        result=asyncio.run(run(root,123,f,t,previous_run=previous))
        assert result['origin']=='SIMULATED' and result['samples']==1024 and result['result']=='PASS'
        assert result['generation']==number and result['config_id']==3*number-2
        assert result['alignment_offset']==0 and not any(result['mismatches'].values())
        state,digest=validated_previous(root,123,'SIMULATED')
        assert state['next_sequence']==3*number+1 and state['epoch']==number
        for path,snapshot in snapshots.items():assert hashes(path)==snapshot
        snapshots[root]=hashes(root);previous=root
    device=json.loads((tmp_path/'device.json').read_text())
    assert len(device['frames'])==10  # one OPEN, exactly three CAPTURE/LOCK/RELEASE


def test_legacy_guard_has_no_files_or_worker(tmp_path):
    target=tmp_path/'owner-run-02';t=adapter(tmp_path,root=target)
    with pytest.raises(ValueError,match='previous-run'):asyncio.run(run(target,123,1000,t))
    assert not target.exists() and t._process is None and not (tmp_path/'device.json').exists()


def test_ancestor_lock_prevents_competing_chain(tmp_path,prior):
    import fcntl
    second=tmp_path/'second'
    asyncio.run(run(second,123,1000,adapter(tmp_path,root=second),previous_run=prior))
    with (prior/'owner.lock').open('rb') as held:
        fcntl.flock(held,fcntl.LOCK_EX|fcntl.LOCK_NB)
        t=adapter(tmp_path,root=tmp_path/'third')
        with pytest.raises(BlockingIOError):asyncio.run(run(tmp_path/'third',123,2000,t,previous_run=second))
        assert t._process is None and not (tmp_path/'third').exists()


def test_changed_ancestor_rejected(tmp_path,prior):
    second=tmp_path/'second'
    asyncio.run(run(second,123,1000,adapter(tmp_path,root=second),previous_run=prior))
    p=prior/'state.json';state=json.loads(p.read_text());state['extra']='unexpected edit';p.write_text(json.dumps(state))
    with pytest.raises(ValueError,match='chain changed'):
        asyncio.run(run(tmp_path/'third',123,2000,adapter(tmp_path),previous_run=second))
    assert not (tmp_path/'third').exists()
