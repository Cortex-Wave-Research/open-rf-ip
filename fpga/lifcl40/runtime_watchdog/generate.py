"""Isolated C9 watchdog variant, derived without modifying C7 or B2 sources."""
from pathlib import Path
import difflib
BASE=Path('fpga/lifcl40/runtime_diagnostic')
OUT=Path('fpga/lifcl40/runtime_watchdog')
def generate():
    OUT.mkdir(parents=True,exist_ok=True)
    s=(BASE/'diagnostic_command_i2c.sv').read_text()
    s=s.replace('module diagnostic_command_i2c','module watchdog_command_i2c')
    s=s.replace('parameter integer TIMEOUT_CYCLES=120000','parameter integer TIMEOUT_CYCLES=1200000')
    s=s.replace('output wire [16:0] dbg_idle','output wire [31:0] dbg_idle')
    s=s.replace('    logic [16:0] idle_count;', '''    // Supported 1..12000000 clocks (up to 1 nominal second at 12 MHz).
    // No unsigned conversion may turn negative/zero into a huge timeout.
    localparam integer TIMEOUT_WIDTH=TIMEOUT_CYCLES>1 ? $clog2(TIMEOUT_CYCLES) : 1;
    localparam logic [TIMEOUT_WIDTH-1:0] TIMEOUT_LIMIT=TIMEOUT_WIDTH'(TIMEOUT_CYCLES-1);
    if(TIMEOUT_CYCLES<1 || TIMEOUT_CYCLES>12000000)begin : invalid_timeout
        initial $fatal(1,"TIMEOUT_CYCLES must be in 1..12000000");
    end
    logic [TIMEOUT_WIDTH-1:0] idle_count;''')
    assert s.count("idle_count==17'(TIMEOUT_CYCLES-1)")==2
    s=s.replace("idle_count==17'(TIMEOUT_CYCLES-1)",'idle_count==TIMEOUT_LIMIT')
    s=s.replace('assign dbg_idle=idle_count;',"assign dbg_idle=32'(idle_count);")
    (OUT/'watchdog_command_i2c.sv').write_text(s)
    s=(BASE/'i2c_diagnostic_bank.sv').read_text().replace('module i2c_diagnostic_bank','module watchdog_diagnostic_bank')
    s=s.replace('[16:0] dbg_idle','[31:0] dbg_idle').replace('[16:0] fault_idle','[31:0] fault_idle')
    s=s.replace("live[32+:16]=16'd1;","live[32+:16]=16'd2;")
    s=s.replace('live[320+:17]','live[320+:32]')
    (OUT/'watchdog_diagnostic_bank.sv').write_text(s)
    for old,new in [('diagnostic_core','watchdog_core'),('diagnostic_top','watchdog_top')]:
        s=(BASE/(old+'.sv')).read_text().replace('diagnostic_core','watchdog_core').replace('diagnostic_top','watchdog_top').replace('diagnostic_command_i2c','watchdog_command_i2c').replace('i2c_diagnostic_bank','watchdog_diagnostic_bank').replace('[16:0] dbg_idle','[31:0] dbg_idle').replace('build/lifcl40/runtime_diagnostic/','build/lifcl40/runtime_watchdog/')
        (OUT/(new+'.sv')).write_text(s)
    d=Path('reports/milestone6_4c9');d.mkdir(parents=True,exist_ok=True)
    patch=''
    for old,new in [('diagnostic_command_i2c','watchdog_command_i2c'),('i2c_diagnostic_bank','watchdog_diagnostic_bank'),('diagnostic_core','watchdog_core'),('diagnostic_top','watchdog_top')]:
        a=BASE/(old+'.sv');b=OUT/(new+'.sv')
        patch+=''.join(difflib.unified_diff(a.read_text().splitlines(True),b.read_text().splitlines(True),fromfile=str(a),tofile=str(b)))
    (d/'experimental-rtl.diff').write_text(patch)
if __name__=='__main__':generate()
