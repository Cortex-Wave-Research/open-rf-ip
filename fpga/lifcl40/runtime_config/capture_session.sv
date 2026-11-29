// Board-only capture ownership; production capture_store remains unchanged.
module capture_session #(
    parameter logic [31:0] LEASE_CYCLES=32'd720000000,
    parameter logic [31:0] CAPTURE_CYCLES=32'd120000
)(
    input logic clk,rst,req,we,access_ok,
    input logic [11:0] addr,
    input logic [31:0] wdata,
    output logic [31:0] rdata,
    output logic bus_error,
    input logic signed [13:0] i_sample,q_sample,
    input logic valid,chirp_start,chirp_end,
    input logic [12:0] byte_address,
    output logic [7:0] read_data,
    output logic done,error,active
);
    localparam logic [2:0] LEGACY=0,PREPARING=1,ARMED=2,CAPTURING=3,COMPLETE=4,FAILED=5;
    logic [2:0] state;
    logic [31:0] generation,config_id,capture_error,action_error;
    logic [31:0] expected_generation,expected_config,requested_ticket,ticket;
    logic [31:0] lease_remaining,watchdog,written;
    logic [1:0] lock_state;
    logic [10:0] sample_count;
    logic hold_store,started,metadata_valid,store_done,store_error;
    logic [7:0] store_data;
    (* ram_style="block" *) logic [31:0] metadata [0:31];
    logic [31:0] metadata_word;
    wire store_reset=rst || hold_store;
    wire expiring=lock_state==1 && lease_remaining<=1;
    assign done=store_done;
    assign error=store_error || capture_error!=0;
    assign active=(state==LEGACY && started && !done && !error) ||
                  state==PREPARING || state==ARMED || state==CAPTURING;
    capture_store store(.rst(store_reset),.read_data(store_data),
        .done(store_done),.error(store_error),.*);

    always_comb begin
        rdata=0;bus_error=0;
        if(!access_ok || addr[1:0]!=0)bus_error=1;
        else if(addr>=12'h280 && addr<12'h300)
            bus_error=!we || state!=COMPLETE || metadata_valid || lock_state==1;
        else case(addr)
            12'h200:begin rdata={29'd0,state};bus_error=we;end
            12'h204:begin rdata=generation;bus_error=we;end
            12'h208:begin rdata=capture_error;bus_error=we;end
            12'h20c:begin rdata={30'd0,lock_state};bus_error=we;end
            12'h210:begin rdata=ticket;bus_error=we;end
            12'h214:begin rdata=config_id;bus_error=we;end
            12'h218:begin rdata={21'd0,sample_count};bus_error=we;end
            12'h21c:begin rdata={31'd0,metadata_valid};bus_error=we;end
            12'h220:bus_error=!we || wdata<1 || wdata>7;
            12'h224:begin rdata=action_error;bus_error=we;end
            12'h228:rdata=expected_generation;
            12'h22c:rdata=expected_config;
            12'h230:rdata=requested_ticket;
            12'h234:bus_error=!we || state!=PREPARING || wdata==0;
            default:bus_error=1;
        endcase
        read_data=store_data;
        if(byte_address>=13'h1200 && byte_address<13'h1280)
            read_data=metadata_valid ? metadata_word[8*byte_address[1:0] +:8] : 8'd0;
        if(byte_address>=13'h1180 && byte_address<13'h1190)begin
            case(byte_address[3:0])
                0:read_data="R";1:read_data="C";2:read_data="A";3:read_data="P";
                4:read_data=1;9:read_data=4;12:read_data=128;
                default:read_data=0;
            endcase
        end
    end

    always_ff @(posedge clk)begin
        metadata_word<=metadata[byte_address[6:2]];
        if(req && we && !bus_error && addr>=12'h280 && addr<12'h300)
            metadata[addr[6:2]]<=wdata;
        if(rst)begin
            state<=LEGACY;generation<=0;config_id<=0;capture_error<=0;action_error<=0;
            expected_generation<=0;expected_config<=0;requested_ticket<=0;ticket<=0;
            lease_remaining<=0;watchdog<=0;written<=0;lock_state<=0;
            sample_count<=0;hold_store<=0;started<=0;metadata_valid<=0;
        end else begin
            if(!hold_store && !done && !store_error && valid && (started || chirp_start))begin
                started<=1;sample_count<=sample_count+11'd1;
            end
            if(lock_state==1)begin
                if(expiring)begin lock_state<=2;lease_remaining<=0;end
                else lease_remaining<=lease_remaining-32'd1;
            end
            if(state==ARMED || state==CAPTURING)begin
                if(store_done)state<=COMPLETE;
                else if(store_error || watchdog==0)begin
                    state<=FAILED;capture_error<=store_error ? 32'd1 : 32'd2;hold_store<=1;
                end else begin
                    watchdog<=watchdog-32'd1;
                    if(valid && chirp_start)state<=CAPTURING;
                end
            end
            if(req && we && !bus_error)begin
                if(addr>=12'h280 && addr<12'h300)written[addr[6:2]]<=1;
                else case(addr)
                    12'h228:expected_generation<=wdata;
                    12'h22c:expected_config<=wdata;
                    12'h230:requested_ticket<=wdata;
                    12'h234:config_id<=wdata;
                    12'h220:begin
                        action_error<=0;
                        case(wdata)
                            1:begin
                                if(lock_state==1)action_error<=14;
                                else if(active)action_error<=13;
                                else if(generation==32'hffffffff)action_error<=12;
                                else begin
                                    generation<=generation+32'd1;state<=PREPARING;
                                    hold_store<=1;started<=0;sample_count<=0;capture_error<=0;
                                    metadata_valid<=0;written<=0;config_id<=0;lock_state<=0;
                                end
                            end
                            2:begin
                                if(state!=COMPLETE || written!=32'hffffffff || metadata_valid)
                                    action_error<=12;
                                else metadata_valid<=1;
                            end
                            3:begin
                                if(state!=PREPARING || config_id==0)action_error<=12;
                                else begin state<=ARMED;hold_store<=0;watchdog<=CAPTURE_CYCLES;end
                            end
                            4,7:begin
                                if(lock_state==1)action_error<=14;
                                else begin
                                    hold_store<=1;state<=FAILED;metadata_valid<=0;
                                    capture_error<=wdata==4 ? 32'd3 : 32'd4;
                                end
                            end
                            5:begin
                                if(expected_generation!=generation || expected_config!=config_id)
                                    action_error<=15;
                                else if(lock_state==1)action_error<=14;
                                else if(state!=COMPLETE || !metadata_valid || requested_ticket==0)
                                    action_error<=12;
                                else begin
                                    lock_state<=1;ticket<=requested_ticket;lease_remaining<=LEASE_CYCLES;
                                end
                            end
                            6:begin
                                if(expected_generation!=generation || expected_config!=config_id || requested_ticket!=ticket)
                                    action_error<=15;
                                else if(lock_state==2 || expiring)action_error<=16;
                                else if(lock_state!=1)action_error<=12;
                                else begin lock_state<=0;lease_remaining<=0;end
                            end
                            default:action_error<=12;
                        endcase
                    end
                    default:begin end
                endcase
            end
        end
    end
endmodule
