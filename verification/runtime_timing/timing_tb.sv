`timescale 1ns/1ps
module timing_tb;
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
 integer gap,which,n,pass; reg [15:0] ptr;reg [7:0] value;reg [127:0] feature=128'h00000080000004000000000150414352;
 initial begin
 if(!$value$plusargs("GAP=%d",gap))gap=0;
 if(!$value$plusargs("WHERE=%d",which))which=0;
 #1000;rst=0;#1000;
 // Check the real mailbox reset image before emulating firmware's READY write.
 if(status_data!==1024'h0000000134365452)$fatal(1,"reset status");
 @(negedge clk);addr='h10c;wdata=1;we=1;req=1;
 @(negedge clk);req=0;we=0;
 for(pass=0;pass<2;pass=pass+1)begin
 start_bus();send('h54);send('h11);send('h80);start_bus();send('h55);
 for(n=0;n<16;n=n+1)begin receive(n<15,value); if(value!==feature[8*n+:8])$fatal(1,"RCAP byte %d",n);end
 stop_bus();
 ptr=which==6 ? 16'h1400 : 16'h1200;
 start_bus();send('h56);
 if(which==2 && pass==0)#(gap);
 send(ptr[15:8]);
 if(which==3 && pass==0)#(gap);
 send(ptr[7:0]);
 if(which==4 && pass==0)#(gap);
 start_bus();send('h57);
 if(which==5 && pass==0)begin rst=1;#1000;end
 if(which==7 && pass==0)stop_bus(); // observable STOP can drop a live read without timeout


 if(which==0 && pass==0)#(gap);
 $write("DATA ");
 for(n=0;n<128;n=n+1)begin
 if(which==1 && n==32 && pass==0)#(gap);
 if(which==8 && n%16==0 && pass==0)#(gap);
 receive(n<127,value);$write("%02x",value);
 end
 $display("");stop_bus();
 $display("DIAGNOSTIC %0d",diagnostic);
 rst=0;#1000;
 if(which==5)begin @(negedge clk);addr='h10c;wdata=1;we=1;req=1;@(negedge clk);req=0;we=0;end
 if(which==6)which=9;
 end
 $finish;
 end
endmodule
