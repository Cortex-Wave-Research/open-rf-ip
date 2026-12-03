// DIAGNOSTIC BUILD ONLY. Initialized on configuration, deliberately not cleared
// by system rst: sample reset assertions and preserve fault evidence across rst.
module watchdog_diagnostic_bank(
 input logic clk,rst,
 input logic [8:0] dbg_events,
 input logic [3:0] dbg_state,
 input logic [15:0] dbg_pointer,
 input logic [31:0] dbg_idle,
 input logic [12:0] byte_address,
 output logic [7:0] read_data
);
 logic [15:0] counters [0:9];
 logic [9:0] sticky=0;
 logic [31:0] sequence_count=0;
 logic was_reset=0;
 logic [15:0] last_pointer=0;
 logic [3:0] last_state=0,fault_state=0;
 logic [31:0] fault_idle=0;
 logic [511:0] snapshot=0;
 logic [511:0] live;
 wire [9:0] events={rst && !was_reset,dbg_events};
 initial for(integer n=0;n<10;n=n+1)counters[n]=0;
 always_comb begin
  live=0;
  live[0+:32]=32'h37324449; // ID27
  live[32+:16]=16'd2;live[48+:16]=16'd64;
  live[64+:10]=sticky;
  live[96+:32]=sequence_count;
  for(integer n=0;n<10;n=n+1)live[128+16*n+:16]=counters[n];
  live[288+:16]=last_pointer;
  live[304+:4]=last_state;live[312+:4]=fault_state;
  live[320+:32]=fault_idle;
  read_data=snapshot[8*byte_address[5:0]+:8];
 end
 always_ff @(posedge clk)begin
  was_reset<=rst;
  if(|events)begin
   sticky<=sticky|events;
   if(sequence_count!=32'hffffffff)sequence_count<=sequence_count+1'b1;
   // Reset is sampled before the target's synchronous reset assignment. Its
   // pre-reset state may be undefined at power-up: use an explicit sentinel.
   if(!events[9])begin last_pointer<=dbg_pointer;last_state<=dbg_state;end
  end
  for(integer n=0;n<10;n=n+1)
   if(events[n] && counters[n]!=16'hffff)counters[n]<=counters[n]+1'b1;
  if(events[7])begin fault_state<=dbg_state;fault_idle<=dbg_idle;end
  if(events[9])begin fault_state<=4'hf;fault_idle<=0;end
  // First byte is constant 'I'. Track live through that byte, then freeze for
  // the remaining 63 bytes. Always read the whole bank from address 1300.
  if(byte_address==13'h1300)snapshot<=live;
 end
endmodule
