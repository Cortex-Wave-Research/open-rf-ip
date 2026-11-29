// New board composition; canonical CPU, memory, adapter and CSR cores unchanged.
module runtime_system #(
    parameter ROM_FILE="build/lifcl40/runtime_config/firmware-build/firmware.hex"
)(
    input logic clk,rst,wave_reset,
    output logic signed [13:0] i_out,q_out,
    output logic sample_valid,chirp_start,chirp_end,
    output logic [31:0] mailbox_o,
    output logic bus_fault,wb_idle,peripheral_req,peripheral_we,peripheral_access_ok,
    output logic [11:0] peripheral_addr,
    output logic [31:0] peripheral_wdata,
    input logic [31:0] peripheral_rdata,
    input logic peripheral_error
);
    logic i_valid, i_ready, i_rsp_valid, i_error;
    logic [31:0] i_pc, i_inst;
    logic d_valid, d_ready, d_wr, d_rsp_ready, d_error;
    logic [31:0] d_address, d_data, d_rdata;
    logic [3:0] d_mask;
    logic [1:0] d_size;
    logic wb_cyc, wb_stb, wb_we, wb_ack, wb_err;
    logic [15:0] wb_addr;
    logic [31:0] wb_wdata, wb_rdata;
    logic [3:0] wb_sel;
    VexRiscv cpu (
        .clk(clk),.reset(rst),.iBus_cmd_valid(i_valid),.iBus_cmd_ready(i_ready),
        .iBus_cmd_payload_pc(i_pc),.iBus_rsp_valid(i_rsp_valid),
        .iBus_rsp_payload_error(i_error),.iBus_rsp_payload_inst(i_inst),
        .dBus_cmd_valid(d_valid),.dBus_cmd_ready(d_ready),.dBus_cmd_payload_wr(d_wr),
        .dBus_cmd_payload_address(d_address),.dBus_cmd_payload_data(d_data),
        .dBus_cmd_payload_mask(d_mask),.dBus_cmd_payload_size(d_size),
        .dBus_rsp_ready(d_rsp_ready),.dBus_rsp_error(d_error),.dBus_rsp_data(d_rdata));
    logic mem_ready,mem_rsp,mem_error,ext_rsp,ext_error,ext_pending;
    logic [31:0] mem_rdata,ext_rdata;
    wire ext_hit=d_address[31:12]==20'h40020;
    wire block_wave=wave_reset && d_address[31:16]==16'h4000;
    assign d_ready=mem_ready && !ext_pending && !mem_rsp && !block_wave;
    assign d_rsp_ready=mem_rsp || ext_rsp;
    assign d_error=mem_error || ext_error;
    assign d_rdata=ext_rsp ? ext_rdata : mem_rdata;
    assign peripheral_req=d_valid && d_ready && ext_hit;
    assign peripheral_we=d_wr;
    assign peripheral_addr=d_address[11:0];
    assign peripheral_wdata=d_data;
    assign peripheral_access_ok=d_size==2 && d_mask==15 && d_address[1:0]==0;
    assign wb_idle=mem_ready && !mem_rsp && !wb_cyc && !wb_stb;
    always_ff @(posedge clk)begin
        if(rst)begin ext_pending<=0;ext_rsp<=0;ext_error<=0;ext_rdata<=0;end
        else begin
            ext_pending<=peripheral_req;ext_rsp<=peripheral_req && !d_wr;
            ext_error<=peripheral_req && peripheral_error;
            if(peripheral_req)ext_rdata<=peripheral_error ? 32'd0 : peripheral_rdata;
        end
    end
    openrf_cpu_memory #(.ROM_FILE(ROM_FILE)) memory_bus (
        .d_valid(d_valid && !ext_hit && !ext_pending && !mem_rsp && !block_wave),
        .d_ready(mem_ready),.d_rsp_ready(mem_rsp),.d_error(mem_error),.d_rdata(mem_rdata),.*);

    openrf_controlled_chirp #(.HIGH_PURITY(0)) controlled (
        .wb_clk_i(clk),.wb_rst_i(rst || wave_reset),.wb_cyc_i(wb_cyc),.wb_stb_i(wb_stb),
        .wb_we_i(wb_we),.wb_adr_i(wb_addr),.wb_dat_i(wb_wdata),.wb_sel_i(wb_sel),
        .wb_dat_o(wb_rdata),.wb_ack_o(wb_ack),.wb_err_o(wb_err),.*);
endmodule
