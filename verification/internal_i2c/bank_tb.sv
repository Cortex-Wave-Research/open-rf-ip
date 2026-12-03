`timescale 1ns/1ps
module bank_tb;
 reg clk=0;always #5 clk=~clk;
 reg rst=1;reg [8:0] dbg_events=0;reg [3:0] dbg_state=7;
 reg [15:0] dbg_pointer=16'h1200;reg [16:0] dbg_idle=119999;
 reg [12:0] byte_address=13'h1300;wire [7:0] read_data;
 reg [511:0] saved;
 i2c_diagnostic_bank dut(.*);
 task tick;begin @(posedge clk);#1;end endtask
 initial begin
 tick();tick();rst=0;tick();
 if(dut.counters[9]!=1 || dut.fault_state!=15 || dut.fault_idle!=0)$fatal(1,"startup reset");
 saved=dut.snapshot;byte_address=13'h1310;dbg_events=1;
 tick();dbg_events=0;tick();
 if(dut.snapshot!==saved || dut.counters[0]!=1)$fatal(1,"snapshot not frozen");
 byte_address=13'h1300;tick();
 if(dut.snapshot===saved)$fatal(1,"snapshot not refreshed");
 // Boundary injection in the testbench only; no test-only ports in hardware.
 @(negedge clk);dut.counters[0]=16'hfffe;dut.sequence_count=32'hfffffffe;dbg_events=1;
 tick();tick();tick();dbg_events=0;
 if(dut.counters[0]!=16'hffff || dut.sequence_count!=32'hffffffff)$fatal(1,"saturation");
 dbg_events=9'h80;tick();dbg_events=0;
 if(dut.fault_state!=7 || dut.fault_idle!=119999)$fatal(1,"timeout observation");
 rst=1;tick();tick();tick();rst=0;tick();
 if(dut.counters[9]!=2 || dut.counters[0]!=16'hffff || dut.fault_state!=15)$fatal(1,"reset retention");
 $display("BANK PASS saturation, snapshot freeze/refresh, reset edge/retention, fault observation");$finish;
 end
endmodule
