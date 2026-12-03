# M6.4C.7 — Internal runtime I²C diagnostic variant

**DIAGNOSTIC BUILD — NOT PRODUCTION VERIFIED. Physical root cause unconfirmed.**

## Purpose and evidence

The owner reports successful programming of the original M6.4B.2 image, a valid
RCAP read through 0x2A, and repeated 128-byte FF responses from 0x2B:0x1200.
The saved C4/C5 results and latest C6 trace were inspected offline. The latest
exchange lasted 68.893458 ms; host timestamps do not measure electrical clock gaps.
No waveform commands have been reported. No hardware was accessed in this task.

The original runtime bitstream remains at `build/lifcl40/runtime_capture/runtime.bit`,
SHA256 `d6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa`.
The experimental output is isolated in `build/lifcl40/runtime_diagnostic/`.

## Architecture and preservation

`fpga/lifcl40/runtime_diagnostic/generate.py` creates three isolated source copies:
`diagnostic_command_i2c.sv`, `diagnostic_core.sv`, `diagnostic_top.sv`.
The original controller body is retained verbatim apart from its module/port
interface. An observation block reads its actual synchronized signals and states;
it never drives original controller registers. The core adds the read-only bank
and its address mux, and uses the separately rebuilt, byte-identical firmware ROM.
The top changes module names only. `i2c_diagnostic_bank.sv` stores the observations.

The following remain unchanged: production NCO/chirp/high-purity RTL, canonical
VexRiscv, all original firmware, runtime controller/mailbox/session, legacy capture
controller/store, runtime protocol codecs, board constraints, original bitstream,
physical evidence and B2 simulation evidence. The previously modified
`host/runtime_capture_client.py` belongs to C2 and is not changed here.

Both targets still share the wired open-drain SDA low OR. No pin, clock, command,
waveform, watchdog or I²C-speed change is introduced. Runtime timeout remains
120000 nominal 12 MHz cycles (10 ms). The extra monitor is synchronous to that
clock; it observes the controller's decisions, not analog SCL/SDA waveforms.

## Address allocation and binary contract

All pointers are still sent high byte first on I²C. Register integers below are
little-endian. The diagnostic bank exists only at **0x2A:0x1300–0x133F**.
The existing RFC1 data (0x0000–0x100F), CP63 (0x1100), RCAP (0x1180), and capture
metadata (0x1200–0x127F) are unchanged. 0x2B:0x1300 remains the unrelated runtime
result block; addresses are distinct targets. Unallocated legacy addresses are
not redefined anywhere outside this isolated variant.

| Offset | Width | Meaning |
| --- | --- | --- |
| 0x00 | 4 bytes | ASCII `ID27` |
| 0x04 | u16 | Diagnostic version 1 |
| 0x06 | u16 | Length 64 |
| 0x08 | u32 | Sticky event bits 0–9; others zero |
| 0x0C | u32 | Saturating count of clock cycles with one or more events |
| 0x10–0x23 | ten u16 | Saturating counters in event order below |
| 0x24 | u16 | Controller pointer sampled on most recent non-reset event |
| 0x26 | u8 | State before most recent non-reset event; high nibble zero |
| 0x27 | u8 | State before most recent watchdog; 15 if last fault was reset |
| 0x28 | u32 | Idle counter at watchdog; zero for reset; upper 15 bits zero |
| 0x2C–0x3F | 20 bytes | Reserved zero |

Counters saturate at 65535; event cycles saturate at 0xFFFFFFFF. No clear register
or new command exists. Configuration initializes the bank to zero; normal system
reset does not erase it. Read the entire 64-byte bank starting at 0x1300. The bank
tracks its live values while the legacy pointer is at the constant first byte,
then freezes as that pointer advances. It is coherent for the remaining bytes,
not a claim to have latched at START. A fresh read refreshes the snapshot. Two
matching complete reads are required by the diagnostic reader; a change is
reported as INCONSISTENT, never retried automatically. Matching reads establish
consistency, not physical provenance or the cause of an earlier error.

## Actual events and interpretation

| Bit/counter | Signal condition actually observed |
| --- | --- |
| 0 | Address byte accepted as 0x2B, respecting write-ready condition |
| 1 | Low pointer byte received in LO at its eighth rising clock |
| 2 | START detected while monitor still owns a previously accepted 0x2B transaction |
| 3 | 0x2B read address accepted |
| 4 | Status snapshot assignment branch taken at read-address acceptance |
| 5 | TX_PREP executes, presenting bit 7; once per byte, not once per transaction |
| 6 | TX final falling edge executes after eight data bits |
| 7 | Actual watchdog expiry branch taken |
| 8 | STOP detected while previously owned by 0x2B |
| 9 | Sampled rising assertion of the controller's system reset |

Branch priority matches the controller: reset, START, STOP, watchdog, ordinary
state machine. START ownership is retained across repeated START until another
address is decoded; bit 2 can indicate a restart/interruption as well as a normal
repeated START. Byte completion does not mean host acceptance, numerical
correctness or a successful USB delivery. Snapshot count does not prove that the
requested pointer was valid: unmapped pointers also select the status snapshot
but transmit zero. Last pointer is the pre-event pointer, not a dedicated copy of
the host request; a complete 128-byte status read leaves 0x127F.

The watchdog counter records any actual expiry of this controller, including an
incomplete address phase before target ownership is known. A watchdog increment
alone does not associate that timeout with the status transaction. A stored TX
state, read-accept/snapshot counts and before/after differences narrow that claim.
0x2A diagnostic reads themselves could encounter an address-phase timeout in the
other controller if the host pauses before address recognition. The reader's two
snapshots detect changes; event state must still be interpreted carefully.

State encodings: IDLE=0, ADDRESS=1, HI=2, LO=3, RX=4, ACK_PREP=5,
ACK_HOLD=6, TX=7, MASTER_ACK=8, NEXT=9, TX_PREP=10, WAIT_STOP=11.
15 is the monitor's reset/unavailable sentinel, never a controller state.
The monitor cannot reliably sample undefined pre-reset state at configuration;
therefore reset stores the sentinel and zero idle cycles, and preserves the last
non-reset event. It counts only reset assertions sampled by a running clock.
It cannot retain history through power cycle/reprogramming, detect a stopped
clock, or count short unsampled reset pulses. Local waveform reset is not system
reset. The unchanged board top normally asserts system reset only at startup;
reset injection in simulation does not establish a physical reset source.

## Offline verification

Evidence is under `reports/milestone6_4c7/`. The timing bench uses the actual
runtime mailbox, original legacy controller and an unmodified runtime target as
a cycle-by-cycle reference alongside the instrumented target. It checks SDA-low,
frame-valid, frame payload and transport diagnostic equality every clock. It
models nominal 25 kHz edges and explicit pauses; these are injected schedules,
not measured USB waveforms. The bench sets firmware-ready through mailbox MMIO;
it does not execute VexRiscv firmware. The full FPGA build includes the real CPU
and the unchanged runtime-capture firmware.

| Scenario | Expected status | Diagnostic distinction |
| --- | --- | --- |
| Normal 0x1200 read | Complete exact RT64 block; Python decoder PASS | 2 address accepts, 1 pointer, 1 owned START/read accept/snapshot, 128 byte starts/completions, 1 STOP |
| 11 ms pause after read ACK | 128 FF | Watchdog +1, reset unchanged, TX state 7, idle 119999; byte start 1, complete 0 |
| Reset after read ACK | 128 FF | Reset +1, watchdog unchanged, sentinel 15; byte start 1, complete 0 |
| Wrong pointer 0x1400 | 128 zero bytes | No watchdog/reset increment; final pointer 0x147F |
| One byte then interrupted for 11 ms | Incomplete read | Watchdog +1, two byte starts, one completion |
| Two complete back-to-back reads | Two exact RT64 blocks | Counts double, no watchdog increment |

Each scenario reads three complete diagnostic blocks (before, after, confirmation).
Both simulators must match every status and diagnostic byte; full status blocks
are compared with Python's exact expected block, not just magic. Bank unit tests
also exercise saturation boundaries, frozen snapshot versus refresh, sampled
reset edge counting/retention, and captured watchdog state.

An initial Icarus run exposed undefined startup-state observation in the monitor.
The initial progress log and explanation are retained in
`initial-monitor-failure.md`; the corrected explicit reset sentinel resolves it.
No original controller correction was made. This is not a hardware finding.

Fresh results: Icarus **6/6 PASS** (185.59 s); Verilator **6/6 PASS**, with all
returned bytes identical (`cross-results.json`). Both bank unit runs PASS
(`bank-tests.log`, 2 tests, 10.70 s). Final Python suite **200 PASS**, comprising
181 existing host/protocol/transport/diagnostic regressions and 19 new reader tests.
It includes decoding every saved ID27 frame from both simulators and exact status
block checks. No full 247-test DSP suite or CPU waveform simulation was rerun for
this observer-only change; their previous evidence is preserved, not reclassified
as new testing. Strict full-design Verilator lint passed without new waivers.
Testbench compilation warnings are retained separately from production lint.

Final preservation audit: 481 pinned source/build/evidence files unchanged,
including all three owner JSON files. Of 522 published inventory entries, 521
are unchanged; the sole difference is the pre-existing C2 client diagnostic edit.
New Python syntax checks and `git diff --check` PASS. No commit/push occurred.

## Read-only host tool

`scripts/read_internal_i2c_diagnostics.py` provides an offline decoder and explicit
owner-only reader. Import/help do not open USB. `--execute` uses OWNER_SERIAL channel B,
25 kHz, PyFtdi 0.57.2, only 0x2A, and two full `exchange(13 00,64)` reads with
repeated START/STOP. No 0x2B command, scan, recovery clocks, reconnect or retry is
sent. It reuses the bounded worker-process lifecycle, serialization and deadlines
from C1. The dedicated worker rejects further read pairs and all writes. Output
is reserved exclusively before opening hardware; existing files are not overwritten.

The JSON preserves both full responses, host durations, decoded counters and
PASS/INCONSISTENT/SHORT_READ/MALFORMED_RESPONSE/NACK/TIMEOUT/IO_ERROR/cleanup result.
Mock evidence is SIMULATED. A physical reader label alone is not acquisition
provenance. USB cleanup does not establish electrical idle. A timeout can kill
the worker without guaranteeing a STOP reached the pins.

## Resource and timing assessment

Before synthesis the bank estimate was approximately 500 flip-flops including
snapshots, modest increment/decode/mux logic, and no new block RAM. There are ten
16-bit counters, a 32-bit event-cycle counter, flags and last-event/fault fields;
constant snapshot bits can be optimized out. This is an estimate, not mapped LUT
attribution. Actual whole-design comparison follows.

BUILD_Fresh results: Icarus **6/6 PASS** (185.59 s); Verilator **6/6 PASS**, with all
returned bytes identical (`cross-results.json`). Both bank unit runs PASS
(`bank-tests.log`, 2 tests, 10.70 s). Final Python suite **200 PASS**, comprising
181 existing host/protocol/transport/diagnostic regressions and 19 new reader tests.
It includes decoding every saved ID27 frame from both simulators and exact status
block checks. No full 247-test DSP suite or CPU waveform simulation was rerun for
this observer-only change; their previous evidence is preserved, not reclassified
as new testing. Strict full-design Verilator lint passed without new waivers.
Testbench compilation warnings are retained separately from production lint.

Placement/routing changes can affect timing beyond the new monitor. Digital timing
closure does not qualify pull-ups, electrical noise, FTDI timing or the physical
root cause. No watchdog policy or output waveform behavior was changed.

## Reproduction (offline)

From repository root, with the established toolchain and baseline artifacts:

```sh
mkdir -p reports/milestone6_4c7
.venv/bin/python fpga/lifcl40/runtime_diagnostic/generate.py
.venv/bin/python -m pytest -q verification/internal_i2c/test_internal.py
.venv/bin/python verification/internal_i2c/run_cross.py
.venv/bin/python -m pytest -q verification/internal_i2c/test_bank.py verification/internal_i2c/test_reader.py
.venv/bin/python fpga/lifcl40/runtime_diagnostic/build.py
```

The build checks byte-identical regenerated firmware and original source/bitstream
preservation, strict lint, synthesis, routing, 12 MHz timing, unchanged board pads,
open-drain zero drive, disabled hard configuration I²C/I³C/SPI persistence, and
pack/unpack/repack equality. It never invokes a programming tool. Reports and
large intermediate outputs are local/ignored according to repository policy.

## Proposed owner-only physical procedure

Execute only after the offline acceptance results below are PASS and the owner
chooses to test this **experimental** image. These commands were not executed here.
Close other FTDI/JTAG/I²C applications. Do not run scans or waveform commands.
Keep the original image, physical evidence and its hash. Review the experimental
`audit.json` and confirm the exact experimental hash before programming.

```sh
sha256sum build/lifcl40/runtime_capture/runtime.bit
sha256sum build/lifcl40/runtime_diagnostic/diagnostic.bit
cat build/lifcl40/runtime_diagnostic/audit.json
```

Experimental image SHA256: `fe5b349d4776cb629e56105f4264b79b33eb84a7c3be66ef5bd585a2c33a84a5`.
All offline acceptance gates in this report have passed. Physical testing remains
pending; this is a proposed owner procedure, not a programming action by Codex.

Use the previously established owner-operated SRAM procedure, deliberately
substituting only this separate filename (no flash write):

```sh
sudo bash fpga/lifcl40/openfpgaloader_local.sh -b crosslinknx_evn --ftdi-serial OWNER_SERIAL --write-sram build/lifcl40/runtime_diagnostic/diagnostic.bit
```

Save the programmer output, exit status, loaded hash and LED observations. Stop
if programming fails or fault LEDs indicate an error. Let the programmer exit.
Choose fresh output names; never delete existing evidence to rerun an attempt.

1. Read the diagnostic bank before touching 0x2B:

```sh
.venv/bin/python scripts/read_internal_i2c_diagnostics.py --execute --output reports/milestone6_4c7/owner-diag-before-01.json
```

Require PASS with two identical ID27 blocks, reset count 1 and other counts zero.
Otherwise stop and preserve the result. Do not proceed on NACK, timeout, malformed
or inconsistent data. A nonzero initial count has no attribution to the next read.

2. Make exactly one status attempt using the existing C5 tool:

```sh
.venv/bin/python scripts/diagnose_runtime_i2c.py --execute --runtime-status --output reports/milestone6_4c7/owner-status-01.json
```

3. If this completed a full 128-byte response (PASS or FRAMING_ERROR) and cleanup
completed, take the separate after snapshot below. If it NACKed, timed out,
disconnected, returned a short read, or cleanup failed, stop instead: bus ownership
is uncertain and this procedure does not attempt recovery.

```sh
.venv/bin/python scripts/read_internal_i2c_diagnostics.py --execute --output reports/milestone6_4c7/owner-diag-after-01.json
```

Require two matching ID27 blocks. Preserve all JSON even on failure. Compare
before/after counters, state and pointer offline; do not loop or automatically
reprogram/clear the bus. A watchdog increase in TX with no reset increase supports
an actual internal timeout in this attempt; it still does not measure gap duration
at the pins or establish why that gap occurred. A reset increase is a sampled
internal reset event; sentinel fields do not reveal its electrical cause. If both
increase, counters establish occurrence but do not reconstruct full ordering.
If neither increases, inspect address/read/snapshot/byte progress and pointer;
no event is not proof of correct physical signaling. If after-read fails, this
mechanism has not recovered the observation and no root cause can be concluded.

## Conclusions and remaining limitations

**CONFIRMED offline:** added read-only addresses do not overlap the frozen map;
observer leaves tested controller behavior unchanged; injected timeout and reset
have distinguishable records despite identical FF responses; pointer errors and
partial progress are visible. The diagnostic build retains the original watchdog.

**LIKELY utility, not diagnosis:** before/after snapshots can distinguish those
internal mechanisms on a functioning 0x2A bus without an external analyzer.

**UNVERIFIED:** physical root cause, experimental hardware operation, real bus
idle/clock gaps, clock integrity, reset disturbances, and any effect of changed
placement on the symptom. The legacy target can itself remain SDA-low after an
interruption; no automatic recovery is introduced. No permanent production RTL
fix is justified by these offline results. Physical runtime waveform verification
remains pending; this is a narrow status diagnostic, not M6.4C completion.

Publication note: owner USB serial and workstation path replaced with placeholders; original report retained locally.
