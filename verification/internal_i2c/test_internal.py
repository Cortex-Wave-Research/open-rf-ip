import subprocess,struct
from pathlib import Path
import pytest
from host.runtime_protocol import decode_status
ROOT=Path(__file__).resolve().parents[2]
SOURCES=['verification/internal_i2c/internal_tb.sv','fpga/lifcl40/runtime_diagnostic/diagnostic_command_i2c.sv','fpga/lifcl40/runtime_diagnostic/i2c_diagnostic_bank.sv','fpga/lifcl40/runtime_config/capture_command_i2c.sv','fpga/lifcl40/runtime_config/capture_command_mailbox.sv','fpga/lifcl40/capture/capture_i2c.sv']
@pytest.fixture(scope='module')
def exe(tmp_path_factory):
 p=tmp_path_factory.mktemp('internal')/'sim'
 r=subprocess.run(['iverilog','-g2012','-s','internal_tb','-o',str(p),*SOURCES],cwd=ROOT,text=True,capture_output=True)
 (ROOT/'reports/milestone6_4c7/compile-icarus.log').write_text(r.stdout+r.stderr);assert r.returncode==0,r.stderr
 return p

def validate(text,case):
 ds=[bytes.fromhex(l[5:]) for l in text.splitlines() if l.startswith('DIAG ')]
 assert len(ds)==3 and ds[1]==ds[2]
 for d in ds:assert len(d)==64 and d[:8]==b'ID27\x01\x00\x40\x00'
 before=struct.unpack_from('<10H',ds[0],16);after=struct.unpack_from('<10H',ds[1],16)
 assert before==(0,)*9+(1,)
 counts=(4,2,2,2,2,256,256,0,2,1) if case==5 else (2,1,1,1,1,128,128,0,1,1)
 if case==1:counts=(2,1,1,1,1,1,0,1,0,1)
 if case==2:counts=(2,1,1,1,1,1,0,0,0,2)
 if case==4:counts=(2,1,1,1,1,2,1,1,0,1)
 assert after==counts,(case,after,counts)
 flags=int.from_bytes(ds[1][8:10],'little');assert flags==sum(1<<n for n,c in enumerate(after) if c)
 raws=[bytes.fromhex(l[7:]) for l in text.splitlines() if l.startswith('STATUS ')]
 if case in (1,2):assert raws[0]==bytes([255])*128
 elif case==3:assert raws[0]==bytes(128)
 elif case!=4:
  for raw in raws:
   assert decode_status(raw)['ready']==1
   assert raw==struct.pack('<32I',int.from_bytes(b'RT64','little'),1,0,0,0,0,1,0,*([0]*24))
 return dict(case=case,counters=after,flags=flags,fault_state=ds[1][39],fault_idle=int.from_bytes(ds[1][40:44],'little'))

@pytest.mark.parametrize('case',range(6))
def test_internal(exe,case):
 p=subprocess.run(['vvp',str(exe),f'+CASE={case}'],text=True,capture_output=True,timeout=60)
 (ROOT/f'reports/milestone6_4c7/icarus-{case}.log').write_text(p.stdout+p.stderr)
 assert p.returncode==0,p.stdout+p.stderr
 validate(p.stdout,case)
