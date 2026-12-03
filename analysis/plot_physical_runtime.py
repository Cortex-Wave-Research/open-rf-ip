"""M6.4C.13: saved physical evidence only; pure offline validation and plotting."""
import argparse,hashlib,json,os,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'build/matplotlib-physical-runtime'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
from PIL import Image
from analysis.verify_runtime_capture import verify
from scripts.run_physical_runtime import validated_previous,IMAGE_SHA
from host.runtime_capture_protocol import decode_metadata,decode_request,decode_result,decode_status,decode_feature
from models.python.chirp import ChirpModel,ChirpConfig,word_frequency
FS=12000000
FREQUENCIES=(500,1000,2000)
WORDS=(178956971,357913941,715827883)
LABELS=('500 kHz','1 MHz','2 MHz')
COLORS=('#00899b','#4865ce','#cf6b18')
BRIGHT=('#3dd9e8','#93aaff','#ffb46b')
INK='#152a42';MUTED='#52677c';NAVY='#0c192b';WHITE='#edf4ff'
OUT=ROOT/'reports/milestone6_4c13/visualizations'
NAMES=['fig01_physical_runtime_frequencies.png','fig02_hardware_vs_python.png',
       'fig03_iq_constellations.png','fig04_numerical_error.png',
       'fig05_runtime_configuration_timeline.png','fig06_engineering_summary.png',
       'fig07_linkedin_fpga_runtime.png']
QUAL='Digital FPGA I/Q capture • Nominal 12 MHz sample clock • No analog RF measurement'

def check(ok,message):
    if not ok:raise ValueError(message)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def load():
    captures=[];hashes={};previous_ack=None;session=None
    # Published independent model/decoder source identities, not mutable model assumptions.
    inv=json.loads((ROOT/'reports/milestone6_4b2/publication/inventory.json').read_text())
    inventory={**inv['baseline'],**inv['checkpoint']}
    for name in ('models/python/chirp.py','models/python/nco.py','models/python/nco_lut.py',
                 'analysis/verify_runtime_capture.py','host/runtime_capture_protocol.py','host/runtime_protocol.py'):
        check(sha(ROOT/name)==inventory[name],f'Published source changed: {name}')
        hashes[name]=sha(ROOT/name)
    for n,(f,word) in enumerate(zip(FREQUENCIES,WORDS),1):
        root=ROOT/f'reports/milestone6_4c11/owner-run-0{n}'
        check(root.is_dir(),f'Missing run: {root}')
        for p in root.rglob('*'):
            if p.is_file():hashes[str(p.relative_to(ROOT))]=sha(p)
        state=json.loads((root/'state.json').read_text())
        if session is None:session=state['session']
        validated_previous(root,session,'HARDWARE_READBACK')
        # Discover the acquisition from its manifest; directory names do not establish identity.
        manifests=list(root.glob('*/capture/manifest.json'))
        check(len(manifests)==1,'Expected one saved acquisition per run')
        d=manifests[0].parent;attempt=d.parent
        report,rows=verify(d)
        check(report==json.loads((attempt/'comparison.json').read_text()) and report['result']=='PASS','Comparison no longer PASS')
        m=decode_metadata((d/'metadata.bin').read_bytes());c=m['config']
        check((m['generation'],m['config_id'],m['epoch'],c.start,c.step,c.length,c.repeat,c.enable)==(n,3*n-2,n,word,0,10000,True,True),'Applied configuration mismatch')
        # Independent unpack of every RFC1 integer field, cross-checked against established parser.
        raw=(d/'capture.bin').read_bytes()
        check(raw[:16]==b'RFC1'+bytes([1,1,0,4,4,14])+bytes(6) and len(raw)==4112,'RFC1 header/size')
        w=np.frombuffer(raw, dtype='<u4',offset=16).astype(np.int64)
        check(np.all(w>>31==0),'Reserved record bit')
        iv=w&16383;qv=(w>>14)&16383
        data=np.column_stack((np.where(iv>=8192,iv-16384,iv),np.where(qv>=8192,qv-16384,qv),
                              (w>>28)&1,(w>>29)&1,(w>>30)&1))
        check(np.array_equal(np.column_stack((np.arange(1024),data)),np.asarray(rows)),'Independent raw unpack disagrees')
        model=ChirpModel();model.tick(ChirpConfig(c.start,c.step,c.length,bool(c.repeat)),start=True)
        refs=[]
        for _ in range(1024):
            v=model.tick();refs.append([v['i'],v['q'],int(v['valid']),int(v['chirp_start']),int(v['chirp_end'])])
        ref=np.asarray(refs,dtype=np.int64);error=data-ref
        check(np.array_equal(data,ref),'Independent reference mismatch')
        check(data[:,2].sum()==1024 and data[:,3].sum()==1 and data[0,3]==1 and data[:,4].sum()==0,'Flags')
        # Read all journal event metadata and every raw response; reconcile with canonical evidence.
        frames=[];returned=[];statuses=[];acks=[];rawreads=[];metas=[];event_numbers=[]
        for p in sorted((attempt/'events').glob('*.json')):
            e=json.loads(p.read_text());num=p.name.split('-')[0];event_numbers.append(int(num))
            if p.name.endswith('-profile.json'):
                check(e==dict(pyftdi='0.57.2',read_optimization=False,frequency_hz=25000,image_sha256=IMAGE_SHA,origin='HARDWARE_READBACK'),'Acquisition profile')
            elif p.name.endswith('-write-intent.json'):
                check((e['address'],e['pointer'])==(43,0x1280),'Command transport')
                frame=bytes.fromhex(e['frame_hex']);r=decode_request(frame);frames.append(r)
                if r['opcode'] in (8,9,10):check(frame==(d/{8:'request.bin',9:'lock_request.bin',10:'release_request.bin'}[r['opcode']]).read_bytes(),'Recorded request disagreement')
            elif p.name.endswith('-read-intent.json'):
                b=(p.parent/f'{num}-response.bin').read_bytes();check(len(b)==e['count'],'Incomplete event response')
                if e['address']==43 and e['pointer'] in (0x1200,0x1280):statuses.append(decode_status(b))
                elif e['address']==43 and e['pointer']==0x1300:decode_result(b);acks.append(b)
                elif e['address']==42 and e['pointer']==0x1180:decode_feature(b)
                elif e['address']==42 and e['pointer']==0:rawreads.append(b)
                elif e['address']==42 and e['pointer']==0x1200:decode_metadata(b);metas.append(b)
                else:raise ValueError('Unexpected event read')
            elif p.name.endswith('-write-returned.json'):returned.append(e['sequence'])
            else:raise ValueError('Unexpected event/error')
        check(event_numbers==list(range(len(event_numbers))),'Event sequence gap')
        check(returned==[r['sequence'] for r in frames],'Write completion journal mismatch')
        expected=[(1,0),(8,1),(9,2),(10,3)] if n==1 else [(8,3*n-2),(9,3*n-1),(10,3*n)]
        check([(r['opcode'],r['sequence']) for r in frames]==expected and all(r['session']==session for r in frames),'Command/session sequence')
        check(all(not s['fault'] and not s['transport_error'] and s['ready']==1 for s in statuses),'Runtime event error')
        check(statuses[0]['epoch']==n-1 and statuses[0]['state']==(0 if n==1 else 4) and statuses[0]['pending']==0,'Preflight epoch/state')
        check(all(s['epoch'] in (n-1,n) for s in statuses) and statuses[-1]['epoch']==n,'Unexpected reset epoch')
        if previous_ack is not None:check(acks[0]==previous_ack,'Cross-run live last-result discontinuity')
        check(acks[-3:]==[(d/name).read_bytes() for name in ('applied.bin','lock.bin','release.bin')],'Event acknowledgement disagreement')
        check(rawreads==[raw,raw] and len(metas)==3 and all(b==(d/'metadata.bin').read_bytes() for b in metas),'Event download inconsistency')
        previous_ack=acks[-1]
        frequency=word_frequency(c.start,FS)
        record=dict(run=str(root.relative_to(ROOT)),capture=str(d.relative_to(ROOT)),session=session,
                    generation=n,config_id=m['config_id'],epoch=n,tuning_word=c.start,step=0,length=c.length,
                    repeat=True,enabled=True,phase=0,sample_clock_hz_nominal=FS,
                    frequency_hz_calculated=float(frequency),frequency_hz_exact=str(frequency),
                    comparison=report,flag_counts=dict(valid=1024,chirp_start=1,chirp_end=0),
                    acquisition_timestamp=None,journal_file_mtime_utc=datetime.fromtimestamp((root/'state.json').stat().st_mtime,timezone.utc).isoformat(),
                    timestamp_qualification='Filesystem modification time only; not acquisition timing',
                    commands=[dict(opcode=r['opcode'],sequence=r['sequence']) for r in frames])
        data.setflags(write=False);ref.setflags(write=False)
        captures.append(dict(data=data,ref=ref,error=error,record=record,label=LABELS[n-1],color=COLORS[n-1]))
    return captures,hashes

def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.titlesize':13,'axes.labelsize':11,
      'text.color':INK,'axes.labelcolor':INK,'xtick.color':MUTED,'ytick.color':MUTED,
      'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#b8c5d3',
      'figure.facecolor':'#f5f8fc','axes.facecolor':'white','savefig.facecolor':'auto'})

def canvas(title,subtitle):
    fig=plt.figure(figsize=(16,9));fig.text(.055,.95,title,size=24,weight='bold')
    fig.text(.055,.907,subtitle,size=11,color=MUTED)
    fig.text(.055,.032,QUAL,size=10,color=MUTED)
    return fig

def axis(ax):
    ax.grid(alpha=.22);ax.set_ylim(-9500,9500);ax.set_yticks([-8191,0,8191]);ax.set_ylabel('Signed I/Q code')

def save(fig,out,name):
    fig.savefig(out/name,dpi=150);plt.close(fig)

def waves(caps,out):
    fig=canvas('Three physical runtime frequency configurations','Saved FPGA samples 0–95 • 1,024 samples verified per configuration • common time scale')
    axes=fig.subplots(3,1,sharex=True);fig.subplots_adjust(left=.10,right=.95,top=.81,bottom=.13,hspace=.48)
    for ax,c in zip(axes,caps):
        t=np.arange(96)/12
        ax.plot(t,c['data'][:96,0],'-o',color=c['color'],ms=3,lw=.8,label='FPGA I')
        ax.plot(t,c['data'][:96,1],'--s',color=c['color'],ms=3,mfc='white',lw=.8,label='FPGA Q')
        axis(ax);r=c['record'];ax.set_title(f"{c['label']}  |  FTW {r['tuning_word']}  |  generation {r['generation']} / config {r['config_id']}",loc='left')
        ax.legend(loc='lower right',bbox_to_anchor=(1,1.015),ncols=2,fontsize=9);ax.set_xlim(0,95/12)
    axes[-1].set_xlabel('Time from first captured sample (µs), nominal 12 MHz')
    save(fig,out,NAMES[0])

def overlays(caps,out):
    fig=canvas('Physical FPGA versus independent Python','Open circles: captured samples • dashed line: Python reference • zero I/Q or flag mismatches across all 3,072 samples')
    axes=fig.subplots(3,2,sharex=True);fig.subplots_adjust(left=.085,right=.96,top=.81,bottom=.13,hspace=.52,wspace=.22)
    for row,c in enumerate(caps):
        for ch in range(2):
            ax=axes[row,ch];t=np.arange(48)/12
            ax.plot(t,c['ref'][:48,ch],'--',color=INK,lw=.9,label='Python')
            ax.plot(t,c['data'][:48,ch],'o',mfc='none',mec=c['color'],mew=1,ms=4,label='FPGA')
            axis(ax);ax.set_title(f"{c['label']} · {'IQ'[ch]} channel · samples 0–47",loc='left')
            ax.set_xlim(0,47/12);ax.legend(loc='lower right',bbox_to_anchor=(1,1.015),fontsize=8,ncols=2)
    for ax in axes[-1]:ax.set_xlabel('Nominal sample time (µs)')
    save(fig,out,NAMES[1])

def constellations(caps,out):
    fig=canvas('Digital I/Q sample constellations','All 1,024 captured samples per tone • equal axis scaling • signed 14-bit integer codes • star: sample 0')
    for i,c in enumerate(caps):
        ax=fig.add_axes([.075+i*.315,.43,.24,.39]);d=c['data']
        ax.scatter(d[:,0],d[:,1],s=22,facecolors='none',edgecolors=c['color'],linewidths=.8)
        ax.scatter(d[0,0],d[0,1],marker='*',s=110,color=INK,label='Sample 0')
        ax.set_aspect('equal');ax.set_xlim(-9500,9500);ax.set_ylim(-9500,9500)
        ax.set_xticks([-8191,0,8191]);ax.set_yticks([-8191,0,8191]);ax.grid(alpha=.22)
        ax.set_xlabel('I code');ax.set_ylabel('Q code');ax.set_title(c['label'],color=c['color'],weight='bold')
    ax=fig.add_axes([.09,.14,.84,.19])
    for c in caps:
        d=c['data'][:48];phase=np.unwrap(np.arctan2(d[:,1],d[:,0]))/(2*np.pi)
        ax.plot(np.arange(48)/12,phase,'.-',ms=3,lw=.8,color=c['color'],label=c['label'])
    ax.set_ylabel('Unwrapped angle\n(turns)');ax.set_xlabel('Nominal sample time (µs)');ax.grid(alpha=.2);ax.legend(ncols=3,loc='upper left',fontsize=9)
    fig.text(.09,.365,'Lower panel: angle derived from captured I/Q, samples 0–47. Repeated constellation locations overlap; no EVM or analog quality claim.',size=10,color=MUTED)
    save(fig,out,NAMES[2])

def errors(caps,out):
    fig=canvas('Exact numerical verification','Signed integer subtraction: FPGA − Python • every I/Q record and control flag checked • no alignment adjustment')
    for i,c in enumerate(caps):
        ax=fig.add_axes([.09,.65-i*.23,.49,.15]);e=c['error']
        ax.plot(np.arange(1024),e[:,0],color=c['color'],lw=1,label='I error')
        ax.plot(np.arange(1024),e[:,1],'--',color=INK,lw=.8,label='Q error')
        ax.set_ylim(-1,1);ax.set_yticks([-1,0,1]);ax.set_xlim(0,1023);ax.grid(alpha=.2)
        ax.set_title(c['label'],loc='left');ax.set_ylabel('Error (codes)')
        ax.text(.98,.73,'I = Q = 0 for all 1,024 samples',ha='right',transform=ax.transAxes,size=10)
        if i==0:ax.legend(ncols=2,fontsize=9,loc='lower right')
        if i==2:ax.set_xlabel('Sample index')
    ax=fig.add_axes([.64,.35,.32,.44]);ax.axis('off')
    rows=[[c['label'],f"{np.count_nonzero(c['error'][:,0])} / {np.count_nonzero(c['error'][:,1])}",str(np.max(np.abs(c['error'][:,:2]))),f"{np.sqrt(np.mean(c['error'][:,:2]**2)):g}",str(c['record']['comparison']['alignment_offset'])] for c in caps]
    table=ax.table(cellText=rows,colLabels=['Capture','I/Q\nmismatches','Max |e|\ncodes','RMS\ncodes','Offset\nsamples'],loc='center',cellLoc='center',colWidths=[.25,.25,.18,.16,.16])
    table.auto_set_font_size(False);table.set_fontsize(9);table.scale(1,2.4)
    for (r,col),cell in table.get_celld().items():cell.set_edgecolor('#d4dfeb');cell.set_facecolor('#e7eff8' if r==0 else 'white')
    fig.text(.65,.29,'3,072 complex samples',size=23,weight='bold')
    fig.text(.65,.235,'0 mismatched records\n0 valid / start / end flag mismatches',size=13,linespacing=1.6)
    fig.text(.09,.08,'Error axes deliberately span ±1 code. Flat zero traces are exact results, not rounded values or hidden chart scaling.',size=10,color=MUTED)
    save(fig,out,NAMES[3])

def box(fig,x,y,w,h,face,edge):
    fig.patches.append(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.009',transform=fig.transFigure,facecolor=face,edgecolor=edge,zorder=-1))

def timeline(caps,out):
    fig=canvas('Runtime reconfiguration: recorded acquisition order','Sequence diagram only • horizontal spacing does not represent elapsed time')
    for i,c in enumerate(caps):
        x=.07+i*.315;r=c['record'];box(fig,x,.35,.275,.45,'white',c['color'])
        fig.text(x+.015,.735,c['label'],size=25,weight='bold',color=c['color'])
        fig.text(x+.015,.66,f"Config ID {r['config_id']}  •  Generation {r['generation']}",size=13)
        fig.text(x+.015,.60,f"Waveform reset epoch {r['epoch']}\n1,024 samples · PASS",size=13,linespacing=1.8)
        seq=' → '.join(str(v['sequence']) for v in r['commands'] if v['opcode']!=1)
        fig.text(x+.015,.485,'CAPTURE → LOCK → RELEASE',size=11)
        fig.text(x+.015,.44,'Sequences '+seq,size=12)
        fig.text(x+.015,.382,'Journal mtime UTC (not capture time)\n'+r['journal_file_mtime_utc'][:19].replace('T',' '),size=9,linespacing=1.5)
        if i<2:fig.text(x+.286,.59,'→',size=25,color=MUTED)
    fig.text(.075,.27,f"One recorded session: {caps[0]['record']['session']}  •  OPEN once  •  continuous command sequences 0–9",size=16,weight='bold')
    fig.text(.075,.20,'No reflash: owner-reported; linked journals and live acknowledgements support session continuity.\nEpochs 1 → 2 → 3 are deliberate local waveform resets, not evidence of FPGA-wide resets.',size=12,linespacing=1.8)
    fig.text(.075,.105,'No acquisition wall-clock timestamps or programming audit log were saved. File mtimes are not transaction or FPGA timing measurements.',size=10,color=MUTED)
    save(fig,out,NAMES[4])

def architecture(fig,y):
    names=['Ubuntu\nHost','FT2232H\nI²C','VexRiscv\ncontrol','Programmable\nNCO','FPGA I/Q\ncapture','Python\nverification']
    for i,label in enumerate(names):
        x=.055+i*.151
        box(fig,x,y,.13,.075,'#182e49','#3c5673')
        fig.text(x+.065,y+.0375,label,ha='center',va='center',size=11,color=WHITE)
        if i<5:fig.text(x+.138,y+.026,'→',color=BRIGHT[0],size=19)

def dark_axes(fig,rect,c,stop=48,both=True):
    ax=fig.add_axes(rect,facecolor=NAVY);t=np.arange(stop)/12
    for ch in range(2 if both else 1):
        color=BRIGHT[COLORS.index(c['color'])] if ch==0 else '#cad5e6'
        ax.plot(t,c['ref'][:stop,ch],'--',lw=.8,color=color)
        ax.plot(t,c['data'][:stop,ch],'o' if ch==0 else 's',mfc='none',ms=3,mew=.8,color=color)
    ax.set_ylim(-9500,9500);ax.set_yticks([-8191,0,8191]);ax.tick_params(colors='#afc2d9',labelsize=9)
    ax.grid(alpha=.15);ax.set_xlim(0,(stop-1)/12)
    ax.set_title(c['label'],loc='left',color=BRIGHT[COLORS.index(c['color'])],weight='bold',size=13)
    return ax

def dashboard(caps,out):
    fig=plt.figure(figsize=(16,9),facecolor=NAVY)
    fig.text(.055,.935,'Open RF IP — Physical runtime verification',color=WHITE,size=29,weight='bold')
    fig.text(.055,.885,'Lattice CrossLink-NX FPGA  /  VexRiscv runtime control  /  FT2232H I²C',color='#b8cce3',size=15)
    for i,c in enumerate(caps):
        ax=dark_axes(fig,[.08,.64-i*.18,.55,.12],c)
        if i==2:ax.set_xlabel('Nominal sample time (µs)',color='#afc2d9')
    for y,big,small in [( .73,'3,072','complex physical samples'),(.58,'0','I/Q + control-flag mismatches'),(.43,'3','runtime waveform configurations')]:
        fig.text(.71,y,big,color=BRIGHT[0],size=34,weight='bold');fig.text(.71,y-.038,small,color='#b8cce3',size=12)
    fig.text(.71,.31,'100 ms experimental watchdog\n14-bit signed I/Q · 32-bit phase\nExact alignment · zero max / RMS error',color='#b8cce3',size=11,linespacing=1.8)
    fig.text(.08,.215,'I/Q codes: circles = FPGA I  •  squares = FPGA Q  •  dashed = Python  •  samples 0–47',color='#b8cce3',size=10)
    architecture(fig,.10)
    fig.text(.055,.052,'Single image / no reflash: owner-reported, supported by session and acknowledgement continuity.',color='#b8cce3',size=11)
    fig.text(.055,.02,'Digital FPGA path only • 1,024-sample prefixes • No analog RF measurement',color=WHITE,size=11)
    save(fig,out,NAMES[5])

def linkedin(caps,out):
    fig=plt.figure(figsize=(16,9),facecolor=NAVY)
    fig.text(.06,.92,'OPEN RF IP',color=BRIGHT[0],size=30,weight='bold')
    fig.text(.06,.865,'Runtime FPGA Waveform Reconfiguration',color=WHITE,size=23)
    fig.text(.06,.76,'Three Frequencies.\nOne FPGA Bitstream.\nZero I/Q Mismatches.',color=WHITE,size=33,weight='bold',linespacing=1.45,va='top')
    for x,label,color in zip((.06,.24,.40),LABELS,BRIGHT):fig.text(x,.38,label,color=color,size=22,weight='bold')
    for x in (.215,.375):fig.text(x,.38,'|',color='#b8cce3',size=22)
    fig.text(.06,.31,'3,072 physical complex samples\nExact independent Python agreement',color='#b8cce3',size=16,linespacing=1.7)
    for i,c in enumerate(caps):
        ax=dark_axes(fig,[.65,.66-i*.16,.30,.105],c,both=False)
        if i==2:ax.set_xlabel('Nominal sample time (µs)',color='#afc2d9')
    fig.text(.65,.245,'I codes: open circles = FPGA  •  dashed = Python\nSamples 0–47 shown; all 1,024 I/Q pairs verified per tone',color='#b8cce3',size=9,linespacing=1.6)
    architecture(fig,.115)
    fig.text(.06,.065,'Single bitstream / no reflash: owner-reported; saved session and acknowledgements are consistent.',color='#b8cce3',size=10)
    fig.text(.06,.028,'Digital FPGA capture only  •  Nominal 12 MHz  •  Experimental 100 ms watchdog  •  No analog RF measurement',color=WHITE,size=10)
    save(fig,out,NAMES[6])

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,default=OUT);a=p.parse_args()
    caps,hashes=load()  # All evidence gates before creating any plots.
    out=a.output_dir.resolve()
    for protected in [ROOT/'reports/milestone6_3b/visualizations',ROOT/'reports/milestone6_4b2/visualizations',*[ROOT/c['record']['run'] for c in caps]]:
        check(not out.is_relative_to(protected),'Output would overwrite protected evidence/graphics')
    out.mkdir(parents=True,exist_ok=True);style()
    for fn in (waves,overlays,constellations,errors,timeline,dashboard,linkedin):fn(caps,out)
    images={}
    for name in NAMES:
        with Image.open(out/name) as im:check(im.format=='PNG' and im.size==(2400,1350),'PNG format/dimensions');im.verify()
        images[name]=dict(width=2400,height=1350,sha256=sha(out/name))
    for name,h in hashes.items():check(sha(ROOT/name)==h,f'Input changed during plotting: {name}')
    all_error=np.concatenate([c['error'] for c in caps])
    iq_error=all_error[:,:2]
    summary=dict(result='PASS',origin='HARDWARE_READBACK',total_complex_samples=3072,total_scalar_iq_values=6144,
      aggregate=dict(mismatches={k:sum(c['record']['comparison']['mismatches'][k] for c in caps) for k in ('I','Q','valid','chirp_start','chirp_end')},
                     mismatched_records=int(np.count_nonzero(np.any(all_error!=0,axis=1))),
                     max_absolute_error=np.max(np.abs(iq_error),axis=0).tolist(),
                     rms_error=np.sqrt(np.mean(iq_error**2,axis=0)).tolist(),alignment_offset=0),
      captures=[c['record'] for c in caps],input_sha256=hashes,plot_script_sha256=sha(Path(__file__)),images=images,
      provenance='Owner-reported hardware acquisition and no reprogramming; journals/ACKs support continuity but do not authenticate device identity or loaded bitstream.',
      timing='12 MHz nominal configured clock; no clock calibration or acquisition timestamps. File mtimes are not acquisition times.',
      coverage='First 1024 phase-zero samples of each 10000-sample zero-step repeating chirp; digital path only.')
    (out/'verification_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('PASS: 3 hardware captures, 3072 exact complex samples, 7 valid 2400x1350 PNGs')
if __name__=='__main__':main()
