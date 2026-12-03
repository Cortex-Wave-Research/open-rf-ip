# M6.4C.6 — Runtime I²C timing compatibility

**OFFLINE INVESTIGATION COMPLETE. PHYSICAL ROOT CAUSE UNCONFIRMED.**

## Physical observations and strongest current hypothesis

Two original owner result files were read offline and preserved:

| Test | Selection | Saved result | Host exchange duration |
| --- | --- | --- | --- |
| A |0x2A:0x1180,16bytes | RCAP/version1/1024/128, PASS |23.915571ms |
| B |0x2B:0x1200,128bytes |128FF, FRAMING_ERROR |69.171136ms |

A SHA256: `13f4a8647e641768db79308b817ba05b72ea664c75ada678dc5fea822c97ca2a`.
B SHA256: `64338875384bcc192aa249ed81dd3df933619b33a6f251972ed738efc315fec7`.
Programming, power cycle and physical provenance are owner-reported. No physical
waveform commands have been reported. The on-disk candidate still hashes to
`d6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa`.

**Most directly supported hypothesis:** the runtime target stopped driving after
its read-address ACK and before the first sampled data bit. Its inactivity watchdog
is a plausible mechanism, reproduced with the exact128FF symptom. It is not the
only mechanism: injected global reset after the same ACK also produces128FF with
no watchdog diagnostic. Neither cause is established on the physical board.

At25kHz the nominal clocked-wire lower bounds are7.2ms for20address/pointer/data
bytes and47.52ms for132bytes, counting ninth ACK clocks. Remaining host time is
about16.716ms and21.651ms respectively, distributed across USB, START/STOP, driver
and host processing. The difference between measurements is45.256ms, compared
with40.32ms for112additional bytes. These calculations **do not locate a pause**.
The STOP epilogue itself includes a USB receive/purge call, which contributes time
without exposing an active target to an inter-edge watchdog.

## Complete implementation review

Reviewed the unchanged command/legacy I²C targets, mailbox status generation,
core/top reset and SDA wiring, adapter, status decoder, one-shot diagnostic,
frozen capture protocol, C.1–C.5 reports and saved evidence, plus installed
PyFtdi0.57.2 I²C/FTDI sources. Earlier conclusions are retained with the physical
128FF observation now confirmed in the saved result.

The host makes exactly one public exchange: `12 00` to7-bit0x2B, repeatedSTART,
128byte read, final master NACK/STOP. No0x1280 command submission occurs.
PyFtdi checks address/pointer ACKs. No NACK exception was saved for B, but C.3
showed that stale target data can masquerade as an ACK when START is hidden;
software success at this stage is not independent proof of correct wire addressing.

The runtime snapshots the constant-magic status block at read-address acceptance.
RT64 bytes are52,54,36,34, followed by version1, command state, pending, diagnostic,
epoch, firmware ready, fault and zero reserved words. Firmware not-ready does not
remove RT64. Pointer1200 selects status; pointer1300 selects result. Invalid mapped
selection returns zero rather thanFF in the tested case. FPGA top-level SDA is
zero/high-impedance only; core low-drive requests are ORed, so legacy contention
pulls bits low rather than directly manufacturing a released all-high bus.

Both targets share the global reset and nominal12MHz clock. Top startup counter
initializes on configuration. Local waveform reset does not reset either I²C
controller. READY gating on the command target is mailbox readiness for writes,
not the CPU firmware-ready bit. No FPGA reset/clock/power glitch was measured.

## Exact watchdog semantics

`idle_count` is17bits. During each non-reset clock:

1. Sampled SCL rise/fall, detected START/STOP, or stateIDLE assigns counter0.
2. Otherwise the counter increments. SDA changes while SCL low do not reset it.
3. START has highest transaction priority, then STOP.
4. Otherwise, when the **old** counter equals the17-bit cast of
   `TIMEOUT_CYCLES-1` and state is notIDLE, timeout wins over state processing.
5. Timeout assigns diagnostic2, clears writing, sets stateIDLE, releases SDA,
   and resets the counter. Pointer/snapshot are retained but no data is shifted
   until a new transaction is recognized.

Thus120000cycles means approximately10ms without relevant transitions, not a
10ms maximum transaction. A new SCL edge coincident with an already reached
threshold resets the counter assignment but does not suppress the timeout branch
that examines the old counter. This boundary priority is relevant to precise
threshold tests; host scheduling must not rely on being exactly at the limit.

A long low-SCL pause after read-address ACK, or between read bytes, can expire it.
Once the target releases SDA, a master that keeps clocking gets pull-up ones.
After-address expiry yields128FF; expiry after32bytes yields a correct prefix and
96FF. Timeout during address/pointer reception generally causes a checked NACK
instead. After the low pointer byte selecting1200, the state isIDLE while waiting
for repeatedSTART, so a16ms pause there does **not** time out. Legacy0x2A has no
watchdog, explaining why a successful RCAP transaction does not establish runtime
pause compatibility.

**Parameter hazard confirmed:** changing only TIMEOUT_CYCLES to1200000 does not
produce100ms. The compare casts1199999 to17bits, yielding20351: expiration is
about20352/12MHz =1.696ms. An isolated bench override reproduces128FF after a2ms
pause. A proposed longer watchdog must widen both counter and threshold comparison
and constrain unsupported parameter values. Production RTL was not changed.

## PyFtdi versus the tests

Installed source: `I2cController.configure` forwards unspecified options to
`Ftdi.open_mpsse_from_url`, whose default latency is16ms. `_send_check_ack` sends
MPSSE SEND_IMMEDIATE then waits for USB; each pointer byte has such a round trip.
Read commands are FIFO-sized/chunked. `_do_epilog` generates STOP then consumes a
USB response. These calls and OS scheduling can introduce gaps, but SEND_IMMEDIATE
means16ms is **not** a guaranteed pause before every ACK result.

The public API documents lower latency as increasing CPU load and warns that
values below the default can cause data loss. Consequently reducing latency to1ms
is not adopted or recommended as the next diagnostic. It would also confound the
comparison by changing host transport behavior. No latency/driver setting was
changed on hardware or in the normal diagnostic path.

The original cocotb host uses accelerated clocks and short deterministic waits.
C.2/C.3 added25kHz schedules but did not replay actual USB traffic. New tests model
controlled pauses after different ACKs, repeated read chunks, repeatedSTART and
back-to-back transactions. One asymmetric low/high timing variant also passes.
These are timing sensitivity tests, not an electrical model or an FTDI waveform
capture. Rise time, synchronization phase, actual duty cycle and USB scheduling
remain unmeasured.

## New fault injection and verification

Files: `verification/runtime_timing/timing_tb.sv`, `test_timing.py`, `test_trace.py`.
The bench instantiates unchanged runtime target, mailbox and legacy target, with
RCAP fixture and bench MMIO READY write; it does not execute VexRiscv firmware.
FPGA period83.334ns, base SCL half20us. Full128byte responses and decoder outcomes
are checked, then a second complete read checks recovery without FPGA reset except
for the explicit reset fault case. Both targets remain connected throughout.

| Injection | Observed first response / outcome |
| --- | --- |
| Normal or1ms/9ms pause after read-address ACK | Exact RT64 block |
|11ms after read-address ACK |128FF, diagnostic2, framing failure |
|11ms before byte32 | RT64 prefix plus96FF; invalid reserved fields |
|11ms after write-address ACK | Pointer-byte NACK; no complete exchange |
|11ms after pointer-high ACK | Pointer-byte NACK; no complete exchange |
|16ms after pointer-low ACK at1200 | Exact RT64; IDLE has no watchdog |
| Global reset held after read-address ACK |128FF, diagnostic0; no watchdog necessary |
| Wrong pointer1400 |128zero bytes, diagnostic3; not128FF |
| Attempt STOP after read-address ACK, then continue reading | A5 followed by127FF, diagnostic0; not the exact physical symptom |
|1ms pauses every16read bytes | Exact full RT64 |

**12 schedules PASS on Icarus and Verilator**; data/diagnostic bytes match.
Icarus12tests90.43s in `timing-initial.log`; `cross-simulator.json` and individual
logs preserve every outcome. The two intentional write-phase NACKs terminate the
bench with expected assertions/nonzero simulator exits; the pytest harness verifies
that outcome. These are expected fault-injection results, not hidden passing runs.
No unexpected failure occurred. The STOP-case exact A5/FF assertion was added after
initial observation and checked against both simulators' saved traces.

Two additional Icarus-only generated **testbench** variants PASS:
`truncated_parameter_tb.sv` demonstrates the width hazard; `usb_phase_shape_tb.sv`
uses shorter SCL-high and longer data-low intervals. Logs/sources live only under
`reports/milestone6_4c6/`. They are not correction candidates or bitstreams.
Verilator testbench compilation warnings are preserved; no strict production lint,
synthesis, routing, CPU waveform regression or new FPGA resource signoff is claimed.

New host trace tests plus existing regressions: **181 PASS13.27s** in
`python-tests-final.log`. This includes176 prior tests and5 trace tests: public
logging stage capture, bounded payload-free fields, logger restoration on NACK,
output preservation, inert invocation, spawned mocked worker and JSON saving.
An earlier180-test run also passed before the final mocked-worker integration case.

Reproduce normal targeted tests:

```bash
.venv/bin/python -m pytest -q verification/runtime_timing/test_timing.py
.venv/bin/python -m pytest -q verification/runtime_timing/test_trace.py verification/transport/test_diagnostic.py verification/transport/test_ft2232h.py verification/status_framing/test_diagnostics.py verification/runtime_capture/test_capture_protocol.py verification/runtime_capture/test_evidence.py verification/runtime_capture/test_client.py verification/runtime/test_protocol.py
verilator --binary --timing -Wno-fatal --top-module timing_tb --Mdir build/runtime_timing verification/runtime_timing/timing_tb.sv fpga/lifcl40/runtime_config/capture_command_i2c.sv fpga/lifcl40/runtime_config/capture_command_mailbox.sv fpga/lifcl40/capture/capture_i2c.sv
build/runtime_timing/Vtiming_tb +GAP=11000000 +WHERE=0
```

Other GAP/WHERE pairs are enumerated in `test_timing.py`; WHERE2/3 are expected
NACK exits. Derived variant source/log files make their actual experiments reviewable.

## Alternatives to a watchdog explanation

- **Pointer/endian error:** host encodes1200 big-endian correctly; invalid pointer
  produces zeros in the model. Not supported as a simple cause of128FF.
- **RepeatedSTART/address timing:** normal and delayed schedules pass, but exact
  FTDI electrical waveform is unmeasured. False ACK after hidden START remains
  possible; existing C.3 reproduction gives a subsequent NACK, not this full frame.
- **Snapshot initialization/firmware:** status magic/version are combinational;
  snapshot captures before data presentation. Boot not-ready alone is insufficient.
- **Unexpected STOP/reset:** can release a selected target without watchdog. Reset
  fault reproduces the exact symptom; this is a possibility, not physical evidence.
- **SDA output enable, clock/power or wrong image:** faults can leave SDA released
  after ACK. Successful RCAP and command ACKs constrain but do not exclude an
  intermittent or phase-specific failure. No measured proof of these exists.
- **Concurrent legacy target:** normal address exclusion passes; legacy drive tends
  to create zeros/hidden START/false ACK. It does not explain128FF merely by holding
  SDA low. No universal exclusion of all electrical/shared-bus effects is claimed.

## Fix comparison (no permanent correction selected)

| Option | Correctness / compatibility | Resource and timing implications | Recovery / regression risk |
| --- | --- | --- | --- |
| A: retain watchdog, improve host handling | Preserve ABI/image. Public stage trace first; later qualified batching could reduce round trips. Lower latency is not assumed safe. | No FPGA cost; logging/USB/CPU overhead changes scheduling. | Cannot guarantee maximum OS pauses; any batching needs exact framing/retry tests. |
| B: longer watchdog | May tolerate measured host pauses, but only if timeout is the cause. Must widen counter/comparison; parameter-only change is wrong. |100ms needs21counter bits versus17 (+4FF plus wider logic estimate, not mapped data). P&R/Fmax must be rerun. | Longer held-SDA/staging retention; all interruption, reset, mailbox and host deadlines need revalidation. |
| C: state-dependent inactivity policy | Distinguish RX, TX and already-IDLE; possibly retain strict incomplete-command limit and allow longer read stalls. Valid and abandoned paused reads can be electrically identical. | Additional state qualification; wider counters if bounds differ. Unmeasured resource/timing cost. | Disabling read timeout can strand SDA like legacy; total progress deadline and bounded recovery needed. |
| D: explicit recovery | Preserve transactional command acceptance; reconcile status/session after a qualified bus recovery. Protocol command cannot recover a bus on which it cannot be received. | Host-only reconciliation costs no FPGA area; added reset/status features require design/build qualification. | Physical nine-clock release behavior must be qualified; no blind non-idempotent replay or silent partial-capture acceptance. |

Evidence is insufficient to select B or C. No permanent or experimental waveform/
runtime RTL patch is applied. The concrete parameter-width hazard is documented
for any future timeout proposal; it does not establish the current physical cause.

## Smallest next physical diagnostic without a logic analyzer

Prepared **isolated host-only** `scripts/diagnose_runtime_trace.py`. It reuses the
C.5 one-shot diagnostic through a default-off `trace_timing` worker argument in
`scripts/diagnose_runtime_i2c.py`. Original C.4/C.5 CLI behavior is unchanged.
The new script keeps the same25kHz, default16ms latency and same status exchange.
It attaches a public Python logging handler only during that one exchange, recording
at most64 monotonic timestamps and whitelisted stage labels: address_start,
pointer_write_start, read_progress, stop_epilogue_start, nack_reported. It saves the
same full128byte response, decoder result and durations. No private API override,
extra read, waveform command, scan, GPIO operation or retry is introduced.

The events are source-level host milestones: address-start is logged before the
address transaction; the first read-progress occurs after read-address ACK handling;
subsequent read-progress events describe returned chunks. STOP-epilogue marks entry,
not the electrical STOP edge. No arbitrary logging payload or host secrets are
saved. The logger configuration is restored afterward. Logging itself can perturb
scheduling. The configured default is inferred from inspected0.57.2 code, not an
additional USB latency-register measurement.

**Owner step, once only, on a known idle/exclusively owned bus and the same image:**

```bash
.venv/bin/python scripts/diagnose_runtime_trace.py --execute --output reports/milestone6_4c6/owner-status-trace-01.json
```

The directory exists; the output must be new and is reserved before opening.
Keep the result and console errors. Do not remove the file to retry, follow it
with waveform commands, or reprogram to obtain a pass. If the bus is known stuck
or ownership uncertain, stop rather than run it. No hardware reset or bus clear
is performed. This exact hardware command was not run during preparation.

This can locate long **host** waits around address ACK, read chunks or epilogue,
show whether FF persists with unchanged settings, and possibly expose a successful
RT64 diagnostic2 indicating a previous timeout. Diagnostic2 is historical, not
necessarily attributable to this attempt. A delay wholly in epilogue cannot explain
read watchdog expiry. It cannot prove the maximum on-wire inter-edge interval,
idle line levels, clock/reset health or exact cause. PASS under logging would be
evidence of sensitivity, not proof that the defect is fixed.

## Conclusion classification and preservation

**CONFIRMED:** saved A/B bytes/durations; runtime watchdog behavior and parameter
truncation; phase-specific fault results, reset-to-FF alternative and recovery in
simulation; public PyFtdi latency/flush behavior; unchanged candidate hash.

**LIKELY candidate:** loss of runtime read state after ACK, with watchdog expiry
the most direct software-timing explanation tested. Physical confidence is limited
because total transaction duration is not gap timing and alternatives remain.

**UNVERIFIED:** physical watchdog firing, actual USB/SCL pauses, reset/glitch,
electrical output/synchronization fault, current loaded image and root cause.

No FPGA/USB access, physical I²C, programming, driver/jumper changes, bitstream
replacement, production DSP/CPU edit, commit or push occurred. Source/evidence
hash preservation is recorded separately in this directory. Physical observations
are never relabeled as simulation, and generated fault responses are never claimed
as hardware evidence. Stop here pending owner evidence.

Final preservation: all480 files in the task-start source/evidence snapshot remain
byte-identical. All521 published inventory entries other than the previously
modified C.2 Client still match; no new published-source difference was introduced.
Python AST and `git diff --check` PASS. Both owner result hashes and the runtime
bitstream hash remain unchanged. No owner trace output exists yet.
