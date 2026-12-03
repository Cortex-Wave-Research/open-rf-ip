`timescale 1ns/1ps
module parameter_probe #(parameter integer N=1)(output reg done=0);
 reg clk=0;always #5 clk=~clk;
 reg rst=1,scl=1,sda_in=1,ready=1;
 wire sda_low,frame_valid;wire [511:0] frame;wire [1:0] diagnostic;
 wire [8:0] dbg_events;wire [3:0] dbg_state;wire [15:0] dbg_pointer;wire [31:0] dbg_idle;
 watchdog_command_i2c #(.TIMEOUT_CYCLES(N)) dut(.status_data(1024'd0),.result_data(1024'd0),.*);
 task tick;begin @(posedge clk);#1;end endtask
 localparam integer W=N>1?$clog2(N):1;
 integer remaining;
 initial begin
 tick();@(negedge clk);rst=0;
 if($bits(dut.idle_count)!=(N>1?$clog2(N):1))$fatal(1,"width %0d",N);
 if(32'(dut.TIMEOUT_LIMIT)!=N-1)$fatal(1,"truncated limit %0d",N);
 // Natural counting for small N; seed near the boundary for large N only.
 sda_in=0;wait(dbg_state==1);#1; // enter ADDRESS through a real synchronized START
 if(N>17)dut.idle_count=W'(N-3);#1;
 remaining=N>17?3:N;
 repeat(remaining-1)begin tick();if(diagnostic==2)$fatal(1,"early expiry %0d",N);end
 if(dbg_idle!=N-1 || !dbg_events[7])$fatal(1,"boundary observation %0d",N);
 tick();if(diagnostic!=2 || sda_low || frame_valid || dbg_state!=0 || dbg_idle!=0)$fatal(1,"recovery N=%0d diag=%0d SDA=%0d frame=%0d state=%0d idle=%0d",N,diagnostic,sda_low,frame_valid,dbg_state,dbg_idle);
 repeat(4)tick();if(dbg_events[7])$fatal(1,"repeated expiry %0d",N);
 // Preserve original priority: an SCL edge coincident with terminal count
 // does not cancel expiry. This explicit boundary is not a new policy change.
 sda_in=1;repeat(5)tick();sda_in=0;wait(dbg_state==1);#1;
 dut.idle_count=W'(N-1);dut.sc=3'b010;
 tick();if(dbg_state!=0 || diagnostic!=2)$fatal(1,"terminal edge priority %0d",N);
 $display("PARAM PASS N=%0d width=%0d",N,$bits(dut.idle_count));done=1;
 end
endmodule
module parameter_tb;
 wire [9:0] done;
 parameter_probe #(1) p0(done[0]);parameter_probe #(2) p1(done[1]);
 parameter_probe #(3) p2(done[2]);parameter_probe #(7) p3(done[3]);
 parameter_probe #(8) p4(done[4]);parameter_probe #(17) p5(done[5]);
 parameter_probe #(131072) p6(done[6]);parameter_probe #(131073) p7(done[7]);
 parameter_probe #(1200000) p8(done[8]);parameter_probe #(12000000) p9(done[9]);
 initial begin wait(&done);#1;$finish;end
 initial begin #10000;$fatal(1,"parameter test deadline");end
endmodule
