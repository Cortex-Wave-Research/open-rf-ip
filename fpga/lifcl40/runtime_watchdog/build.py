"""Offline isolated diagnostic build. No programming tools are invoked."""
import sys,json,hashlib,subprocess
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from fpga.lifcl40.runtime_config.capture_sources import SOURCES as ORIGINAL
from fpga.lifcl40.runtime_config.build_capture import SETTINGS
from fpga.lifcl40.runtime_watchdog.generate import generate
from scripts.build_runtime_capture_firmware import build
D=ROOT/'build/lifcl40/runtime_watchdog'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(name,args):
 print(name,flush=True)
 (D/f'{name}-command.json').write_text(json.dumps(args,indent=2))
 with (D/f'{name}.log').open('w') as f:subprocess.run(args,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
def main():
 D.mkdir(parents=True,exist_ok=True)
 original={p:sha(p) for p in ORIGINAL+['rtl/nco/sine_lut_12b.svh','fpga/lifcl40/capture/capture.pdc','firmware/runtime_capture/control.c']}
 original['build/lifcl40/runtime_capture/runtime.bit']=sha('build/lifcl40/runtime_capture/runtime.bit')
 original['build/lifcl40/runtime_diagnostic/diagnostic.bit']=sha('build/lifcl40/runtime_diagnostic/diagnostic.bit')
 generate();build(D/'firmware-build')
 assert (D/'firmware-build/firmware.hex').read_bytes()==Path('build/lifcl40/runtime_capture/firmware-build/firmware.hex').read_bytes()
 replacements={'capture_command_i2c':'watchdog_command_i2c','runtime_capture_core':'watchdog_core','runtime_capture_top':'watchdog_top'}
 sources=[f'fpga/lifcl40/runtime_watchdog/{replacements[Path(p).stem]}.sv' if Path(p).stem in replacements else p for p in ORIGINAL]+['fpga/lifcl40/runtime_watchdog/watchdog_diagnostic_bank.sv']
 (D/'sources.json').write_text(json.dumps(sources,indent=2))
 (D/'source_hashes.json').write_text(json.dumps({p:sha(p) for p in sources},indent=2))
 run('lint',['verilator','--lint-only','--Wall','--timescale','1ns/1ps','--top-module','watchdog_top','-Irtl/nco','verification/cpu/vexriscv_waivers.vlt',*sources])
 script='read_verilog -sv -Irtl/nco '+' '.join(sources)+'\nhierarchy -check -top watchdog_top\nsynth_nexus -family lifcl -top watchdog_top -json '+str(D/'synth.json')+'\ncheck -assert\nstat\n'
 (D/'synth.ys').write_text(script);run('synth',['yosys','-Q','-T','-s',str(D/'synth.ys')])
 run('route',['nextpnr-nexus','--device','LIFCL-40-9BG400C','--json',str(D/'synth.json'),'--pdc','fpga/lifcl40/capture/capture.pdc','--freq','12','--seed','1','--threads','1','--write',str(D/'routed.json'),'--fasm',str(D/'routed.fasm'),'--report',str(D/'timing.json')])
 (D/'packed.fasm').write_text((D/'routed.fasm').read_text()+'\n'+SETTINGS)
 run('pack',['prjoxide','pack',str(D/'packed.fasm'),str(D/'watchdog.bit')])
 run('unpack',['prjoxide','unpack',str(D/'watchdog.bit'),str(D/'unpacked.fasm')])
 run('repack',['prjoxide','pack',str(D/'unpacked.fasm'),str(D/'repacked.bit')])
 assert sha(D/'watchdog.bit')==sha(D/'repacked.bit')
 assert original=={p:sha(p) for p in original}
 timing=json.loads((D/'timing.json').read_text())
 assert len(timing['fmax'])==1
 fmax=next(iter(timing['fmax'].values()))
 assert fmax['constraint']==12 and fmax['achieved']>=12
 routed=json.loads((D/'routed.json').read_text())['modules']['top']['cells']
 pins={n:c['attributes']['LOC'] for n,c in routed.items() if c['type']=='SEIO33_CORE'}
 assert set(pins.values())=={'L13','F20','E20','E17','F13'} and len(pins)==5
 assert pins['sda_BB_B']=='E20' and pins['led0_OB_O']=='E17' and pins['led1_OB_O']=='F13'
 assert next(p for n,p in pins.items() if 'scl' in n)=='F20'
 assert all(routed[n]['attributes']['IO_TYPE']=='LVCMOS33' for n in pins)
 pad=routed['sda_BB_B'];assert pad['connections']['O'] and pad['connections']['T']
 assert any(c['type']=='OXIDE_COMB' and c['connections'].get('F')==pad['connections']['I'] and int(c['parameters']['INIT'],2)==0 for c in routed.values())
 unpacked=(D/'unpacked.fasm').read_text()
 assert 'CIB_R0C77__EFB_1_OSC.CONFIG_IP_CORE.MCPERSISTUI2C.DIS' in unpacked
 for forbidden in ('PERSISTI2C.EN','PERSISTI3C.EN','PERSISTSQUAD.EN','SLAVE_I2C_PORT.ENABLE','SLAVE_I3C_PORT.ENABLE','SLAVE_SPI_PORT.QUAD'):assert forbidden not in unpacked
 assert json.loads((D/'source_hashes.json').read_text())=={p:sha(p) for p in sources}
 (D/'audit.json').write_text(json.dumps(dict(label='EXPERIMENTAL WATCHDOG BUILD — NOT PRODUCTION VERIFIED',timeout_cycles=1200000,timeout_width=21,diagnostic_version=2,bitstream_sha256=sha(D/'watchdog.bit'),baseline_preserved=True,firmware_equal=True,pack_roundtrip=True,pins=pins,fmax_mhz=fmax['achieved'],setup_margin_ns=1000/12-1000/fmax['achieved'],utilization=timing['utilization'],mapped_types=dict(Counter(c['type'] for c in json.loads((D/'synth.json').read_text())['modules']['watchdog_top']['cells'].values()))),indent=2))
if __name__=='__main__':main()
