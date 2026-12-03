# M6.4C.11 — First physical runtime waveform preparation

**OFFLINE SOFTWARE PREPARATION COMPLETE. Physical runtime command/capture qualification pending.**

No FPGA, FTDI, USB or physical I²C operation was performed during this task.
No firmware, production RTL, constraints or bitstream was changed. No commit/push.

## Evidence and the 142-versus-128 discrepancy

Owner-provided C10 evidence is in `reports/milestone6_4c9/owner-diag-before-01.json`,
`owner-status-01.json`, and `owner-diag-after-01.json`. The status returned exactly
128 bytes, valid RT64, IDLE, pending/error/fault zero, ready one, epoch zero.
Its host transaction duration was 69.742637 ms. Before/after ID27 pairs agree;
watchdog remains zero and sampled reset remains one.

**CONFIRMED from internal evidence:** the target recorded 142 byte starts and
142 completions, one accepted read and one snapshot. Its last pointer is
0x128D, the 142nd byte starting at 0x1200. These are actual controller TX events,
not an increment for every host-returned byte, and not counts of the separate
0x2A diagnostic reads. The monitor observes target state/SCL transitions;
completion means eight data-bit transitions, not proof the host consumed a byte
or acknowledged its semantic content. There is no basis for subtracting 14 from
the counters or changing RTL to make them match the Python return length.

**CONFIRMED offline mechanism:** installed PyFtdi 0.57.2 `_do_read()` optimized
mode pipelines MPSSE read commands. `Ftdi.read_data_bytes()` calls the request
generator on TX-empty reports. The generator accounts for received payload,
without subtracting already queued but not yet received read clocks. With the
FT2232H/FIFO/fake-tristate settings used here, optimized chunks are 48 bytes.
Synthetic USB payload arrivals of 0,34,48,46 cause requests of 48+48+46 = 142,
while the API returns only the requested 128. Fourteen byte operations remain
queued. This test runs the installed PyFtdi code with replaced USB I/O, not a
reimplementation of its algorithm. It does not open a device.

An additional Icarus bench drives 142 bytes through the actual watchdog target,
legacy target and diagnostic bank: full initial RT64 frame exact, 14 repeated
snapshot bytes, counters142/142, pointer128D, watchdog0/reset1. Its final
last-event-state is IDLE rather than the physical NEXT; ideal STOP scheduling is
not a reconstruction of the physical electrical trace.

**LIKELY physical explanation:** optimized read overqueue accounts for the
observed extra TX events and pointer. The actual USB packets and SCL/SDA waveform
were not recorded, so the exact physical scheduling sequence remains unverified.
Other host-driven extra clocks cannot be excluded. There is no evidence here of
14 fictitious monitor events. No RTL correction is proposed.

## Compatibility and transport decision

The image remains `build/lifcl40/runtime_watchdog/watchdog.bit`, SHA256
`21ce404b8ce75096c0c52afe2aab4396a2250641d1de2795e06c6cf86cbc933e`.
The retained C9 build audit reports byte-identical runtime-capture firmware,
unchanged pins and a successful bitstream roundtrip. Source preservation checks
cover firmware, mailbox, session/capture logic, CSR/DSP/CPU and protocol codecs.
The isolated watchdog fork changes timeout sizing/default and diagnostics; it
does not change command identifiers, addresses, register layout, session/sequence
semantics, COMMIT, rearm, generation or LOCK/RELEASE. Original B2 and C7 images
remain unchanged. The local image hash verifies the file, not what is loaded on
the board; owner programming observations establish that prerequisite.

`host/ft2232h_transport.py` now accepts optional `read_optimization`. Default
None retains prior behavior. The new workflow explicitly selects False using
public `configure(rdoptim=False)`. Under the same synthetic packet test this
requests97+31=128 bytes, with no outstanding extra bytes. There is no speed,
address, EEPROM, driver, watchdog or FPGA change. The workflow pins reviewed
PyFtdi0.57.2. This host profile still requires physical qualification.

Extra clocks are particularly unsafe for command polling: after a command write
at0x1280, the client uses address+READ without writing a pointer. RTL restarts the
status alias while the retained pointer remains within0x1280..0x12FF. An overread
can advance beyond that range and break subsequent polling. Therefore this
workflow does not use optimized reads. Other existing diagnostics retain their
original defaults and must not be interleaved with this workflow.

100 ms inactivity timeout is longer than the observed successful status gaps,
not a proven bound on future USB scheduling. Total transaction duration is not
the watchdog criterion. A long command write or read can still fail if any
inactivity exceeds100 ms. Neither successful identification nor these mocks
qualify physical writes, capture downloads, electrical recovery or lease timing.

## Bounded workflow and command contract

Entry point: `scripts/run_physical_runtime.py`. Import/help is inert; hardware
requires `--execute`. One invocation performs exactly one selected configuration.
Use one journal directory, one owner-selected nonzero64-bit session and one
exclusive owner process. Do not run any other I²C application concurrently.
The journal uses an advisory process lock; it cannot exclude an unrelated tool
or another journal on the same board.

| Invocation | Tuning word | Command sequences | Expected generation / epoch |
|---|---:|---|---|
| 500 kHz | 178956971 | OPEN0, CAPTURE1, LOCK2, RELEASE3 | 1 / 1 |
| 1 MHz | 357913941 | CAPTURE4, LOCK5, RELEASE6 | 2 / 2 |
| 2 MHz | 715827883 | CAPTURE7, LOCK8, RELEASE9 | 3 / 3 |

All use step0, length10000, repetition/output enabled, phase0 restart, nominal
12 MHz/32-bit accumulator/14-bit signed I/Q. Frequencies are approximate integer
FTW realizations. Only first1024 consecutive complex samples are captured.

1. Verify local image hash; explicit open with25 kHz, channelB/OWNER_SERIAL and
   `rdoptim=False`; retry count1 means one attempt and no replay.
2. Read0x2A:1180 capability and0x2B:1200 status. First invocation requires
   IDLE/epoch0; later invocations require APPLIED and the previous epoch, plus
   byte-identical last RS64 result at0x1300. Reject reset/busy/fault/error states.
3. Persist session, next sequence and exact frame with fsync **before each write**.
   OPEN0 binds the fresh session. Commands are64-byte LE/CRC frames written with
   the two-byte BE pointer1280; no wire protocol change.
4. Poll128-byte RT64 at status alias1280 via READ without pointer writes while
   execution may be pending. Read128-byte RS64 at1300 when pending clears.
   Match session, sequence, opcode, terminal APPLIED and errorOK. A write ACK is
   never treated as execution completion. The existing client may encounter a
   stale result; loss of known alias then fails closed rather than inventing ACK.
5. CAPTURE is the established **combined configure/reset/COMMIT/arm/start/wait**
   command. A separate APPLY/START is unnecessary and would complicate alignment.
   Actual firmware resets only the waveform subsystem, commits complete settings,
   arms before starting, waits for completion and then acknowledges. Validate
   acknowledged settings and RC64 metadata before LOCK or data acceptance.
6. Require exact expected session/config sequence/generation/epoch, phase0,
   count1024, completion/no-error, firmware600D600D and numerical contract.
7. LOCK with generation/config ID. Read metadata, two complete4112-byte raw
   blocks (16-byte RFC1 header plus1024 packed records), then metadata again.
   Check equality, identities and the10-second client download deadline.
8. RELEASE the exact ticket (LOCK sequence). A successful release is required
   before a capture evidence set is created. The60-second lease is unchanged;
   client deadlines are deliberately shorter and do not renew it.
9. Save raw/request/ACK/metadata/CSV/manifest, run `analysis.verify_runtime_capture`
   against independently generated Python samples, save comparison JSON. Require
   exact I/Q/flags/alignment and PASS. Close successfully before journal READY.
10. Only a separate subsequent owner invocation can advance to the next tone;
    it revalidates the preceding saved evidence. No automatic three-tone loop.

Transport operations have a5-second deadline (open10 seconds); client command
and download phases have10-second deadlines. Every operation and phase is bounded,
but there is no promise that an arbitrary busy host meets these bounds. Two raw
reads contain about2.96 seconds of25 kHz byte clocks before USB overhead; actual
performance is pending measurement. The repeating digital waveform remains
running after successful capture/close. No implicit STOP/reset is sent. Next
CAPTURE deliberately restarts phase; phase-continuous retuning is not claimed.

## Evidence, failures and recovery

```
reports/milestone6_4c11/owner-run-01/
  state.json                 # durable session, next sequence, pending frame, phase
  owner.lock
  500khz/                    # then separate1000khz/ and2000khz/
    events/                  # write intents, returned frames, read intents/raw replies
    capture/                 # ten binary protocol/evidence files, CSV and manifest
    comparison.json
```

Existing attempts are never overwritten. All completed raw replies are preserved
in events even if the client refuses a canonical evidence set. USB bytes not
returned by PyFtdi cannot be recovered by this journal. Canonical files are hash
validated; state is an operational journal, not cryptographic device authentication.
Mock injection is explicitly SIMULATED; the real adapter uses HARDWARE_READBACK.
Origin labels distinguish acquisition paths, not independently authenticated
owner provenance.

| Failure | Required behavior |
|---|---|
| Command NACK / uncertain completion | BLOCKED, save exact pending bytes/sequence, no replay/new command |
| Status timeout / framing / firmware fault | Stop, close/invalidate transport, preserve replies and pending state |
| Configuration mismatch / stale generation | Stop before accepting download; do not relabel old samples |
| Expired lock / failed RELEASE | No accepted capture, no replacement CAPTURE or implicit renewal |
| Interrupted/inconsistent download | Preserve event replies, leave lease/ticket unresolved, no blind RELEASE |
| USB disconnect | Stop; no reconnect/retry/scan/bus clear |
| FPGA reset / session mismatch | Reject preflight/result/metadata; no automatic OPEN replacement |
| Crash / journal storage failure | Non-READY or state.tmp blocks rerun; inspect journal before any hardware action |
| Numerical FAIL | Preserve evidence as failed; never advance to another frequency |

BLOCKED journals cannot be resumed by this script. Do not delete/edit the journal,
reuse a sequence for new payload, open a fresh directory to bypass it, or reset
the FPGA automatically. Owner review must establish bus condition, exact command
completion, session/epoch/generation and ticket state before designing recovery.
After disconnection a waveform may already be running. Lease expiry prevents
permanent lock ownership but does not stop the waveform or authorize overwriting
old evidence. Process termination/close does not prove an electrical STOP.

## Exact owner-operated procedure (not executed here)

Prerequisites: the owner-confirmed watchdog image is still loaded, no reset since
C10, no waveform commands have been sent, saved RT64/ID27 evidence agrees, board
wiring/pins unchanged, installed dependencies available, no competing I²C client.
Use repository root. Choose and record a nonzero session before proceeding.
This shell prompt makes that choice explicit and performs no hardware access:

```sh
read -r -p 'Owner-chosen nonzero 64-bit session (decimal or 0x hex): ' OPENRF_SESSION
.venv/bin/python scripts/run_physical_runtime.py --execute \
  --run-dir reports/milestone6_4c11/owner-run-01 \
  --session "$OPENRF_SESSION" --frequency-khz 500
```

This is the **first physical waveform attempt**, not another read-only diagnostic.
Stop on any exception or non-PASS comparison. Retain the whole directory and
terminal output. Do not repeat the command. Do not run subsequent commands unless
comparison.json is PASS/HARDWARE_READBACK and state.json is READY/completed[500].
Then, in a separate reviewed step using the same session and directory:

```sh
.venv/bin/python scripts/run_physical_runtime.py --execute \
  --run-dir reports/milestone6_4c11/owner-run-01 \
  --session "$OPENRF_SESSION" --frequency-khz 1000
```

Only after that PASS, separately run the same command with `--frequency-khz 2000`.
The program enforces ordering and prior numerical PASS; it never schedules the
next frequency itself. Do not use the fixed M6.3B comparator. For offline review:

```sh
.venv/bin/python -c "from pathlib import Path; from analysis.verify_runtime_capture import verify; print(verify(Path('reports/milestone6_4c11/owner-run-01/500khz/capture'))[0])"
```

## Offline verification and scope

`verification/physical_runtime/test_workflow.py` runs the real Client and real
Ft2232hTransport/worker/_Bus against a substituted PyFtdi controller. The fake
device persists across three adapter connections and checks journal-before-write,
addresses, pointers, repeated START, read-only status polling, read optimization,
no retries and cleanup. Three1024-sample Python-generated mock acquisitions match
the independent comparator exactly. This verifies software integration only;
it is not another RTL/firmware waveform test and is never physical evidence.
Failures cover NACK, execution followed by disconnect, transport timeout,
configuration mismatch, session mismatch, expired lease, stale generation,
interrupted/different downloads, numerical mismatch, reset between invocations,
wrong session and skipped/repeated frequency. Pending status is polled twice.

Reproduce focused tests:

```sh
.venv/bin/python -m pytest -q verification/physical_runtime
```

For the explicit142-byte RTL trace:

```sh
iverilog -g2012 -s overread_tb -o build/overread-c11 \
  verification/physical_runtime/overread_tb.sv \
  fpga/lifcl40/runtime_watchdog/watchdog_command_i2c.sv \
  fpga/lifcl40/runtime_watchdog/watchdog_diagnostic_bank.sv \
  fpga/lifcl40/runtime_config/capture_command_mailbox.sv \
  fpga/lifcl40/capture/capture_i2c.sv
vvp build/overread-c11 +CASE=0 > reports/milestone6_4c11/overread.log
.venv/bin/python -m verification.physical_runtime.check_overread
```

Focused15 tests PASS (5.39s); Icarus trace/full-frame/counter check PASS.
A first trace-check helper used the wrong decoder import name (`decode_bank`);
corrected to the existing `decode`, then passed. No RTL change was needed.
Broader regression totals and preservation results are recorded below after the
final run. No synthesis/place-route or full247-test baseline rerun is claimed;
C9 implementation results remain historical and the image is unchanged.

Final broader run: **244 PASS in268.30s**, including the existing100 runtime
host/protocol tests, transport/diagnostic tests, status-framing Icarus scenarios,
internal diagnostic Icarus scenarios and bank checks with Icarus/Verilator,
watchdog reader evidence tests and the15 new focused tests. Exact command:

```sh
.venv/bin/python -m pytest -q verification/runtime/test_protocol.py \
  verification/runtime_capture verification/transport verification/status_framing \
  verification/internal_i2c verification/watchdog/test_watchdog_reader.py \
  verification/physical_runtime
```

Logs: `reports/milestone6_4c11/{python-regressions,physical-runtime-tests,overread}.log`;
`overread-result.json` contains the validated trace result. Focused workflow
coverage was rerun after adding pending-status polling. No new physical or
actual-CPU waveform execution is claimed for the mock tests.

**Preservation exception:** the existing `test_bank.py` writes its build log to
`reports/milestone6_4c7/bank-verilator.log`. The broad regression overwrote that
old generated log, including volatile timing/path fields; its original hash is
retained in `preservation-before.json` but its old bytes were not backed up.
The new log is also preserved as `bank-verilator-rerun.log` here. No fabricated
restoration was made. Other legacy tests regenerated byte-identical logs.
All original physical evidence, B2 saved capture results, firmware, production
DSP/CPU RTL and original/diagnostic/watchdog bitstreams remain hash-identical.
Of596 pinned files,594 remain unchanged; the two exceptions are this generated
log and the deliberately extended transport adapter. Final preservation audit
records both explicitly. This is a logging-preservation lapse, not a physical
measurement or waveform modification. Future legacy simulation reruns should
redirect report destinations or snapshot their output files first.

Remaining risks: physical command writes, nonoptimized USB read latency, complete
locked downloads, host crash/bus release and repeated captures are unqualified.
The100 ms watchdog is experimental. This milestone prepares the bounded owner
attempt; it does not establish physical waveform PASS or production readiness.

Publication note: owner USB serial and workstation path replaced with placeholders; original report retained locally.
