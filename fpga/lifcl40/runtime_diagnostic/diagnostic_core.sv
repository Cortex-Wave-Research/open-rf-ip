module diagnostic_core (
    input logic clk,rst,scl,sda_in,
    output logic sda_low,led0,led1
);
    logic signed [13:0] i_out,q_out;
    logic sample_valid,chirp_start,chirp_end,bus_fault,wb_idle;
    logic [31:0] mailbox_o;
    logic peripheral_req,peripheral_we,peripheral_access_ok,peripheral_error;
    logic [11:0] peripheral_addr;
    logic [31:0] peripheral_wdata,peripheral_rdata;
    logic pending,ready,fault,wave_reset,command_fault,capture_fault;
    assign fault=command_fault || capture_fault;
    always_ff @(posedge clk)begin
        if(rst)capture_fault<=0;
        else if(peripheral_req && capture_select && capture_bus_error)capture_fault<=1;
    end
    logic [31:0] unused_epoch,unused_command_state;
    logic [1023:0] result_data,status_data;
    logic frame_valid;
    logic [511:0] frame;
    logic [1:0] diagnostic;
    logic [8:0] dbg_events;
    logic [3:0] dbg_state;
    logic [15:0] dbg_pointer;
    logic [16:0] dbg_idle;
    logic [7:0] dbg_data;
    i2c_diagnostic_bank monitor(.read_data(dbg_data),.*);
    logic cmd_low,legacy_low,done,error,capture_active;
    logic [31:0] command_rdata,capture_rdata;
    logic command_error,capture_bus_error;
    wire capture_select=peripheral_addr[11:8]==4'h2;
    assign peripheral_rdata=capture_select ? capture_rdata : command_rdata;
    assign peripheral_error=capture_select ? capture_bus_error : command_error;
    logic [12:0] byte_address;
    logic [7:0] read_data,capture_data;
    runtime_system #(.ROM_FILE("build/lifcl40/runtime_diagnostic/firmware-build/firmware.hex")) system(.*);
    capture_command_mailbox mailbox_regs(.req(peripheral_req && !capture_select),.we(peripheral_we),
        .addr(peripheral_addr),.wdata(peripheral_wdata),.rdata(command_rdata),
        .access_ok(peripheral_access_ok),.error(command_error),
        .capture_active(capture_active),.capture_done(done),
        .capture_bus_fault(capture_fault),.fault(command_fault),.epoch(unused_epoch),.command_state(unused_command_state),.*);
    diagnostic_command_i2c commands(.ready(!pending && !frame_valid),.sda_low(cmd_low),.*);
    capture_i2c legacy(.sda_low(legacy_low),.*);
    capture_session capture(.req(peripheral_req && capture_select),.we(peripheral_we),
        .addr(peripheral_addr),.wdata(peripheral_wdata),.access_ok(peripheral_access_ok),
        .rdata(capture_rdata),.bus_error(capture_bus_error),.active(capture_active),
        .i_sample(i_out),.q_sample(q_out),.valid(sample_valid),.read_data(capture_data),.*);
    assign sda_low=cmd_low || legacy_low;
    assign led0=~(ready && !bus_fault && !fault);
    assign led1=bus_fault || fault || error ? 1'b0 : 1'b1;
    always_comb begin
        read_data=capture_data;
        if(byte_address>=13'h1300 && byte_address<13'h1340)read_data=dbg_data;
        if(byte_address[12:4]==9'h110)begin
            case(byte_address[3:0])
                0:read_data="C";1:read_data="P";2:read_data="6";3:read_data="3";
                4:read_data=1;
                5:read_data={2'b00,ready,1'b0,(mailbox_o[31:16]==16'hdead),bus_fault,error,done};
                6:read_data=14;
                8:read_data=mailbox_o[7:0];9:read_data=mailbox_o[15:8];
                10:read_data=mailbox_o[23:16];11:read_data=mailbox_o[31:24];
                default:read_data=0;
            endcase
        end
    end
endmodule
