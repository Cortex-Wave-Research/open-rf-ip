// Board-only passive instrumentation. No bus master or waveform control added.
module cpu_capture_core #(
    parameter ROM_FILE="build/lifcl40/cpu_capture/firmware.hex"
) (
    input logic clk, rst, scl, sda_in,
    output logic sda_low, led0, led1
);
    logic signed [17:0] i_out, q_out;
    logic valid, chirp_start, chirp_end;
    logic [31:0] mailbox_o;
    logic bus_fault;
    openrf_vexriscv_system #(
        .HIGH_PURITY(0), .ENGINE_KIND(1), .ROM_FILE(ROM_FILE)
    ) system (
        .clk(clk), .rst(rst), .i_out(i_out), .q_out(q_out),
        .sample_valid(valid), .chirp_start(chirp_start), .chirp_end(chirp_end),
        .mailbox_o(mailbox_o), .bus_fault(bus_fault)
    );

    // Compact outputs are sign-extended by the existing CPU system wrapper.
    // This slice removes only redundant sign bits: no scaling or rounding.
    logic signed [13:0] i_sample, q_sample;
    assign i_sample = $signed(i_out[13:0]);
    assign q_sample = $signed(q_out[13:0]);
    logic width_error;
    always_ff @(posedge clk) begin
        if (rst) width_error <= 1'b0;
        else if (valid && ((i_out[17:14] != {4{i_out[13]}}) ||
                          (q_out[17:14] != {4{q_out[13]}})))
            width_error <= 1'b1;
    end
    logic done, error;
    logic [12:0] byte_address;
    logic [7:0] capture_data, read_data;
    // Do not gate capture with the later firmware success mailbox. Sample zero
    // is the first valid/start pair after reset, before CPU status polling ends.
    capture_store store(.read_data(capture_data), .*);
    capture_i2c transport(.*);

    wire ready = mailbox_o == 32'h600d600d;
    wire firmware_error = mailbox_o[31:16] == 16'hdead;
    wire any_error = error || bus_fault || firmware_error || width_error;
    assign led0 = ~(done && ready && !any_error);
    assign led1 = ~any_error;

    // Separate read-only identity/status window, leaving all RFC1 bytes intact.
    // 0x1100: "CP63", version 1, flags, width 14, reserved 0,
    // little-endian live mailbox, four reserved zeros. No write side effects.
    always_comb begin
        read_data = capture_data;
        if (byte_address[12:4] == 9'h110) begin
            case (byte_address[3:0])
                0: read_data = "C";
                1: read_data = "P";
                2: read_data = "6";
                3: read_data = "3";
                4: read_data = 8'd1;
                5: read_data = {2'b00,ready,width_error,firmware_error,bus_fault,error,done};
                6: read_data = 8'd14;
                8: read_data = mailbox_o[7:0];
                9: read_data = mailbox_o[15:8];
                10: read_data = mailbox_o[23:16];
                11: read_data = mailbox_o[31:24];
                default: read_data = 8'd0;
            endcase
        end
    end
endmodule
