module cpu_capture_top (
    input logic clk_12mhz, scl,
    inout wire sda,
    output logic led0, led1
);
    // Same initialized startup sequence as M6.3A. Four counter increments,
    // then release; downstream sequential logic samples reset on five edges.
    logic [2:0] reset_count = 3'd0;
    logic system_reset = 1'b1;
    always_ff @(posedge clk_12mhz) begin
        if (!reset_count[2]) begin
            reset_count <= reset_count + 1'b1;
            system_reset <= 1'b1;
        end else system_reset <= 1'b0;
    end
    logic sda_low;
    assign sda = sda_low ? 1'b0 : 1'bz;
    cpu_capture_core core(.clk(clk_12mhz), .rst(system_reset), .scl(scl),
                          .sda_in(sda), .sda_low(sda_low), .led0(led0), .led1(led1));
endmodule
