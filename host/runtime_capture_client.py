"""Serialized asynchronous RCAP client. Transport injection only; never opens USB.

Transport supplies async write(address,pointer,data), read(address,pointer,count),
sleep(seconds), now() and evidence_kind. A transport must bound its own I/O waits.
Persist session and next_sequence between reconnects. Do not share a session among
independent clients. A timed-out command is retried with identical bytes via retry().
"""
import csv
import io
import hashlib
import json
from pathlib import Path
from host.runtime_capture_protocol import Op,State,Error,encode,decode_result,decode_status,decode_metadata,decode_feature

from host.identification_diagnostics import decode_identification

class CommandRejected(RuntimeError):
    def __init__(self,result):self.result=result;super().__init__(f'command {result["sequence"]}: {result["error"].name}')

class Client:
    def __init__(self,transport,session,next_sequence=1,timeout=10.0):
        if not 0<session<2**64 or not 0<next_sequence<2**32:raise ValueError('identity range')
        if not 0<timeout<30:raise ValueError('deadline must be below lock lease')
        if transport.evidence_kind not in ('SIMULATED','HARDWARE_READBACK'):raise ValueError('explicit acquisition kind required')
        self.t=transport;self.session=session;self.next_sequence=next_sequence;self.timeout=timeout
        self.busy=False;self.pending=None;self.last_ack=None
    async def identify(self):
        if self.busy:raise RuntimeError('client already executing')
        self.busy=True
        try:
            feature=decode_identification(await self.t.read(0x2a,0x1180,16),0x2a,0x1180,decode_feature)
            status=decode_identification(await self.t.read(0x2b,0x1200,128),0x2b,0x1200,decode_status)
            if not status['ready'] or status['fault']:raise RuntimeError('firmware not ready')
            return dict(feature=feature,status=status)
        finally:self.busy=False
    async def _execute(self,frame):
        seq=int.from_bytes(frame[16:20],'little');op=int.from_bytes(frame[20:22],'little')
        deadline=self.t.now()+self.timeout
        # Keep pending on all transport failures. Caller may retry identical bytes.
        self.pending=frame
        await self.t.write(0x2b,0x1280,frame)
        while self.t.now()<deadline:
            status=decode_status(await self.t.read(0x2b,0x1280,128))
            if status['fault']:raise RuntimeError('firmware bus fault')
            if not status['pending']:
                raw=await self.t.read(0x2b,0x1300,128)
                try:r=decode_result(raw)
                except ValueError:raise
                if (r['session'],r['sequence'],r['opcode'])==(self.session,seq,op):
                    if r['state'] in (State.APPLIED,State.REJECTED,State.ERROR):
                        self.pending=None;self.last_ack=raw
                        if r['state']!=State.APPLIED or r['error']!=Error.OK:raise CommandRejected(r)
                        return r
            await self.t.sleep(0.0001)
        raise TimeoutError('command acknowledgement deadline; retry identical pending frame')
    async def command(self,op,**kwargs):
        if self.busy or self.pending is not None:raise RuntimeError('busy or unresolved command; retry first')
        self.busy=True
        try:
            seq=0 if op==Op.OPEN else self.next_sequence
            frame=encode(op,seq,self.session,**kwargs)
            if seq:self.next_sequence+=1
            return await self._execute(frame)
        finally:self.busy=False
    async def retry(self):
        if self.busy or self.pending is None:raise RuntimeError('no retry available')
        self.busy=True
        try:
            # The mailbox NACKs writes while executing. Wait through the read-only
            # status alias before replaying the identical request (cached if done).
            deadline=self.t.now()+self.timeout
            while decode_status(await self.t.read(0x2b,0x1280,128))['pending']:
                if self.t.now()>=deadline:raise TimeoutError('pending command still executing')
                await self.t.sleep(0.0001)
            return await self._execute(self.pending)
        finally:self.busy=False
    async def acquire(self,config,output):
        if self.busy or self.pending is not None:raise RuntimeError('busy or unresolved command')
        if Path(output).exists():raise FileExistsError('preserving existing evidence directory')
        self.busy=True
        async def cmd(op,**kw):
            seq=self.next_sequence;frame=encode(op,seq,self.session,**kw);self.next_sequence+=1
            return await self._execute(frame)
        try:
            request=encode(Op.CAPTURE,self.next_sequence,self.session,config=config)
            applied=await cmd(Op.CAPTURE,config=config);ack=self.last_ack
            if applied['config']!=config.words():raise ValueError('requested/applied configuration mismatch')
            meta=await self.t.read(0x2a,0x1200,128);m=decode_metadata(meta)
            if (m['session'],m['config_id'],m['epoch'],m['config'].words())!=(self.session,applied['sequence'],applied['epoch'],applied['config']):raise ValueError('applied configuration identity mismatch')
            ids=dict(generation=m['generation'],config_id=m['config_id'])
            lock_request=encode(Op.LOCK,self.next_sequence,self.session,**ids)
            lock=await cmd(Op.LOCK,**ids);lock_ack=self.last_ack
            deadline=self.t.now()+self.timeout
            before=await self.t.read(0x2a,0x1200,128)
            raw=await self.t.read(0x2a,0,4112)
            again=await self.t.read(0x2a,0,4112)
            after=await self.t.read(0x2a,0x1200,128)
            if self.t.now()>=deadline:raise TimeoutError('download deadline; provisional data discarded')
            if before!=meta or after!=meta or raw!=again:raise ValueError('inconsistent capture download')
            release_request=encode(Op.RELEASE,self.next_sequence,self.session,**ids,ticket=lock['sequence'])
            await cmd(Op.RELEASE,**ids,ticket=lock['sequence']);release=self.last_ack
            # No evidence exists until lock finalization succeeds. Existing runs never overwritten.
            out=Path(output);out.mkdir(parents=True,exist_ok=False)
            files={'request.bin':request,'applied.bin':ack,'lock.bin':lock_ack,'release.bin':release,
                   'lock_request.bin':lock_request,'release_request.bin':release_request,
                   'metadata.bin':meta,'metadata_after.bin':after,'capture.bin':raw,'capture_second.bin':again}
            for name,data in files.items():(out/name).write_bytes(data)
            from fpga.lifcl40.capture.capture_format import decode
            rows=decode(raw);stream=io.StringIO(newline='');writer=csv.writer(stream)
            writer.writerow(('index','I','Q','valid','chirp_start','chirp_end'));writer.writerows(rows)
            (out/'capture.csv').write_text(stream.getvalue(),newline='')
            manifest=dict(schema='RCAP-EVIDENCE-1',origin=self.t.evidence_kind,session=self.session,
                          generation=m['generation'],config_id=m['config_id'],
                          sha256={name:hashlib.sha256(data).hexdigest() for name,data in files.items()})
            (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
            return out
        finally:
            # An interrupted download deliberately leaves a lease, never blindly releases
            # an uncertain ticket. Explicit RELEASE or expiry followed by LOCK recovers.
            self.busy=False
