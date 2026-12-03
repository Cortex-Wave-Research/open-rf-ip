# M6.4C.3 — Dual-I²C NACK and recovery investigation

**OFFLINE INVESTIGATION. PHYSICAL ROOT CAUSE REMAINS UNVERIFIED.**

## Observations and scope

Owner reports SRAM programming of the M6.4B.2 candidate, two earlier RT64 framing
failures and a subsequent `NackError: NACK from slave` during
`read(0x2a,0x1180,16)`. No raw SCL/SDA trace or failed ACK phase is available.
The local candidate file still hashes to
`d6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa`.
This does not independently authenticate the loaded image or programming event.

This task adds only offline test files and this report/memory entry. No runtime,
legacy, production RTL, firmware, adapter, constraints or bitstream was changed.
No USB/FTDI opening, physical transaction, programming, driver change, commit or
push occurred. Existing C.1/C.2 and visualization changes were preserved.

## Shared-bus implementation

`runtime_capture_core` ORs `cmd_low` and `legacy_low`; the top level drives SDA
zero when either is asserted, otherwise high impedance. The testbench models the
same wired-AND with a master low-drive input and ideal pull-up. This is not a
multi-master arbitration system: each target is responsible for releasing SDA
when it is not selected.

Both targets synchronize the same SCL/SDA into the same nominal12MHz clock.
A detected START has priority over ordinary state-machine operation, releases
SDA and begins address reception. A detected STOP releases SDA and enters IDLE.
The legacy target recognizes only7-bit0x2A; the command target only0x2B. Correct
address bytes are54/55 and56/57 respectively. ACK_PREP drives low on a falling
edge; ACK_HOLD releases after the ACK clock. Reads drive MSB first, advance the
byte pointer after master ACK, and release after final NACK. Address recognition
is correct in the tested schedules; neither target owns the other's normal reads.

**A host attempt to generate START/STOP is not necessarily a physical START/STOP.**
Both require an SDA transition while SCL is high. If a target is holding a zero
read bit, the master releasing SDA cannot raise the line. An attempted new START
can be invisible to both receivers. The old target then clocks out its old data
while the host believes it is transmitting a fresh address. This is an interrupted
transaction hazard, not a simultaneous valid selection of two slave addresses.

A low old data bit in the master's ACK sampling slot can masquerade as an ACK;
it does not prove that the intended target recognized the new address. A later
pointer byte may then be NACKed. The physical exception identifies the overall
exchange, not which of addressW/pointer-high/pointer-low/addressR was NACKed.

## Timing and reset assessment

The runtime target's 120000-clock inactivity watchdog (~10ms at nominal12MHz)
releases SDA and returns IDLE if no sampled SCL edge/START/STOP occurs in an active
transaction. It is not a total-message deadline. A normal128-byte status read
lasts much longer than10ms and is valid if edges continue. The legacy target has
no inactivity watchdog; it can retain its current low data bit indefinitely
while clocks stop. Both targets can also stop responding during asserted reset.

Installed PyFtdi0.57.2 uses a repeated-START exchange, per-write-byte USB ACK
round trips and buffered/chunked read commands. It attempts STOP in the error
path. Neither an attempted STOP nor controller close proves that SDA rose.
`set_retry_count(1)` prevents blind replay. The adapter's process timeout closes
its worker, not FPGA transaction state. Reopening does not reset either target.
No actual USB latency, rise time, voltage or clock waveform was measured here.

Important limit on the causal hypothesis: with a running FPGA clock and a quiet
bus, a runtime-only stale low drive should disappear after its watchdog. It cannot
by itself explain an arbitrarily persistent later0x2A NACK. A legacy interruption,
continued edges, absent clock/reset/power, electrical problem, unexpected image,
or a different host timing event would require additional evidence. The earlier
framing error is not proof that the legacy target was subsequently interrupted.

A genuine observable START resynchronizes both target state machines; a genuine
STOP returns both to IDLE. A nominal STOP/START sequence against a held-low bus
may fail, or may accidentally clock to a released data bit and then succeed. Such
data-dependent success is not a qualified recovery algorithm.

Both targets receive the global system reset. The top-level startup reset counter
initializes on FPGA configuration and asserts reset for the first clock cycles.
Successful SRAM reconfiguration of the same candidate should therefore initialize
both target states (and CPU, session, capture, locks and waveform). This is a
source-level expectation, not a performed hardware recovery test. A power cycle
removes SRAM configuration; any subsequent flash boot may load a different image.
A power cycle alone must not be described as restoring this candidate. Local
waveform reset does not reset the I²C targets and is not bus recovery.

## Offline test construction

New files:

- `verification/dual_i2c/dual_tb.sv`
- `verification/dual_i2c/test_dual.py`

The bench uses unchanged legacy/runtime targets and real command mailbox, an
ideal shared open-drain bus,83.334ns FPGA period and20us SCL half-period (25kHz
within clocked bytes). RCAP data is a fixture; firmware READY is set through
mailbox MMIO by the bench, not by CPU execution. Every successful identification
checks all16 RCAP bytes or all128 status bytes against the expected snapshot.
It checks that the other target is not driving at the sampled byte boundaries.
All cases finish with deliberate global reset and full verification of both
identifications. No nine-clock bus-clear routine is used.

The probes stop transmitting pointer bytes at the first NACK, like a host that
aborts exchange. They log actual START detections in both controllers, the ACK
for each byte and which controller is pulling low. These are synthetic test
observations, not captured physical measurements.

Reproduce from repository root:

```bash
.venv/bin/python -m pytest -q verification/dual_i2c/test_dual.py
```

The report's final result table below identifies the concrete interruptions;
this is not exhaustive coverage of every bit phase or analog timing condition.

## Classification and proposed action

**CONFIRMED (offline):** normal address separation; held-zero read bits can hide a
new START; the old target can supply a false address ACK; global reset recovers
both targets in the tested interruptions. The watchdog asymmetry is real. C.2's
runtime timeout-to-FF framing mechanism remains an independent demonstrated
failure mechanism, not a diagnosis of the new physical NACK.

**LIKELY / plausible avenues:** an interrupted transaction with SDA not released,
or a host pause crossing the command watchdog. Neither is assigned as the
physical root cause. The reported generic NACK cannot distinguish these from a
missing or unresponsive device.

**UNVERIFIED:** physical idle line levels, exact ACK phase, actual FPGA clock/reset,
USB pause durations, selected running image, power integrity, line rise time,
and whether either target was holding SDA during the owner's attempt.

No RTL correction is warranted from the current physical evidence. A legacy
watchdog could be considered separately, but would change legacy long-pause
behavior and needs an explicit compatibility contract and qualification. A runtime
watchdog adjustment would require separate bounded-interruption tests. Neither
patch is implemented or silently integrated into the programmed candidate.

## Conservative owner-supervised recovery and next diagnostic

1. Stop repeated identification attempts; preserve the complete traceback, image
   hash/programming record and any available line capture. Ensure one host process
   owns channel B. No automatic waveform-command retry or session replacement.
2. Before another transaction, the owner should inspect SCL/SDA using appropriate
   instrumentation without changing wiring or jumpers. Record whether both lines
   are high and whether the bus remains quiet. A high level is not proof of correct
   firmware, but a held-low line is a stop condition. Do not force SCL or SDA high.
3. If both lines are idle and the running candidate is known, perform **one**
   owner-supervised identification with a logic-analyzer trace if available:

   ```bash
   .venv/bin/python -m host.ft2232h_transport --identify
   ```

   Capture54 ACK,11 ACK,80 ACK,repeatedSTART,55 ACK,16bytes and finalNACK/STOP;
   if that succeeds, capture56/12/00/57 and128bytes. Identify the exact failed ACK,
   SDA transition at START/STOP and any inter-edge pause. Save the enriched
   decoder error if status decoding is reached. This is the existing selection-
   pointer/read command, not waveform configuration. Do not execute it against
   a known stuck bus. The command was not run by the agent.
4. If the bus is stuck, do not attempt automatic dummy transfers or nine clocks.
   The adapter has no electrically qualified bus-clear implementation. For a
   separately authorized owner recovery, use the existing manual programming
   procedure to reload the **same hash-verified SRAM candidate**, then establish
   clock/power and idle lines before one further identification. This invalidates
   all previous sessions, pending commands, locks and provisional captures. Preserve
   pre-reset evidence first. No programming command is issued by this report.
5. A board power cycle is a separate owner action, not an automatic fix. Record
   it and verify/reload the candidate because SRAM content is lost and flash boot
   identity may differ. If either line remains held low after known reinitialization,
   stop for electrical/board/host-ownership diagnosis. No FTDI driver, EEPROM,
   permissions or pin-constraint workaround is recommended.

The exact next physical step is **idle-line observation and ACK-phase recording**,
not another blind retry. Physical recovery and runtime verification remain pending.

## Final Icarus results

**17 scenarios PASS**,141.99s, `reports/milestone6_4c3/tests-final.log`.
Here PASS means the stated behavior and post-reset recovery were verified; it does
not mean every deliberately interrupted exchange succeeded.

| Case | Stimulus | Observed outcome before reference reset |
| --- | --- | --- |
| 0 | Complete2A,2B,2A,2B reads | All exact, no NACK, other target released |
| 1 | Abandon2B after read-address ACK, immediately select2A | Neither sees START; old2B data falsely ACKs54, pointer11 NACK |
| 2 | Same2B interruption,11ms quiet pause | Watchdog releases; both full identifications succeed |
| 3 | Abandon2A after read-address ACK,20ms pause, select2A | Legacy remains low; hidden START, false54 ACK, pointer11 NACK |
| 4 | Abandon2B, attempt STOP, then select2A | STOP attempt leaves SDA low; subsequent extra edges permit real START; exact RCAP |
| 5 | Abandon2A, attempt STOP, then select2A | Same data-dependent recovery as case4; not a universal STOP recovery guarantee |
| 6 | Global FPGA reset during incomplete2B read | Both full identifications succeed |
| 7 | Global FPGA reset during incomplete2A read | Both full identifications succeed |
| 8 | Repeated START after2B address and first pointer byte | Both identifications succeed; incomplete pointer is superseded |
| 9 | Unexpected STOP after2A first pointer byte | Both identifications succeed |
| 10 |20ms idle with both targets released | Both identifications succeed |
| 11 | One2B byte, correct final NACK, new START without STOP | Both identifications succeed |
| 12 | One2B byte, master ACK then abandon | Hidden START, old2B false54 ACK, pointer11 NACK |
| 13 | One2A byte, master ACK then abandon | Hidden START, old2A false54 ACK, pointer11 NACK |
| 14 |2B write-address ACK,11ms pause, select2A | Watchdog releases and RCAP succeeds |
| 15 |2B ACKed byte, hold SCL high11ms | Watchdog releases; both identifications succeed |
| 16 | Reproduce C.2: pause11ms, read128FF, STOP, quiet20ms | Next2A and2B identifications succeed; watchdog failure alone does not leave lasting2A NACK |

Every row additionally passes a common global-reset and full2A+2B check. Cases
1/3/12/13 provide explicit source-of-ACK assertions in the Python trace validator;
cases4/5/14 check all RCAP bytes. All17 saved final traces passed that validator.
The failure probes identify NACK, not corrupted accepted RCAP data, for the four
hidden-START schedules. Other interruption phases or response bytes could differ.

Initial exploration:16 cases PASS114.51s with address-only probe, logs retained
under `initial/` and `tests-initial.log`. Final probes include pointer bytes and
new case16. No failing simulation run occurred. The final pytest driver includes
the strengthened trace-classification assertions; they were also executed against
all17 freshly saved final traces after the simulation run.

Host/protocol/diagnostic regressions: **150 PASS5.62s**, `python-tests.log`.
No CPU waveform simulation, synthesis, place/route or FPGA timing rebuild was
needed or claimed. C.2 prior results remain historical; their logs were not altered.

## Cross-verification and preservation

Verilator5.032 compiled the bench with `--binary --timing -Wno-fatal`; all16
cases0–15 PASS and their probe, actual-START, STOP-attempt and recovery lines
match Icarus exactly. See `cross-simulator.json`, `verilator-00.log` through
`verilator-15.log` and `compile-verilator.log`. Case16 was added after this compile
began and is explicitly **Icarus-only**, not claimed cross-verified. Compilation
warnings are preserved; this is a simulation bench build, not strict production
lint signoff. No simulator failure occurred. The compile took280.719s.

For future cross-verification of the current bench, compile with:

```bash
verilator --binary --timing -Wno-fatal --top-module dual_tb --Mdir build/dual_i2c verification/dual_i2c/dual_tb.sv fpga/lifcl40/runtime_config/capture_command_i2c.sv fpga/lifcl40/runtime_config/capture_command_mailbox.sv fpga/lifcl40/capture/capture_i2c.sv
build/dual_i2c/Vdual_tb +CASE=1
```

Select cases0–16 with `+CASE=N`. The final source includes case16. The stimulus
uses legal I²C phases and controlled interruptions, not a byte-for-byte MPSSE
emulator or analog/electrical FTDI model.

Published inventory audit:521 files unchanged; the sole pre-existing difference
is C.2's Client diagnostic wrapper, not a C.3 edit. Candidate bitstream hash matches
and `git diff --check` passes. `preservation.json` records this audit. Reports and
memory remain local under existing ignore rules; no Git staging or publication.
