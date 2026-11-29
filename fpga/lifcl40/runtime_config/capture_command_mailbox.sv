module capture_command_mailbox (
    input logic clk,rst,frame_valid,
    input logic [511:0] frame,
    input logic [1:0] diagnostic,
    input logic req,we,capture_bus_fault,
    input logic [11:0] addr,
    input logic [31:0] wdata,
    input logic access_ok,wb_idle,capture_active,capture_done,
    output logic [31:0] rdata,
    output logic error,pending,ready,fault,wave_reset,
    output logic [31:0] epoch,command_state,
    output logic [1023:0] result_data,status_data
);
    logic [511:0] inbox;
    logic [1023:0] staging;
    logic [2:0] reset_count;
    assign wave_reset=reset_count!=0;
    always_comb begin
        rdata=0;error=0;
        if(addr[1:0]!=0 || !access_ok)error=1;
        else if(addr<12'h040)begin rdata=inbox[32*addr[5:2] +: 32];error=we;end
        else if(addr>=12'h080 && addr<12'h100)rdata=staging[32*addr[6:2] +: 32];
        else case(addr)
            12'h100: begin rdata={31'd0,pending};error=we;end
            12'h104: error=!we || !pending || (wdata!=2 && wdata!=3);
            12'h108: error=!we || !pending || (wdata!=4 && wdata!=5 && wdata!=6);
            12'h10c: begin rdata={31'd0,ready};error=we && wdata>1;end
            12'h110: error=!we || wdata!=1 || !wb_idle || wave_reset;
            12'h114: begin rdata={31'd0,wave_reset};error=we;end
            12'h118: begin rdata=epoch;error=we;end
            12'h11c: begin rdata={31'd0,(fault || capture_bus_fault)};error=we;end
            12'h120: begin rdata={31'd0,capture_active};error=we;end
            12'h124: begin rdata={31'd0,capture_done};error=we;end
            default:error=1;
        endcase
        status_data='0;
        status_data[0 +:32]=32'h34365452;
        status_data[32 +:32]=1;
        status_data[64 +:32]=command_state;
        status_data[96 +:32]={31'd0,pending};
        status_data[128 +:32]={30'd0,diagnostic};
        status_data[160 +:32]=epoch;
        status_data[192 +:32]={31'd0,ready};
        status_data[224 +:32]={31'd0,(fault || capture_bus_fault)};
    end
    always_ff @(posedge clk)begin
        if(rst)begin
            inbox<='0;staging<='0;result_data<='0;pending<=0;ready<=0;fault<=0;
            reset_count<=0;epoch<=0;command_state<=0;
        end else begin
            if(reset_count!=0)reset_count<=reset_count-1'b1;
            if(frame_valid && !pending)begin inbox<=frame;pending<=1;command_state<=1;end
            if(req && error)fault<=1;
            if(req && we && !error)begin
                if(addr>=12'h080 && addr<12'h100)begin
                    for(integer n=0;n<32;n=n+1)
                        if(addr[6:2]==5'(n))staging[32*n +:32]<=wdata;
                end
                else case(addr)
                    12'h104:command_state<=wdata;
                    12'h108:begin result_data<=staging;pending<=0;command_state<=wdata;end
                    12'h10c:ready<=wdata[0];
                    12'h110:begin reset_count<=4;epoch<=epoch+32'd1;end
                    default:begin end
                endcase
            end
        end
    end
endmodule
