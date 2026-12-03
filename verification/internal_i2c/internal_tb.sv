`timescale 1ns/1ps
module internal_tb;
 reg clk=0; always #41.667 clk=~clk;
 reg rst=1,scl=1,master_low=0;
 wire cmd_low,legacy_low; wire sda; assign sda=!(master_low|cmd_low|legacy_low);
 wire [1023:0] status_data,result_data;
 wire frame_valid; wire [511:0] frame; wire [1:0] diagnostic;
 reg req=0,we=0; reg [11:0] addr=0; reg [31:0] wdata=0;
 wire pending,ready,fault,wave_reset,error; wire [31:0] rdata,epoch,command_state;
 capture_command_mailbox mb(.clk(clk),.rst(rst),.frame_valid(frame_valid),.frame(frame),.diagnostic(diagnostic),
 .req(req),.we(we),.addr(addr),.wdata(wdata),.access_ok(1'b1),.wb_idle(1'b1),
 .capture_active(1'b0),.capture_done(1'b0),.capture_bus_fault(1'b0),.*);
 diagnostic_command_i2c target(.clk(clk),.rst(rst),.scl(scl),.sda_in(sda),.sda_low(cmd_low),
 .ready(!pending && !frame_valid),.status_data(status_data),.result_data(result_data),.*);
 wire [8:0] dbg_events;wire [3:0] dbg_state;wire [15:0] dbg_pointer;wire [16:0] dbg_idle;
 wire [12:0] byte_address; reg [7:0] read_data;wire [7:0] dbg_data;
 i2c_diagnostic_bank monitor(.read_data(dbg_data),.*);
 wire ref_low,ref_valid;wire [511:0] ref_frame;wire [1:0] ref_diag;
 capture_command_i2c reference_target(.sda_low(ref_low),.frame_valid(ref_valid),.frame(ref_frame),.diagnostic(ref_diag),.sda_in(sda),.ready(!pending && !frame_valid),.*);
 always @(negedge clk) if(!rst)begin
 if(ref_low!==cmd_low || ref_valid!==frame_valid || ref_frame!==frame || ref_diag!==diagnostic)$fatal(1,"functional observer equivalence");
 end
 always @* if(byte_address>=13'h1300 && byte_address<13'h1340)read_data=dbg_data;else case(byte_address)
 'h1180:read_data="R";'h1181:read_data="C";'h1182:read_data="A";'h1183:read_data="P";
 'h1184:read_data=1;'h1189:read_data=4;'h118c:read_data=128;default:read_data=0;endcase
 capture_i2c legacy(.clk(clk),.rst(rst),.scl(scl),.sda_in(sda),.sda_low(legacy_low),.*);
 task start_bus;begin scl=0;master_low=0;#20000;scl=1;#20000;master_low=1;#20000;scl=0;#20000;end endtask
 task stop_bus;begin scl=0;master_low=1;#20000;scl=1;#20000;master_low=0;#20000;end endtask
 task send(input [7:0] value);integer b;begin
 for(b=7;b>=0;b=b-1)begin scl=0;master_low=!value[b];#20000;scl=1;#20000;end
 scl=0;master_low=0;#20000;scl=1;#20000;if(sda!==0)$fatal(1,"NACK %h",value);
 scl=0;#20000;end endtask
 task receive(input bit more,output reg [7:0] value);integer b;begin
 master_low=0;value=0;
 for(b=0;b<8;b=b+1)begin scl=0;#20000;scl=1;#20000;value={value[6:0],sda};end
 scl=0;master_low=more;#20000;scl=1;#20000;scl=0;#20000;master_low=0;end endtask

 integer scenario,n,pass;reg [7:0] value;
 task read_diag;begin
 start_bus();send('h54);send('h13);send('h00);start_bus();send('h55);
 $write("DIAG ");for(n=0;n<64;n=n+1)begin receive(n<63,value);$write("%02x",value);end
 $display("");stop_bus();end endtask
 task read_status;begin
 start_bus();send('h56);send(scenario==3?'h14:'h12);send('h00);start_bus();send('h57);
 if(scenario==1)#11000000;
 if(scenario==2)begin rst=1;#1000;end
 if(scenario==4)begin receive(1,value);#11000000;end
 else begin
 $write("STATUS ");for(n=0;n<128;n=n+1)begin receive(n<127,value);$write("%02x",value);end
 $display("");end
 stop_bus();rst=0;#1000;
 end endtask
 initial begin
 if(!$value$plusargs("CASE=%d",scenario))scenario=0;
 #1000;rst=0;#1000;
 @(negedge clk);addr='h10c;wdata=1;we=1;req=1;@(negedge clk);req=0;we=0;
 read_diag();read_status();if(scenario==5)read_status();read_diag();read_diag();
 $finish;
 end
endmodule
