# M6.4C.9 — Experimental runtime I²C watchdog correction

**EXPERIMENTAL WATCHDOG BUILD — NOT PRODUCTION VERIFIED. Physical retest pending.**

## Physical evidence and conclusion

The owner reports successfully loading the C7 diagnostic image. The three original
C8 JSON files remain under `reports/milestone6_4c7/`:
`owner-diag-before-01.json`, `owner-status-01.json`, `owner-diag-after-01.json`.
Their raw bytes were decoded offline again; both complete reads within each ID27
snapshot match exactly, and decoded fields match the recorded fields. Status is
128 FF bytes, FRAMING_ERROR, 69.666181 ms measured complete host exchange duration.

| Observation | Before | After |
| --- | ---: | ---: |
| Accepted 0x2B addresses | 0 | 2 |
| Complete pointer | 0 | 1 |
| Owned/repeated START | 0 | 1 |
| Read address accepted | 0 | 1 |
| Status snapshot loaded | 0 | 1 |
| Bytes started | 0 | 1 |
| Bytes completed | 0 | 0 |
| Watchdog expiry | 0 | 1 |
| Sampled system reset | 1 | 1 |
| Last fault state | reset sentinel 15 | TX 7 |
| Last fault idle cycles | 0 | 119999 |

**CONFIRMED by the saved internal diagnostic evidence, with owner acquisition
provenance:** the runtime target accepted the read and started transmitting, then
its watchdog expired in TX before completing byte 0. No additional sampled system
reset occurred. This supersedes C7's previously unconfirmed watchdog hypothesis
for this particular physical attempt. The original JSON's historical
`physical_root_cause: UNDETERMINED` field is preserved rather than rewritten.

**UNVERIFIED:** physical origin of the inactivity, actual SCL/SDA gap duration,
electrical waveform, oscillator accuracy and whether USB scheduling was responsible.
No external analyzer or pin timing measurement exists. A sampled-reset count does
not exclude unsampled pulses, stopped clocks or power/configuration events that
would erase the observer itself. Programmed-image identity remains owner provenance.

Earlier C4 RCAP PASS (23.915571 ms), C5 FF (69.171136 ms), and C6 FF trace
(68.893458 ms) were reviewed and preserved. They support repeatability of symptoms,
not separate internal-watchdog diagnoses. C8 supplies the missing internal evidence.
The canonical B2 image SHA256 is
`d6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa`;
the C7 image SHA256 is
`fe5b349d4776cb629e56105f4264b79b33eb84a7c3be66ef5bd585a2c33a84a5`.

## Current watchdog analysis

Original `capture_command_i2c.sv` and its C7 observation copy declare a 17-bit
`idle_count`. Each active 12 MHz clock resets the counter on synchronized SCL
rise/fall, detected START/STOP, or IDLE; otherwise it increments. SDA changes
while SCL is low are not independent watchdog activity. Reset clears counter,
state and output. START and STOP take priority over expiry. The expiry branch
checks the **previous** count against `17'(TIMEOUT_CYCLES-1)` while non-IDLE.
An ordinary SCL edge coincident with that terminal value does not cancel expiry;
this boundary priority is explicitly preserved and tested in this experiment.

At N=120000 the nominal quiet interval is about 10 ms. At expiry diagnostic=2,
writing=0, state=IDLE, SDA is released, count resets. The in-progress frame is not
published; old staging/snapshot/pointer contents may remain but a new START
reinitializes reception. Status reads retain the transport diagnostic until the
existing protocol clears/replaces it. Releasing SDA cannot undo already missed
bits: a master continuing to clock a released bus can read FF through the end.

Changing only N to 1200000 would be incorrect: the 17-bit cast maps 1199999 to
20351, yielding approximately 1.696 ms. Both counter and comparison must widen.
The legacy 0x2A controller has no watchdog and is unchanged. Its START/STOP
recovery still requires actual visible transitions; a target holding SDA low can
hide an attempted START. This patch is not a general stuck-bus remedy.

## Policy alternatives and selection

| Policy | Correctness and recovery | Cost/risk |
| --- | --- | --- |
| A: longer hard-coded fixed limit | Can accommodate observed pauses if arithmetic is widened; abandoned bus releases later | Small, but hard-coded widths invite recurrence of truncation when tuned |
| B: bounded parameter with derived width | Same recovery policy, explicit legal range, representable terminal value for every supported N | Small counter/comparator increase; preserves state machine semantics |
| C: distinct receive/transmit limits | Could retain fast partial-write recovery while tolerating read pauses | Extra phase policy and terminal selection; write ACK phases also cross USB scheduling, so 10 ms RX may remain unsuitable |
| D: protocol-aware activity/ownership policy | Could distinguish waiting for host ACK/data clocks and bound abandoned transfers separately | More states/timers/verification; inactivity alone cannot identify intent. Disabling TX timeout would risk indefinite SDA ownership |

Selected **B**, retaining a uniform finite timeout for all existing non-IDLE
states, with **100 nominal ms** as an isolated experimental default. It tolerates
the requested 11/20/50 ms test pauses and gives 2× margin over the largest directed
accepted pause. It exceeds the whole ~69.7 ms saved host exchange, but that is not
a measured gap or a guarantee about future scheduling. The choice is a test point
for an owner retest, not a production timeout specification. Production selection
requires more transport latency/recovery qualification; 100 ms can still expire.

Parameter is a signed 32-bit integer N, explicitly supported only in 1..12000000
clocks (up to one nominal second). Width=max(1,$clog2(N)); terminal=N−1 is explicitly
cast to that proven sufficient width. A constant generate guard rejects zero,
negative and out-of-range values. For default N=1200000, width=21, terminal=1199999.
Tiny legal values are useful arithmetic tests, not usable 25 kHz bus settings.
The FPGA timeout requires a running clock. This is a bounded **inactivity** timer,
not an absolute transaction deadline; continuing edges can extend a transaction.
No automatic retry, unbounded software polling or disabled timeout is introduced.

## Capture lease and host interaction

The unchanged 0x2A data path and capture_session lease run independently.
The lease remains 720000000 clocks (60 nominal seconds), with no I²C renewal.
100 ms inactivity recovery is 1/600 of the lease; even the supported 1-second
parameter ceiling is below it. A bus timeout does not release a capture lock,
reset the CPU, clear the session, apply a command or stop the waveform. Lease
expiry still revokes its ticket; exact-ticket RELEASE is required to validate a
download. A longer bus timeout is not permission to accept stale/partial data.

The physical adapter remains 25 kHz, default operation deadline 5 s/open 10 s;
the existing client has bounded operations and its own deadline. Deadlines are
not lease renewal or command cancellation. Partial command reception is dropped
on timeout, but a command already published before host failure must be reconciled
without blind replay. Physical capture/downloads and their duration relative to
the lease are outside this experiment. No host USB latency setting was changed.

## Isolated implementation and exact diff

New files under `fpga/lifcl40/runtime_watchdog/`:
`generate.py`, `build.py`, `watchdog_command_i2c.sv`,
`watchdog_diagnostic_bank.sv`, `watchdog_core.sv`, `watchdog_top.sv`, `README.md`.
`generate.py` reads C7 sources and writes only this new directory; it never runs
the C7 generator or rewrites C7 files. Full unified RTL diff is retained in
[milestone6_4c9/experimental-rtl.diff](milestone6_4c9/experimental-rtl.diff).

Functional controller changes are limited to default timeout, derived counter
width/limit, constant parameter guard and observation zero-extension. No new
state, altered START/STOP/ACK behavior or priority change. The waveform/CSR/CPU,
mailbox, capture logic and firmware are reused unchanged. The core changes module
names and the separate firmware-ROM path; ROM bytes must equal B2 exactly.
No address, pin, clock or runtime command/capture ABI changes.

### ID27 diagnostics

Retained 0x2A:0x1300–0x133F, magic ID27, length64, all offsets and counter meanings.
Diagnostic version changes **1→2** at offset4, so the existing u32 last-fault idle
field at offset0x28 can expose all32 bits instead of reserving its upper15 bits.
This explicit diagnostic-format refinement avoids truncating the new terminal
value. Command/status/capture protocol versions are untouched. Other reserved
bytes remain zero. For this build only21 counter bits can be active; upper bits
are zero-extended. Sampled reset still uses state15 and idle0; bank survives
system reset but not power loss/reprogramming. Counters remain saturating16-bit.

New `scripts/read_watchdog_diagnostics.py` accepts versions1/2, preserves old
version-1 reserved-bit validation, and reports the decoded version. Original C7
reader/source/evidence remain unchanged and intentionally reject version2.
The new tool retains bounded explicit opening, exact0x2A pointer/read length,
two consistency reads, no retry/writes/scans/bus-clear, exclusive output creation
and clean-close/error reporting. It does not open hardware on import or --help.

## Offline verification results

Eleven directed schedules ran at nominal12MHz FPGA timing and25kHz SCL, using
actual unchanged legacy target and mailbox plus the experimental runtime target
and diagnostic bank. Every schedule includes RCAP reads and three full64-byte
ID27 reads (before, after, confirmation). Full128-byte status blocks are compared
against the exact Python expected RT64 block and decoded with the existing
runtime decoder. Pauses are injected schedules, not claimed USB measurements.

| Case | Stimulus | Expected result |
| --- | --- | --- |
| 0 | Normal status read | Complete exact RT64, watchdog0 |
| 1 | 1 ms pause at each16-byte boundary | Complete exact RT64, watchdog0 |
| 2 | 11 ms after read-address ACK | Complete exact RT64, watchdog0 |
| 3 | 20 ms after read-address ACK | Complete exact RT64, watchdog0 |
| 4 | 50 ms after read-address ACK | Complete exact RT64, watchdog0 |
| 5 | 110 ms abandoned TX, then fresh read | First128FF; watchdog1/TX7/1199999; next complete RT64 with transport diagnostic2 |
| 6 | Repeated START interrupts partial pointer | Fresh status exact, owned-START count2 |
| 7 | Visible STOP interrupts partial pointer | Fresh status exact, STOP count2 |
| 8 | Back-to-back full status reads | Two exact RT64 blocks,256 bytes completed |
| 9 | Alternating0x2A/0x2B reads | RCAP and two RT64 blocks exact |
| 10 | Partial command byte then110ms silence | No frame publication/mailbox pending; watchdog1/RX4/1199999; subsequent status exact |

**Icarus11/11 PASS; Verilator11/11 PASS. All status/ID27/RCAP result lines identical**
across both simulators; see `cross-results.json`. This includes the widened idle
field value1199999 through real0x2A readback. Watchdog and reset counters match
exact expected values, including unchanged sampled-reset count1 in timeout cases.
The benches use MMIO to mark firmware-ready; they do not execute VexRiscv firmware.
The complete synthesized design does contain the original CPU/firmware.

Additional parameter tests: **6 pytest cases PASS** (24.14s): ten parameter probes
on each simulator at1,2,3,7,8,17,131072,131073,1200000,12000000; widths, terminal
representation, expiry/recovery and unchanged terminal-edge priority checked.
Small values count naturally; larger values seed the counter near its boundary.
The100ms default also has real-time110ms abandonment tests above. Four invalid
signed integer values −1,0,12000001,2147483647 reject in Icarus at time zero.
No claim that all12million legal values were individually simulated.

Fresh Python regression: **220 PASS** (13.30s):200 previous host/protocol/transport/
diagnostic checks and20 new version2 reader/evidence tests. Includes mock-only
single read-pair enforcement, framing, reserved fields, cleanup, NACK/timeouts,
no implicit access, old/new version compatibility, all saved simulated frames,
and decoding original C8 physical records. No mock data is labeled physical.

Parameter-bench development failures are preserved: initial Icarus delta-cycle
observation and Verilator cross-instance enum assignment; second attempt was
rejected by Icarus enum assignment; third exposed a Verilator bench multi-driver
SDA override problem. Final bench enters ADDRESS through actual synchronized
START and no longer writes target SDA; larger-count seeding remains explicit.
All final checks pass without changing experimental RTL to accommodate the bench.
Logs are in `parameter-initial/`, `parameter-second/`, `parameter-third/` and the
final `parameter-tests-fourth.log`. Initial failures are not counted as passes.

No new full247-test DSP suite, CPU firmware waveform campaign, formal proof or
physical transport test is claimed. Their prior evidence/source bytes remain
preserved. Full-design strict lint and FPGA implementation results follow.

## FPGA implementation and preservation

**PASS:** strict full-design Verilator --Wall (existing canonical CPU waivers only),
Yosys synth_nexus/check, nextpnr-nexus placement/routing/timing, Project Oxide
pack/unpack/repack equality, pin/open-drain/hard-interface persistence audit.
Target LIFCL-40-9BG400C, nominal12MHz, unchanged capture.pdc. Source hash and
byte-identical rebuilt firmware checks PASS. Audit: `milestone6_4c9/build-audit.json`.

| Metric | B2 original | C7 diagnostic | C9 watchdog | C9−C7 |
| --- | ---: | ---: | ---: | ---: |
| OXIDE_COMB cells | 13,370 | 14,014 | 13,994 | −20 |
| Flip-flops | 6,674 | 7,163 | 7,175 | +12 |
| EBRs | 4 | 4 | 4 | 0 |
| RAMW | 160 | 160 | 160 | 0 |
| Estimated Fmax MHz | 83.724 | 83.022 | 81.573 | −1.449 |
| Setup margin at12MHz ns | +71.389 | +71.288 | +71.074 | −0.214 |

The12FF increase is4 counter bits plus4 fault-idle and4 snapshot bits. Retained
mapped names attribute496FF to the monitor (C7:488) and2121FF to commands
(C7:2117). The decrease in combinational count reflects whole-design synthesis
optimization, not a claim that widening a counter intrinsically saves gates.
No extra EBR, DSP, PLL or clock domain. Pins remain L13/F20/E20/E17/F13 LVCMOS33.
CPU firmware rebuild remains3404 code bytes/4096-byte ROM and is byte-identical.
Timing is an offline database estimate, not measured physical performance.

All524 pinned original source/build/evidence files remain hash-identical,
including both protected bitstreams, C7 source and all owner JSON. Published
inventory remains521 unchanged of522, with only the pre-existing C2 client edit.
New Python syntax and git diff --check PASS. No prior evidence was rewritten.

## Reproduction

From repository root with the established local toolchain and original artifacts:

```sh
mkdir -p reports/milestone6_4c9
.venv/bin/python fpga/lifcl40/runtime_watchdog/generate.py
.venv/bin/python verification/watchdog/run.py --sim icarus
.venv/bin/python verification/watchdog/run.py --sim verilator
.venv/bin/python -m pytest -q verification/watchdog/test_parameters.py verification/watchdog/test_watchdog_reader.py
.venv/bin/python fpga/lifcl40/runtime_watchdog/build.py
```

No tool in that sequence accesses hardware. The build independently regenerates
firmware into its own directory, runs strict lint/synthesis/route/12MHz timing,
packs/unpacks/repacks, audits pins/open-drain/hard-interface persistence and hashes.
Large generated intermediates and reports remain local under repository policy.

## Exact proposed owner-supervised physical retest

Only after all offline gates are PASS and the owner chooses to test the candidate.
No command in this section was executed here. Use the existing board wiring,
pins, JP2/JP1 settings and normal clock; do not change jumpers or drivers. Close
other FTDI/JTAG/I²C applications. Do not scan, clear the bus or send waveform commands.

1. Verify both original hashes above and the new candidate hash below:

```sh
sha256sum build/lifcl40/runtime_capture/runtime.bit
sha256sum build/lifcl40/runtime_diagnostic/diagnostic.bit
sha256sum build/lifcl40/runtime_watchdog/watchdog.bit
cat build/lifcl40/runtime_watchdog/audit.json
```

Expected new SHA256: `21ce404b8ce75096c0c52afe2aab4396a2250641d1de2795e06c6cf86cbc933e`.
All offline gates above passed. The image is still experimental and has not been
physically tested. Its hash does not independently authenticate what is loaded.

2. Owner deliberately programs **only temporary SRAM**, exactly once:

```sh
sudo bash fpga/lifcl40/openfpgaloader_local.sh -b crosslinknx_evn --ftdi-serial OWNER_SERIAL --write-sram build/lifcl40/runtime_watchdog/watchdog.bit
```

Save programmer output, exit status, loaded hash and LED observations. Stop on
programming error or fault indication; let the programmer exit before readback.
Use fresh JSON paths. Never delete previous evidence to repeat a command.

3. Initial diagnostic snapshot, two consistency reads in one explicit invocation:

```sh
.venv/bin/python scripts/read_watchdog_diagnostics.py --execute --output reports/milestone6_4c9/owner-diag-before-01.json
```

Require PASS, identical full frames, **diagnostic_version2**, watchdog0,
sampled_reset1, other event counters0. Version1 indicates the older diagnostic
format and is not acceptable for this candidate even though the reader can decode it.
Stop on NACK, timeout, malformed data, cleanup error or inconsistent snapshots.

4. One0x2B status transaction; no capability preflight or waveform commands:

```sh
.venv/bin/python scripts/diagnose_runtime_i2c.py --execute --runtime-status --output reports/milestone6_4c9/owner-status-01.json
```

Require128bytes, RT64, decoder PASS, ready1/fault0/pending0 and successful cleanup.
Stop on any failure, including malformed status framing: preserve the JSON and
do not retry or continue further transactions without owner review. Host duration
is recorded but does not measure individual electrical gaps.

5. Only after the successful status response, final diagnostic snapshot:

```sh
.venv/bin/python scripts/read_watchdog_diagnostics.py --execute --output reports/milestone6_4c9/owner-diag-after-01.json
```

Require two matching version2 frames. Expected totals: address2, pointer1,
ownedSTART1, read1, snapshot1, byte starts128/completions128, STOP1,
watchdog0, sampled reset1. Compare raw and decoded before/after records offline.
Do not send OPEN/APPLY/START/CAPTURE/LOCK/RELEASE or any waveform command.
Any NACK/timeout/malformed diagnostic/inconsistent pair ends this experiment.

## Remaining risks and scope

The100ms value may still be too short for some host/USB pauses; larger values
increase stale-SDA ownership and partial-command recovery latency. A shared bus
can still be stuck by the watchdog-free legacy controller, and the FPGA clock
must run for watchdog recovery. START/STOP and terminal-edge priority are preserved,
not redesigned. Longer inactivity tolerance does not provide an absolute hardware
transaction deadline or guarantee capture completion within a lock lease.

ID27 version2 requires the new reader, while both older images/evidence remain
intact. Re-placement changes timing; offline closure does not establish physical
operation or electrical compatibility. The correction addresses a **physically
observed internal timeout mechanism**, not a proven USB/electrical root cause.
No production timeout policy is frozen and no waveform or analog/RF verification
is claimed. Stop after this offline preparation; physical retest remains owner work.

Publication note: owner USB serial and workstation path replaced with placeholders; original report retained locally.
