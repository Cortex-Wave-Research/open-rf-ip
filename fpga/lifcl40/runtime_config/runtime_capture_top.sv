module runtime_capture_top(input logic clk_12mhz,scl,inout wire sda,output logic led0,led1);
    logic [2:0] reset_count=0;
    logic system_reset=1;
    always_ff @(posedge clk_12mhz)begin
        if(!reset_count[2])begin reset_count<=reset_count+1'b1;system_reset<=1;end
        else system_reset<=0;
    end
    logic sda_low;
    assign sda=sda_low ? 1'b0 : 1'bz;
    runtime_capture_core core(.clk(clk_12mhz),.rst(system_reset),.scl(scl),.sda_in(sda),.*);
endmodule
