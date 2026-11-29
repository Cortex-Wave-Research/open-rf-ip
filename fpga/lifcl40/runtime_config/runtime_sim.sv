module runtime_sim(input logic clk,rst,scl,master_low,output wire sda,output logic led0,led1);
    logic sda_low;
    assign sda=~(master_low || sda_low);
    runtime_core core(.sda_in(sda),.*);
endmodule
