"""Offline physical CPU capture figures; fail closed before rendering any data."""
import argparse
import csv
import json
import os
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('MPLCONFIGDIR', '/tmp/openrf-mpl')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from analysis.verify_cpu_capture import compare, expected_rows, CONFIG
from fpga.lifcl40.cpu_capture.read_cpu_capture import digest

NAMES = ['fig01_fpga_vs_python_iq.png','fig02_fmcw_chirp.png',
         'fig03_numerical_error.png','fig04_linkedin_fpga_verification.png']
CYAN, ORANGE, BLUE = '#007f9e', '#cf6500', '#397bd1'

def require(ok, message):
    if not ok: raise ValueError(message)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture',type=Path,default=ROOT/'reports/hardware_capture/cpu_6_3b_run01.csv')
    p.add_argument('--comparison-dir',type=Path,default=ROOT/'reports/cpu_6_3b_run01_comparison')
    p.add_argument('--output-dir',type=Path,default=ROOT/'reports/milestone6_3b/visualizations')
    a=p.parse_args()
    inputs=[a.capture.with_suffix(s) for s in ('.csv','.bin','.status.bin','.acquisition.json')]
    inputs+=list(a.comparison_dir.glob('*'))
    before={str(f):digest(f.read_bytes()) for f in inputs if f.is_file()}
    result, table=compare(a.capture)
    saved=json.loads((a.comparison_dir/'comparison.json').read_text())
    require(result['evidence_kind']=='hardware_readback','Physical hardware acquisition is required')
    require(result['result']=='PASS' and result['sample_count']==1024 and result['alignment_offset']==0,'Physical comparison failed')
    for key in ('result','evidence_kind','sample_count','mismatch_counts','alignment_offset','config','acquisition','reference_hashes'):
        require(saved[key]==result[key],f'Saved comparison differs: {key}')
    provenance=result['acquisition']['provenance']
    require(provenance['double_read'] and provenance['url']=='ftdi://ftdi:2232h:FT9G6XG5/2','Unexpected acquisition provenance')
    build=provenance['build_audit']
    require(build['result']=='PASS_OFFLINE_BUILD','Build provenance did not pass')
    for name,h in build['source_hashes'].items():
        require(digest((ROOT/name).read_bytes())==h,f'Build source changed: {name}')
    with a.capture.open(newline='') as f:
        measured=np.array([list(map(int,r)) for r in list(csv.reader(f))[1:]],dtype=np.int64)
    reference=np.array(expected_rows(),dtype=np.int64)
    require(np.array_equal(measured,np.array(table,dtype=np.int64)[:,:6]),'Plot data differs from validated CSV')
    error=measured[:,1:3]-reference[:,1:3]
    require(not np.any(error),'Integer I/Q mismatch')
    with (a.comparison_dir/'comparison.csv').open(newline='') as f:
        old=list(csv.reader(f))
    require([list(map(int,r)) for r in old[1:]]==[list(r) for r in table],'Saved comparison CSV differs')
    out=a.output_dir.resolve()
    require(out not in (a.capture.parent.resolve(),a.comparison_dir.resolve()),'Use a separate derived-output directory')
    out.mkdir(parents=True,exist_ok=True)
    manifest=out/'visualization_audit.json'
    if manifest.exists():
        require(json.loads(manifest.read_text())['input_hashes']==before,'Input evidence changed since previous rendering')
    t=measured[:,0]/12.0
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.spines.top':False,
                        'axes.spines.right':False,'axes.titleweight':'bold','axes.grid':True,'grid.alpha':.2})
    plots=[]
    def wave(ax, indices, channels=(0,1), dark=False):
        for c in channels:
            color=('#42d8ee' if dark else CYAN) if c==0 else ('#ffad57' if dark else ORANGE)
            ix=np.asarray(indices)
            line,=ax.plot(t[ix],reference[ix,c+1],ls='--',lw=1.3,color=color,label=f'Python {"IQ"[c]} reference')
            pts,=ax.plot(t[ix],measured[ix,c+1],ls='none',marker='o' if c==0 else 's',ms=3.5,
                        mfc='none',mec=color,mew=.9,label=f'FPGA {"IQ"[c]} samples')
            require(np.array_equal(pts.get_ydata(),measured[ix,c+1]),'Rendered data changed')
            require(np.array_equal(line.get_ydata(),reference[ix,c+1]),'Rendered reference changed')
        ax.set(xlabel='Time (µs) · nominal 12 MHz',ylabel='Signed amplitude (codes)',ylim=(-9500,14000))
        ax.legend(ncol=2,fontsize=9,loc='upper right')
    def save(fig,n):
        fig.savefig(out/NAMES[n],dpi=200,facecolor=fig.get_facecolor())
        plt.close(fig)
        with Image.open(out/NAMES[n]) as im:
            im.verify()
        with Image.open(out/NAMES[n]) as im:
            require(im.size==(2400,1350),'Incorrect PNG dimensions')
        plots.append(dict(file=NAMES[n],pixels=[2400,1350],sha256=digest((out/NAMES[n]).read_bytes())))
    fig,axes=plt.subplots(2,2,figsize=(12,6.75))
    fig.subplots_adjust(left=.09,right=.98,top=.82,bottom=.10,hspace=.55,wspace=.28)
    fig.suptitle('FPGA vs Python — I/Q Waveform Comparison',fontsize=21,y=.97)
    fig.text(.5,.90,'1,024 physical samples  •  0 I/Q mismatches  •  exact alignment',ha='center',color=CYAN)
    for c in (0,1):
        wave(axes[c,0],range(1024),(c,));wave(axes[c,1],range(48),(c,))
        axes[c,0].set_title(f'{"IQ"[c]} channel · complete capture',fontsize=12)
        axes[c,1].set_title(f'{"IQ"[c]} channel · samples 0–47',fontsize=12)
    save(fig,0)
    fig=plt.figure(figsize=(12,6.75)); gs=fig.add_gridspec(2,2,left=.09,right=.98,top=.81,bottom=.13,hspace=.65,wspace=.3)
    fig.suptitle('FMCW Chirp — Captured Prefix and Programmed Sweep',fontsize=20,y=.97)
    fig.text(.5,.90,'Physical capture: samples 0–1,023 of 10,000  |  repetition configured',ha='center')
    ax=fig.add_subplot(gs[0,:]);wave(ax,range(1024));ax.set_title('Physical I/Q and independent Python overlay',fontsize=12)
    k=np.arange(CONFIG.length,dtype=np.int64);freq=(CONFIG.start_word+k*CONFIG.step)*12e6/(2**32)
    ax=fig.add_subplot(gs[1,0]);ax.plot(k/12,freq/1e6,color=BLUE,label='Programmed frequency (calculated)')
    ax.axvspan(0,t[-1],color=CYAN,alpha=.16,label='Physically captured prefix')
    ax.set(xlabel='Time (µs)',ylabel='Frequency (MHz)',title='Programmed sweep · not fully measured');ax.legend(fontsize=8)
    z=measured[:,1].astype(float)+1j*measured[:,2].astype(float)
    estimate=np.angle(z[1:]*np.conj(z[:-1]))*12e6/(2*np.pi)
    ax=fig.add_subplot(gs[1,1]);ax.plot(t[:-1],estimate/1e6,'.',ms=2.4,color=ORANGE,label='FPGA adjacent-phase estimate')
    ax.plot(t,freq[:1024]/1e6,color=BLUE,lw=1.5,label='Programmed tuning words')
    ax.set(xlabel='Interval start time (µs)',ylabel='Frequency (MHz)',title='Captured prefix · phase-derived estimate');ax.legend(fontsize=8)
    fig.text(.09,.025,'Phase-derived frequency includes LUT/amplitude quantization ripple; no analog RF or clock-frequency measurement.',fontsize=10)
    save(fig,1)
    fig,axes=plt.subplots(2,1,figsize=(12,6.75));fig.subplots_adjust(left=.09,right=.97,top=.77,bottom=.12,hspace=.38)
    fig.suptitle('FPGA vs Python — Exact Integer Error',fontsize=22,y=.97)
    fig.text(.5,.89,'1,024 samples  |  I and Q: max |error| = 0 codes  •  RMS = 0 codes  •  mismatches = 0',ha='center',fontsize=12)
    for c,ax in enumerate(axes):
        ax.plot(measured[:,0],error[:,c],'.',ms=2.5,color=(CYAN,ORANGE)[c])
        ax.set(ylim=(-1.1,1.1),yticks=[-1,0,1],xlabel='Sample index',ylabel=f'{"IQ"[c]} error (codes)')
        ax.text(.5,.77,'ZERO ERROR AT EVERY SAMPLE',ha='center',transform=ax.transAxes,color=(CYAN,ORANGE)[c],weight='bold')
    fig.text(.09,.025,'Error = FPGA − Python, computed with signed integers. Display range ±1.1 codes deliberately exposes the zero line.',fontsize=10)
    save(fig,2)
    with plt.rc_context({'text.color':'#eef4fb','axes.labelcolor':'#c9d5e5','xtick.color':'#c9d5e5','ytick.color':'#c9d5e5','axes.edgecolor':'#40536d','grid.color':'#71829c'}):
        fig=plt.figure(figsize=(12,6.75),facecolor='#0b1424')
        fig.text(.055,.94,'OPEN RF IP  /  ENGINEERING EVIDENCE',fontsize=12,color='#42d8ee',weight='bold')
        fig.text(.055,.875,'Physical FPGA Verification',fontsize=29,weight='bold')
        fig.text(.055,.823,'VexRiscv-Controlled FMCW Chirp Generator',fontsize=16,color='#b5c8e2')
        ax=fig.add_axes([.105,.36,.54,.36],facecolor='#111f34');wave(ax,range(96),dark=True)
        ax.set_title('Physical samples 0–95 · exact Python overlay',loc='left',fontsize=12,color='#eef4fb',pad=12)
        legend=ax.get_legend();legend.get_frame().set_facecolor('#111f34');legend.get_frame().set_edgecolor('#40536d')
        metrics=[('1,024','physical samples'),('0','I/Q mismatches'),('14-bit / 32-bit','signed I/Q / phase accumulator'),('12 MHz','nominal sample clock'),('Exact','sample alignment · no offset')]
        for j,(big,small) in enumerate(metrics):
            y=.72-j*.09
            fig.text(.72,y,big,fontsize=20 if j<2 else 17,color='#42d8ee' if j<2 else '#eef4fb',weight='bold')
            fig.text(.72,y-.032,small,fontsize=10,color='#b5c8e2')
        labels=['VexRiscv','Wishbone','Chirp NCO','Capture RAM','USB','Python']
        for j,label in enumerate(labels):
            x=.055+j*.153
            fig.text(x+.060,.19,label,ha='center',va='center',fontsize=11,bbox=dict(boxstyle='round,pad=.65',fc='#182b45',ec='#3b638a'))
            if j<5: fig.text(x+.137,.19,'→',ha='center',va='center',fontsize=20,color='#42d8ee')
        fig.text(.055,.105,'All 1,024 captured samples verified · waveform panel shows a contiguous detail view',fontsize=11,color='#b5c8e2')
        fig.text(.055,.05,'Digital FPGA capture • First 1,024 samples of a 10,000-sample chirp • No analog RF measurement',fontsize=10.5,color='#eef4fb')
        save(fig,3)
    require(before=={f:digest(Path(f).read_bytes()) for f in before},'Evidence changed during rendering')
    audit=dict(result='PASS',input_hashes=before,plots=plots,samples=1024,mismatch_counts=result['mismatch_counts'],
               max_abs_error=result['max_abs_error'],rms_error=result['rms_error'],alignment_offset=0,
               plotted_values_equal_csv=True,independent_reference=True,reference_hashes=result['reference_hashes'],
               frequency_method='angle(z[k+1]*conj(z[k]))*nominal_Fs/(2*pi), assigned to interval start; unsmoothed',
               provenance='hardware_readback manifest plus owner report; no hardware access in plotting')
    manifest.write_text(json.dumps(audit,indent=2)+'\n')
    print('PASS: 1024 physical samples, zero mismatches; four 2400x1350 PNGs; input hashes unchanged')

if __name__=='__main__':
    try: main()
    except (OSError,ValueError,KeyError) as error: raise SystemExit(f'Visualization refused: {error}')
