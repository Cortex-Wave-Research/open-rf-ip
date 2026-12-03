`timescale 1ns/1ps
module watchdog_tb;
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
 watchdog_command_i2c target(.clk(clk),.rst(rst),.scl(scl),.sda_in(sda),.sda_low(cmd_low),
 .ready(!pending && !frame_valid),.status_data(status_data),.result_data(result_data),.*);
 wire [8:0] dbg_events;wire [3:0] dbg_state;wire [15:0] dbg_pointer;wire [31:0] dbg_idle;
 wire [12:0] byte_address; reg [7:0] read_data;wire [7:0] dbg_data;
 watchdog_diagnostic_bank monitor(.read_data(dbg_data),.*);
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


 integer scenario,n,k;reg [7:0] value;integer gap;
 reg [127:0] feature=128'h00000080000004000000000150414352;
 task read_diag;begin
 start_bus();send('h54);send('h13);send('h00);start_bus();send('h55);
 $write("DIAG ");for(n=0;n<64;n=n+1)begin receive(n<63,value);$write("%02x",value);end
 $display("");stop_bus();end endtask
 task read_cap;begin
 start_bus();send('h54);send('h11);send('h80);start_bus();send('h55);
 for(n=0;n<16;n=n+1)begin receive(n<15,value);if(value!==feature[8*n+:8])$fatal(1,"RCAP %0d",n);end
 stop_bus();$display("RCAP PASS");end endtask
 task read_status(input integer pause_ns,input bit chunks);begin
 start_bus();send('h56);send('h12);send('h00);start_bus();send('h57);
 #(pause_ns);
 $write("STATUS ");for(n=0;n<128;n=n+1)begin
 if(chunks && n%16==0)#1000000;
 receive(n<127,value);$write("%02x",value);end
 $display("");stop_bus();end endtask
 initial begin
 if(!$value$plusargs("CASE=%d",scenario))scenario=0;
 #1000;rst=0;#1000;
 @(negedge clk);addr='h10c;wdata=1;we=1;req=1;@(negedge clk);req=0;we=0;
 read_diag();read_cap();
 case(scenario)
 0:read_status(0,0);
 1:read_status(0,1);
 2:read_status(11000000,0);
 3:read_status(20000000,0);
 4:read_status(50000000,0);
 5:begin read_status(110000000,0);read_status(0,0);end
 6:begin // valid repeated START interrupts partial pointer before a fresh status read
   start_bus();send('h56);send('h12);read_status(0,0);
 end
 7:begin // observable STOP while receiving pointer (target has released SDA)
   start_bus();send('h56);send('h12);stop_bus();read_status(0,0);
 end
 8:begin read_status(0,0);read_status(0,0);end
 9:begin read_status(0,0);read_cap();read_status(0,0);end
 10:begin // interrupted command: staged byte must never publish after timeout
   start_bus();send('h56);send('h12);send('h80);send('h4f);
   #110000000;
   if(target.state!=0 || cmd_low || frame_valid || pending)$fatal(1,"RX timeout recovery");
   stop_bus();read_status(0,0);
 end
 default:$fatal(1,"unknown case");
 endcase
 read_cap();read_diag();read_diag();
 if(frame_valid || pending)$fatal(1,"no command may publish");
 $finish;
 end
endmodule
