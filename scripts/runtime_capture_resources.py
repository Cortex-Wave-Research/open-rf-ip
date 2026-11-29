"""Mapped-name attribution, not isolated marginal hardware cost."""
from collections import Counter,defaultdict
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('synthesis',type=Path);p.add_argument('--top',default='runtime_capture_top');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
cells=json.loads(a.synthesis.read_text())['modules'][a.top]['cells'];groups=defaultdict(Counter)
for name,c in cells.items():
    group='other'
    for prefix,label in [('core.system.memory_bus.','cpu_memory'),('core.system.cpu.','cpu'),('core.system.controlled.','waveform_control'),('core.commands.','command_i2c'),('core.mailbox_regs.','mailbox'),('core.capture.store.','capture_samples'),('core.capture.metadata','capture_metadata'),('core.capture.','capture_control'),('core.store.','capture_samples'),('core.legacy.','capture_i2c')]:
        if name.startswith(prefix):group=label;break
    groups[group][c['type']]+=1
r=dict(caveat='Attribution by retained synthesis cell names. Optimization can move or merge logic; these are not isolated marginal costs.',total=dict(Counter(c['type'] for c in cells.values())),groups={k:dict(v) for k,v in groups.items()})
a.output.write_text(json.dumps(r,indent=2)+'\n')
