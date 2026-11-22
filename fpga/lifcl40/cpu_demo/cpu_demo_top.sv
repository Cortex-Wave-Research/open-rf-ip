// LIFCL-40-EVN autonomous CPU/chirp demo. No external reset input is used.
module cpu_demo_top (
    input  logic clk_12mhz,
    output logic cpu_ready_n,
    output logic waveform_active_n
);
    logic [2:0] reset_count = 3'd0;
    logic system_reset = 1'b1;
    always_ff @(posedge clk_12mhz) begin
        if (!reset_count[2]) begin
            reset_count <= reset_count + 1'b1;
            system_reset <= 1'b1;
        end else begin
            system_reset <= 1'b0;
        end
    end

    logic signed [17:0] i_out, q_out;
    logic sample_valid, chirp_start, chirp_end;
    logic [31:0] mailbox_o;
    logic bus_fault;
    openrf_vexriscv_system #(
        .HIGH_PURITY(0), .ENGINE_KIND(1),
        .ROM_FILE("build/lifcl40/cpu_demo/firmware.hex")
    ) system (
        .clk(clk_12mhz), .rst(system_reset),
        .i_out(i_out), .q_out(q_out), .sample_valid(sample_valid),
        .chirp_start(chirp_start), .chirp_end(chirp_end),
        .mailbox_o(mailbox_o), .bus_fault(bus_fault)
    );

    logic cpu_ready;
    logic waveform_seen;
    always_ff @(posedge clk_12mhz) begin
        if (system_reset) begin
            cpu_ready <= 1'b0;
            waveform_seen <= 1'b0;
        end else begin
            if (mailbox_o == 32'h600d600d) cpu_ready <= 1'b1;
            else if (mailbox_o[31:16] == 16'hdead || bus_fault) cpu_ready <= 1'b0;
            if (sample_valid && ((|i_out) || (|q_out) || chirp_start || chirp_end))
                waveform_seen <= 1'b1;
        end
    end
    // Board LEDs are active-low. D3 means firmware setup passed; D4 means
    // nonzero waveform data or a chirp boundary was observed (or error latched).
    assign cpu_ready_n = ~cpu_ready;
    assign waveform_active_n = (bus_fault || mailbox_o[31:16] == 16'hdead || waveform_seen) ?
                                1'b0 : 1'b1;
endmodule
