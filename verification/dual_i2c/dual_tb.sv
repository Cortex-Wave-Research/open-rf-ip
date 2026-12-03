`timescale 1ns/1ps
module dual_tb;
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
 capture_command_i2c target(.clk(clk),.rst(rst),.scl(scl),.sda_in(sda),.sda_low(cmd_low),
 .ready(!pending && !frame_valid),.status_data(status_data),.result_data(result_data),.*);
 wire [12:0] byte_address; reg [7:0] read_data;
 always @* case(byte_address)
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

 task reset_bus;begin
 scl=1;master_low=0;rst=1;#2000;rst=0;#2000;
 @(negedge clk);addr='h10c;wdata=1;we=1;req=1;
 @(negedge clk);req=0;we=0;#1000;
 end endtask
 task begin_read(input bit runtime_target);begin
 start_bus();send(runtime_target?'h56:'h54);
 send(runtime_target?'h12:'h11);send(runtime_target?'h00:'h80);
 start_bus();send(runtime_target?'h57:'h55);
 end endtask
 integer n,j,scenario;reg [7:0] value;reg [1023:0] expected;
 reg [127:0] feature=128'h00000080000004000000000150414352;
 task identify(input bit runtime_target);begin
 begin_read(runtime_target);expected=status_data;
 for(n=0;n<(runtime_target?128:16);n=n+1)begin
 receive(n<(runtime_target?127:15),value);
 if(value !== (runtime_target?expected[8*n+:8]:feature[8*n+:8]))$fatal(1,"incorrect response byte %0d",n);
 if(runtime_target && legacy_low)$fatal(1,"legacy drives other target");
 if(!runtime_target && cmd_low)$fatal(1,"runtime drives other target");
 end
 stop_bus();if(!sda)$fatal(1,"bus not released");
 end endtask
 integer seen_cmd=0,seen_legacy=0;
 always @(posedge clk)begin
 if(!rst && target.start_seen)seen_cmd=seen_cmd+1;
 if(!rst && legacy.start_seen)seen_legacy=seen_legacy+1;
 end
 task probe_byte(input [7:0] data,output reg ack);integer b;begin
 for(b=7;b>=0;b=b-1)begin scl=0;master_low=!data[b];#20000;scl=1;#20000;end
 scl=0;master_low=0;#20000;scl=1;#20000;ack=!sda;
 $display("PROBE byte=%02x ack=%0d cmd_low=%0d legacy_low=%0d",data,ack,cmd_low,legacy_low);
 scl=0;#20000;
 end endtask
 task probe_address;reg ack;integer before_cmd,before_legacy,k;begin
 before_cmd=seen_cmd;before_legacy=seen_legacy;start_bus();
 $display("START_DETECTED cmd=%0d legacy=%0d",seen_cmd-before_cmd,seen_legacy-before_legacy);
 probe_byte('h54,ack);
 if(ack)begin
 probe_byte('h11,ack);
 if(ack)begin
 probe_byte('h80,ack);
 if(ack)begin
 start_bus();probe_byte('h55,ack);
 if(ack)begin
 $write("PROBE_DATA ");
 for(k=0;k<16;k=k+1)begin receive(k<15,value);$write("%02x",value);end
 $display("");
 end
 end
 end
 end
 stop_bus();
 end endtask
 initial begin
 if(!$value$plusargs("CASE=%d",scenario))scenario=0;
 reset_bus();
 case(scenario)
 0:begin identify(0);identify(1);identify(0);identify(1);end
 1:begin begin_read(1);if(!cmd_low)$fatal(1,"expected held zero");probe_address();end
 2:begin begin_read(1);#11000000;if(cmd_low)$fatal(1,"watchdog did not release");identify(0);identify(1);end
 3:begin begin_read(0);#20000000;if(!legacy_low)$fatal(1,"legacy unexpectedly released");probe_address();end
 4:begin begin_read(1);stop_bus();$display("STOP_ATTEMPT sda=%0d cmd_low=%0d legacy_low=%0d",sda,cmd_low,legacy_low);probe_address();end
 5:begin begin_read(0);stop_bus();$display("STOP_ATTEMPT sda=%0d cmd_low=%0d legacy_low=%0d",sda,cmd_low,legacy_low);probe_address();end
 6:begin begin_read(1);rst=1;#2000;rst=0;#2000;identify(0);identify(1);end
 7:begin begin_read(0);rst=1;#2000;rst=0;#2000;identify(0);identify(1);end
 8:begin start_bus();send('h56);send('h12);identify(0);identify(1);end
 9:begin start_bus();send('h54);send('h11);stop_bus();identify(1);identify(0);end
 10:begin #20000000;identify(0);identify(1);end
 11:begin begin_read(1);receive(0,value);identify(0);identify(1);end
 12:begin begin_read(1);receive(1,value);probe_address();end
 13:begin begin_read(0);receive(1,value);probe_address();end
 14:begin start_bus();send('h56);#11000000;probe_address();end
 15:begin begin_read(1);receive(1,value);
 // Both next-byte bit7 and prior last bit are zero; abandon with SCL high.
 scl=1;#20000;#11000000;master_low=0;#20000;identify(0);identify(1);end
 16:begin begin_read(1);#11000000;
 for(j=0;j<128;j=j+1)begin receive(j<127,value);if(value!==8'hff)$fatal(1,"expected timeout FF");end
 stop_bus();#20000000;identify(0);identify(1);end
 default:$fatal(1,"unknown scenario");
 endcase
 // A deliberate FPGA/global reset is the reference recovery, not a host bus clear.
 reset_bus();identify(0);identify(1);
 $display("CASE %0d RECOVERY_PASS",scenario);$finish;
 end
endmodule
