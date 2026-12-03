// Independent 0x2b target; legacy 0x2a remains unchanged. All logic uses clk.
module watchdog_command_i2c #(
    parameter integer TIMEOUT_CYCLES=1200000
)(
    input logic clk,rst,scl,sda_in,ready,
    input logic [1023:0] result_data,status_data,
    output logic sda_low,frame_valid,
    output logic [511:0] frame,
    output logic [8:0] dbg_events,
    output wire [3:0] dbg_state,
    output wire [15:0] dbg_pointer,
    output wire [31:0] dbg_idle,
    output logic [1:0] diagnostic
);
    logic [2:0] sc,sd;
    wire rise=sc[2:1]==2'b01, fall=sc[2:1]==2'b10;
    wire start_seen=sc[2] && sc[1] && sd[2:1]==2'b10;
    wire stop_seen=sc[2] && sc[1] && sd[2:1]==2'b01;
    typedef enum logic [3:0] {IDLE,ADDRESS,HI,LO,RX,ACK_PREP,ACK_HOLD,
        TX,MASTER_ACK,NEXT,TX_PREP,WAIT_STOP} state_t;
    state_t state,after_ack;
    logic [6:0] shift;
    logic [2:0] bit_count;
    logic [15:0] pointer;
    logic [6:0] count;
    logic [1:0] trailing;
    logic [511:0] staging;
    logic [1023:0] snapshot;
    logic master_more,writing;
    // Supported 1..12000000 clocks (up to 1 nominal second at 12 MHz).
    // No unsigned conversion may turn negative/zero into a huge timeout.
    localparam integer TIMEOUT_WIDTH=TIMEOUT_CYCLES>1 ? $clog2(TIMEOUT_CYCLES) : 1;
    localparam logic [TIMEOUT_WIDTH-1:0] TIMEOUT_LIMIT=TIMEOUT_WIDTH'(TIMEOUT_CYCLES-1);
    if(TIMEOUT_CYCLES<1 || TIMEOUT_CYCLES>12000000)begin : invalid_timeout
        initial $fatal(1,"TIMEOUT_CYCLES must be in 1..12000000");
    end
    logic [TIMEOUT_WIDTH-1:0] idle_count;
    wire [7:0] received={shift[6:0],sd[2]};
    logic [7:0] tx_byte;
    always_comb begin
        tx_byte=8'd0;
        if(pointer[15:7]==9'h026 || pointer[15:7]==9'h024 || pointer[15:7]==9'h025)
            tx_byte=snapshot[8*pointer[6:0] +: 8];
    end
    always_ff @(posedge clk) begin
        sc<={sc[1:0],scl};sd<={sd[1:0],sda_in};frame_valid<=1'b0;
        if(rst) begin
            sc<=3'b111;sd<=3'b111;state<=IDLE;after_ack<=IDLE;
            sda_low<=0;frame_valid<=0;frame<='0;staging<='0;snapshot<='0;
            pointer<=0;count<=0;trailing<=0;shift<=0;bit_count<=7;
            master_more<=0;writing<=0;idle_count<=0;diagnostic<=0;
        end else begin
            if(rise || fall || start_seen || stop_seen || state==IDLE) idle_count<=0;
            else idle_count<=idle_count+1'b1;
            if(start_seen) begin
                if(writing)diagnostic<=1;
                writing<=0;count<=0;state<=ADDRESS;bit_count<=7;sda_low<=0;
            end else if(stop_seen) begin
                if(writing) begin
                    if(count==64 && state==WAIT_STOP && trailing<=1 && ready) begin
                        frame<=staging;frame_valid<=1;diagnostic<=0;
                    end else diagnostic<=1;
                end
                writing<=0;state<=IDLE;sda_low<=0;
            end else if(idle_count==TIMEOUT_LIMIT && state!=IDLE) begin
                diagnostic<=2;writing<=0;state<=IDLE;sda_low<=0;idle_count<=0;
            end else case(state)
                ADDRESS,HI,LO,RX: if(rise) begin
                    shift<=received[6:0];
                    if(bit_count!=0)bit_count<=bit_count-1'b1;
                    else begin
                        state<=ACK_PREP;
                        case(state)
                            ADDRESS: begin
                                if(received[7:1]!=7'h2b || (!received[0] && !ready))state<=IDLE;
                                else if(received[0]) begin
                                    snapshot<=pointer[15:7]==9'h026 ? result_data : status_data;
                                    if(pointer[15:7]==9'h025)pointer<=16'h1280;
                                    after_ack<=TX_PREP;
                                end else after_ack<=HI;
                            end
                            HI: begin pointer[15:8]<=received;after_ack<=LO;end
                            LO: begin
                                pointer[7:0]<=received;count<=0;
                                if({pointer[15:8],received}==16'h1280) begin
                                    after_ack<=RX;writing<=1;staging<='0;
                                end else begin
                                    after_ack<=IDLE;
                                    if({pointer[15:8],received}!=16'h1200 && {pointer[15:8],received}!=16'h1300)diagnostic<=3;
                                end
                            end
                            default: begin
                                for(integer n=0;n<64;n=n+1)
                                    if(count==7'(n))staging[8*n +: 8]<=received;
                                count<=count+1'b1;
                                after_ack<=count==63 ? WAIT_STOP : RX;trailing<=0;
                            end
                        endcase
                    end
                end
                ACK_PREP: if(fall)begin sda_low<=1;state<=ACK_HOLD;end
                ACK_HOLD: if(fall)begin sda_low<=0;state<=after_ack;bit_count<=7;end
                TX_PREP: begin sda_low<=~tx_byte[7];bit_count<=7;state<=TX;end
                TX: if(fall) begin
                    if(bit_count==0)begin sda_low<=0;state<=MASTER_ACK;end
                    else begin bit_count<=bit_count-1'b1;sda_low<=~tx_byte[bit_count-1'b1];end
                end
                MASTER_ACK: if(rise)begin master_more<=~sd[2];state<=NEXT;end
                NEXT: if(fall)begin
                    if(master_more)begin pointer<=pointer+1'b1;state<=TX_PREP;end
                    else begin state<=IDLE;sda_low<=0;end
                end
                WAIT_STOP: if(rise)begin
                    if(trailing!=3)trailing<=trailing+1'b1;
                end
                default: begin state<=IDLE;sda_low<=0;end
            endcase
        end
    end
    // Observation only: no assignments to original target registers.
    logic dbg_owned=0;
    wire dbg_timeout=idle_count==TIMEOUT_LIMIT && state!=IDLE;
    assign dbg_state=state;
    assign dbg_pointer=pointer;
    assign dbg_idle=32'(idle_count);
    always_comb begin
        dbg_events=0;
        if(!rst)begin
            if(start_seen)dbg_events[2]=dbg_owned;
            else if(stop_seen)dbg_events[8]=dbg_owned;
            else if(dbg_timeout)dbg_events[7]=1;
            else begin
                dbg_events[0]=state==ADDRESS && rise && bit_count==0 &&
                    received[7:1]==7'h2b && (received[0] || ready);
                dbg_events[1]=state==LO && rise && bit_count==0;
                dbg_events[3]=dbg_events[0] && received[0];
                dbg_events[4]=dbg_events[3] && pointer[15:7]!=9'h026;
                dbg_events[5]=state==TX_PREP;
                dbg_events[6]=state==TX && fall && bit_count==0;
            end
        end
    end
    always_ff @(posedge clk)begin
        if(rst || stop_seen || dbg_events[7])dbg_owned<=0;
        else if(!start_seen && state==ADDRESS && rise && bit_count==0)
            dbg_owned<=dbg_events[0];
    end

endmodule
