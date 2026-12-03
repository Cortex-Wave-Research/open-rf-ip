# M6.4C.2 — Physical status framing investigation

**OFFLINE INVESTIGATION COMPLETE; PHYSICAL ROOT CAUSE NOT YET CONFIRMED.**

## Observed failure and preservation

Owner reports successful openFPGALoader SRAM programming of
`build/lifcl40/runtime_capture/runtime.bit`, followed by two identification failures
at `decode_status`: `ValueError: status framing`. The local bitstream SHA256 was
checked and matches the supplied
`d6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa`.
This verifies the local file, not what is currently loaded on the board.
Programming success and the two physical attempts are owner observations.
RCAP decoding precedes status decoding; the reported traceback indicates it passed.
No raw failed status bytes or bus trace were supplied.

No hardware access, programming, firmware/RTL/pin modification, synthesis,
bitstream replacement, commit or push occurred here. Prior physical and simulation
artifacts are retained. The only existing tracked source changed is Client's
identification error context; command and decoder semantics are unchanged.

## Complete transaction and source trace

`Client.identify()` reads 0x2A:0x1180 (16-byte RCAP capability), then
0x2B:0x1200 (128-byte RT64 status). Adapter `_Bus.read` calls PyFtdi 0.57.2
`exchange(b'\x12\x00',128,start=True,relax=True)` on port 0x2B.
The expected on-wire sequence is:

```
START 56 ACK 12 ACK 00 ACK REPEATED-START 57 ACK
128 bytes (master ACK on first 127, NACK on last) STOP
```

0x56/0x57 are address+direction bytes, not alternate target addresses.
Installed PyFtdi `exchange` performs write prolog, pointer write, read prolog,
read and STOP epilogue. `_send_check_ack` submits MPSSE commands and waits for
USB ACK response; `_do_read` also chunks commands to fit FIFOs. Consequently,
a correctly clocked 25 kHz transaction may contain host/USB pauses. No hardware
measurement establishes the actual pause lengths in the failing attempts.

RTL `capture_command_i2c` accepts 7-bit 0x2B. HI/LO receive the pointer big-endian.
A repeated START abandons any partial write, resets address bit count and releases
SDA; it preserves the pointer. Pointer 0x1200 is a non-command selection, so this
sequence does not submit a waveform request. Address+W is NACKed if mailbox pending;
address+R remains allowed. A busy-address NACK would normally be a transport error,
not the reported decoder exception.

On accepting address+R, the target snapshots `status_data` unless the pointer is
in the result block. At 0x1200 bytes are transmitted in ascending byte address,
LSB byte of each 32-bit word first. ACK_PREP drives ACK on the preceding falling
edge; ACK_HOLD releases it on the ninth falling edge. TX_PREP presents bit7 on the
next FPGA cycle while SCL is low. TX updates on falling edges, releases SDA after
bit0, MASTER_ACK samples the ninth rising edge, NEXT increments only after an ACK
and prepares the next byte. Final NACK leaves the pointer at 0x127F, releases SDA
and returns IDLE. STOP returns IDLE and clears write staging state. The pending
alias 0x1280 has special address+R pointer reset behavior but is not used by identify.

Three-stage SCL/SDA sampling and START/STOP detection operate in the nominal
12 MHz domain. A 20 us half-period provides about 240 FPGA clocks; the one-cycle
TX_PREP latency is not an off-by-one defect in the tested schedules. Snapshot load
occurs before address ACK completes. No byte shift, premature pointer advancement,
false STOP, or repeated-START defect was reproduced under the tested valid timing.

The runtime target times out after **120,000 FPGA cycles with no SCL transition,
START or STOP while non-IDLE** (about 10 ms). It then releases SDA and discards
transaction state. This is an inter-edge timeout, not a 10 ms whole-message limit.
The legacy 0x2A target has no such timeout. Thus RCAP success does not exclude
runtime-target timeout failure on the same wires. This host-pause constraint is
an integration limitation even though the transaction syntax is unambiguous.

Both targets share open-drain SDA through OR of their low-drive requests in
`runtime_capture_core`; the top level only drives zero or high impedance. The
unchanged constraints are `fpga/lifcl40/capture/capture.pdc`: L13 clock, F20 SCL,
E20 SDA, LVCMOS33, nominal 12 MHz. No address collision was reproduced with both
real I²C targets in the new testbench.

## Status source and reset ownership

`capture_command_mailbox` builds the 128-byte status combinationally:

| Word | Meaning |
| --- | --- |
| 0 | 0x34365452, byte order `52 54 36 34` = RT64 |
| 1 | Protocol version 1 |
| 2 | Command state |
| 3 | Pending flag |
| 4 | Transport diagnostic |
| 5 | Waveform reset epoch |
| 6 | Firmware ready |
| 7 | Command fault OR capture bus fault |
| 8–31 | Zero reserved words |

Global reset clears ready/pending/state/epoch/fault; it does not remove magic or
version. Runtime firmware sets mailbox offset0x10C to1 after successful startup
and writes success mailbox0x600D600D. The target's address-write readiness is
`!pending && !frame_valid`, not firmware-ready. Local waveform reset neither resets
the target nor erases the mailbox. All are wired to the same system clock/reset.
A CPU startup failure should yield a well-framed ready=0 or fault status, not erase
RT64. Physical power/reset/clock integrity and the actual running image remain
unverified. This investigation did not rerun the full CPU firmware simulation.

## Reproduction and tests

New `verification/status_framing/status_tb.sv` instantiates the **unchanged** runtime
I²C target, real command mailbox and legacy target on one wired-AND bus. It uses
83.334 ns FPGA period (12 MHz rounded to picosecond precision), 20 us SCL half
period, full pointer/repeated-START phases, correct ACK/NACK, two back-to-back
RCAP+128-byte-status identification sequences, and real mailbox MMIO READY write.
It checks the reset status and all RCAP bytes; Python validates every status byte
and passes results through the unchanged decoder. CPU is not instantiated;
legacy RCAP contents are supplied by the testbench.

Schedules: 0, 100 us, 9 ms low-SCL pause after read-address ACK; 1 ms pause before
byte32; and fault injection of 11 ms at each of those two read positions.
Normal inter-byte ACK phases are also present. These are controlled plausible
host stalls, not a recorded FTDI electrical waveform or exhaustive timing proof.

Confirmed results:

- Sub-timeout schedules: complete expected 128 bytes, RT64, version1, ready1,
  reserved words0; both consecutive reads agree exactly.
- 11 ms after read-address ACK: all128bytes FF, diagnostic2 (timeout), reproduces
  **the same `status framing` exception** on the unchanged RTL.
- 11 ms before byte32: valid RT64 prefix but trailing96bytes FF; decoder rejects
  **status version/reserved**, distinguishing a later integrity failure.
- Subsequent START permits another transaction; repeating the injected long pause
  repeats the failure. No claim of physical stuck-bus recovery follows.

Run offline from repository root:

```bash
.venv/bin/python -m pytest -q verification/status_framing/test_status.py
.venv/bin/python -m pytest -q verification/status_framing/test_diagnostics.py verification/transport/test_ft2232h.py verification/runtime_capture/test_capture_protocol.py verification/runtime_capture/test_evidence.py verification/runtime_capture/test_client.py verification/runtime/test_protocol.py
```

Icarus: six schedules PASS. Python: **150 PASS** (eight new diagnostic cases,
42 existing adapter cases, 100 existing host/protocol cases). Logs and synthetic
bus responses are in `reports/milestone6_4c2/`; they are not physical evidence.
The initial bench had a mixed net declaration syntax error (six setup errors);
`rtl-tests.log` is retained. The bench declaration was corrected, not production
RTL; `rtl-tests-02.log` records six PASS. The final bench additionally checks RCAP.

## Diagnostics added

`host/identification_diagnostics.py` wraps only the two allowed public identity
blocks. `Client.identify()` uses it without changing return types, public API,
read ordering, wire protocol or the underlying decoder. A failed decode remains
ValueError with the original reason and adds:

- Device and register, expected signature and expected length.
- Actual response length and first **at most 16** bytes in hexadecimal.
- All-zero/all-FF classification over the response.
- Known signatures and offsets within the first16 bytes (RT64, RCAP, RS64, RC64,
  CP63, RFC1, RFC2, OR64); no arbitrary memory dump.

Tests cover zeros, FF, wrong/shifted magic, short response, correct magic with bad
version, bounded disclosure and clearing Client.busy after failure. The adapter
still rejects short USB reads earlier as transport errors; it does not relax its
exact-length requirement. No automatic retry is added.

## Findings and decisions

**CONFIRMED:** the local candidate hash matches; normal modeled timing works;
a >10 ms read pause reproduces an identical framing exception; late pauses cause
a distinct reserved-field error; the RTL magic does not depend on firmware ready;
new diagnostics and offline regressions pass.

**LIKELY mechanism worth testing:** a host/USB stall crossing the runtime-only
10 ms watchdog. PyFtdi's synchronous ACK round trips provide a plausible pause
location. This is not established as the cause of the two physical failures.

**UNVERIFIED:** actual failed bytes, their length beyond adapter guarantees,
physical inter-edge timing, signal levels/rise times, loaded image identity,
physical reset/CPU status, or any wiring/sampling defect. Zero/misaligned bytes
or another signature would require a different investigation.

**RTL modification is not yet justified.** No production or runtime RTL was edited.
If a physical trace confirms excessive host gaps, evaluate a separately named
candidate with a larger documented timeout and corresponding interrupted-command
recovery tests. Do not remove the watchdog or silently replace the owner-programmed
image. A host scheduling mitigation would also need physical measurement.

## Exact next owner-supervised diagnostic (not run here)

With exclusive channel B ownership and an idle bus, use the same programmed image
and run one bounded identification attempt with the updated Python client:

```bash
.venv/bin/python -m host.ft2232h_transport --identify
```

Retain the complete enriched error/output and owner programming provenance. If
available, record SCL/SDA during that attempt to measure the gap after 0x57 ACK
and pauses during the read; do not infer timing from Python wall-clock alone.
This writes only selection pointers and reads identification blocks, never sends
OPEN/APPLY/CAPTURE/LOCK or programs the FPGA. Do not loop retries. Stop on NACK,
USB timeout, stuck lines or uncertain bus ownership; no automatic bus clear is
available. Return the bounded diagnostic before changing RTL or reprogramming.

## Final cross-check

Final Icarus run: six PASS in54.16s. Verilator 5.032 `--binary --timing`
compiled the same bench and all six schedules produced byte-identical DATA and
DIAGNOSTIC lines to Icarus. Compile output/warnings are preserved in
`verilator-build.log`; this is a timing-testbench compile, not production lint or
FPGA synthesis signoff. Verilator response logs are `verilator-GAP-WHERE.log`.
Reproduce compilation and a normal schedule with:

```bash
verilator --binary --timing -Wno-fatal --top-module status_tb --Mdir build/status_framing verification/status_framing/status_tb.sv fpga/lifcl40/runtime_config/capture_command_i2c.sv fpga/lifcl40/runtime_config/capture_command_mailbox.sv fpga/lifcl40/capture/capture_i2c.sv
build/status_framing/Vstatus_tb +GAP=0 +WHERE=0
```

Other GAP/WHERE pairs (nanoseconds/location): 100000/0,1000000/1,9000000/0,
11000000/0,11000000/1. Location0 is after read-address ACK; location1 is before
byte32. Compare DATA/DIAGNOSTIC lines against corresponding Icarus logs.

Final preservation audit: 521 of522 published files unchanged; only the
intentionally modified `host/runtime_capture_client.py` differs. All original RTL,
firmware, pin constraints, Python reference models and prior evidence are intact.
Bitstream hash unchanged; `git diff --check` passes. See `preservation.json`.
