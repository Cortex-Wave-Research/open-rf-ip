"""Generate isolated observation-only copies; never edit baseline source."""
from pathlib import Path
BASE=Path('fpga/lifcl40/runtime_config');OUT=Path('fpga/lifcl40/runtime_diagnostic')
def generate():
 s=(BASE/'capture_command_i2c.sv').read_text().replace('module capture_command_i2c #(', 'module diagnostic_command_i2c #(')
 s=s.replace('output logic [1:0] diagnostic','output logic [8:0] dbg_events,\n    output wire [3:0] dbg_state,\n    output wire [15:0] dbg_pointer,\n    output wire [16:0] dbg_idle,\n    output logic [1:0] diagnostic')
 observer='''
    // Observation only: no assignments to original target registers.
    logic dbg_owned=0;
    wire dbg_timeout=idle_count==17'(TIMEOUT_CYCLES-1) && state!=IDLE;
    assign dbg_state=state;
    assign dbg_pointer=pointer;
    assign dbg_idle=idle_count;
    always_comb begin
        dbg_events=0;
        if(!rst)begin
            if(start_seen)dbg_events[2]=dbg_owned;
            else if(stop_seen)dbg_events[8]=dbg_owned;
            else if(dbg_timeout)dbg_events[7]=1;
            else begin
                dbg_events[0]=state==ADDRESS && rise && bit_count==0 &&
                    received[7:1]==7'h2b && (received[0] || ready);
                dbg_events[1]=state==LO && rise && bit_count==0;
                dbg_events[3]=dbg_events[0] && received[0];
                dbg_events[4]=dbg_events[3] && pointer[15:7]!=9'h026;
                dbg_events[5]=state==TX_PREP;
                dbg_events[6]=state==TX && fall && bit_count==0;
            end
        end
    end
    always_ff @(posedge clk)begin
        if(rst || stop_seen || dbg_events[7])dbg_owned<=0;
        else if(!start_seen && state==ADDRESS && rise && bit_count==0)
            dbg_owned<=dbg_events[0];
    end
'''
 s=s.replace('\nendmodule',observer+'\nendmodule');(OUT/'diagnostic_command_i2c.sv').write_text(s)
 s=(BASE/'runtime_capture_core.sv').read_text().replace('module runtime_capture_core','module diagnostic_core').replace('capture_command_i2c commands','diagnostic_command_i2c commands').replace('build/lifcl40/runtime_capture/firmware-build/firmware.hex','build/lifcl40/runtime_diagnostic/firmware-build/firmware.hex')
 s=s.replace('    logic [1:0] diagnostic;','''    logic [1:0] diagnostic;
    logic [8:0] dbg_events;
    logic [3:0] dbg_state;
    logic [15:0] dbg_pointer;
    logic [16:0] dbg_idle;
    logic [7:0] dbg_data;
    i2c_diagnostic_bank monitor(.read_data(dbg_data),.*);''')
 s=s.replace('        read_data=capture_data;', "        read_data=capture_data;\n        if(byte_address>=13'h1300 && byte_address<13'h1340)read_data=dbg_data;")
 (OUT/'diagnostic_core.sv').write_text(s)
 s=(BASE/'runtime_capture_top.sv').read_text().replace('runtime_capture_top','diagnostic_top').replace('runtime_capture_core','diagnostic_core');(OUT/'diagnostic_top.sv').write_text(s)
if __name__=='__main__':generate()
