# M6.4C.4 — One-shot physical diagnostic preparation

**SOFTWARE PREPARATION ONLY — PHYSICAL TESTING REMAINS PENDING.**

Owner reports power-cycling and reloading the M6.4B.2 image. This is owner
provenance, not an independently observed hardware operation. Previous RT64
framing and subsequent RCAP NACK causes remain unknown. No logic analyzer is
assumed available. No hardware was accessed in this task.

## Files and architecture

- `scripts/diagnose_runtime_i2c.py`: standalone explicit-open CLI.
- `verification/transport/test_diagnostic.py`: offline mocks, including spawned worker.

Importing the script or running it without `--execute` does not import PyFtdi or
open USB. It reuses the C.1 adapter's bounded spawned-process ownership and cleanup,
with a separate worker that obtains **only port0x2A**. It does not use Client.identify,
which would proceed to0x2B. Existing adapter/client/RTL/firmware remain unchanged.
The worker requires installed PyFtdi0.57.2, opens
`ftdi://ftdi:2232h:OWNER_SERIAL/2` at25000Hz with clock stretching disabled, and sets
`set_retry_count(1)` (one attempt, zero retries). There is no address scan.

The sole allowed exchange is:

```
START 54 ACK 11 ACK 80 ACK REPEATED-START 55 ACK
16 bytes (ACK first15, NACK last) STOP
```

This is read-only at the application level: it writes the documented two-byte
read pointer, then reads capability bytes. It does not write waveform commands,
access0x2B, OPEN a session, reset the board, clear the bus or program anything.
The worker rejects any second exchange or other address/pointer/count. A new
process invocation could make another attempt, so the owner must not loop it.

The expected exact capability is:

```
52 43 41 50 01 00 00 00 00 04 00 00 80 00 00 00
```

That is RCAP/version1/1024samples/128metadata bytes. PASS means only that this
capability matches; it does not verify CPU readiness, RT64, runtime commands,
I/Q samples, bus timing or physical provenance.

## Timing, errors and cleanup

The JSON records UTC start, fixed URL/address/pointer/frequency, expected signature,
requested/received lengths, up to16 returned bytes in hexadecimal, outcome,
error type, cleanup status and three monotonic durations:

- `transaction_duration_ns`: worker interval around the complete public exchange,
  including its STOP epilogue and USB overhead, excluding capability validation.
- `host_read_call_duration_ns`: parent call interval including process IPC.
- `total_duration_ns`: open/read/close attempt interval.

On an externally enforced worker timeout, actual transaction duration and missing
bytes are null, not fabricated; parent elapsed duration is still recorded.
The existing bounds are10seconds for opening,5seconds for an exchange or close,
plus bounded process reap. A terminated worker cannot guarantee electrical STOP
or idle SDA. No retry or recovery is attempted following any failure.

Outcomes distinguish PASS, NACK, TIMEOUT, MALFORMED_RESPONSE, IO_ERROR and
CLEANUP_ERROR. Short and wrong-signature/version responses retain their returned
bytes/count. No arbitrary unrelated memory or exception message is dumped.
Normal and exception paths close the controller; a hung worker is invalidated and
terminated using the existing adapter. Cleanup failure cannot yield PASS.

PyFtdi0.57.2 source inspection: public `I2cPort.exchange` delegates the pointer
write/repeated-START/read to `I2cController.exchange`; `_send_check_ack` raises
`I2cNackError('NACK from slave')` without a public byte-index/direction field.
Therefore the diagnostic identifies **open**, **exchange** or **response validation**,
but reports the exact failed wire phase as unavailable. It does not infer that
an address was NACKed merely from the generic error. It deliberately avoids
private API instrumentation or splitting the exchange into altered transactions.

These host timings cannot measure the maximum gap between SCL edges. A transaction
lasting more than10ms does not prove a watchdog event; this first test addresses
the watchdog-free legacy target anyway. Without a physical trace, NACK cannot
prove SDA hold, masked START, missing clock, wiring fault or wrong loaded image.

## Owner procedure — execute once, later

From the repository root, with the owner's known reloaded candidate and exclusive
channel B ownership, run exactly once:

```bash
.venv/bin/python scripts/diagnose_runtime_i2c.py --execute --output reports/milestone6_4c4/owner-capability-01.json
```

The parent directory is provided by this preparation. The result file must not
already exist. The script exclusively creates it **before USB access**, prints
the completed JSON, saves it and returns0 only for PASS; other completed outcomes
return1. Existing evidence is never overwritten. Do not remove the file to retry.
If interrupted before completion, an IN_PROGRESS marker remains; do not infer
whether the bus transaction occurred and do not repeat automatically.

Save/share this JSON and any console traceback. No shell pipeline is needed and
no full identification or0x2B test should follow automatically, even after PASS.
If the known bus is stuck, ownership is uncertain or USB access fails, stop and
report the result; do not change drivers, permissions, jumpers or reprogram as a
workaround. This diagnostic cannot check idle line levels through a qualified
public API and does not claim that lack of a logic analyzer establishes safety
or root cause. It performs no nine-clock recovery or automatic hardware reset.

Dependencies are the existing `host/requirements-ft2232h.txt` environment
(PyFtdi0.57.2/PyUSB1.3.1 plus existing libusb backend). No installation or OS
configuration change was performed. The exact owner command above was **not run**.
Only `--help` and mocked execution paths were run here.

## Offline verification

Run:

```bash
.venv/bin/python -m pytest -q verification/transport/test_diagnostic.py verification/transport/test_ft2232h.py verification/status_framing/test_diagnostics.py verification/runtime_capture/test_capture_protocol.py verification/runtime_capture/test_evidence.py verification/runtime_capture/test_client.py verification/runtime/test_protocol.py
```

Mocks replace PyFtdi inside the spawned production diagnostic worker; no USB
controller is created. Cases cover success, NACK, short/malformed responses,
reported timeout, hung exchange, open failure, cleanup, second-call rejection,
0x2B rejection, non-overwriting output, error exit code, inert import/help and
cleanup-failure classification. Mock results explicitly carry SIMULATED origin.
Physical CLI results use HARDWARE_READBACK, which is not an authentication claim.

Logs: `reports/milestone6_4c4/diagnostic-tests.log` (initial11PASS),
`offline-tests.log` (final expanded suite), and `help.txt`.
No RTL simulation, synthesis or FPGA rebuild was necessary for this software-only
preparation. Prior evidence and all production sources remain unchanged.

Final result: **163 tests PASS in8.70s** (13 diagnostic tests plus150 existing
adapter/diagnostic/host-protocol regressions). Python AST and `git diff --check`
PASS. Published inventory:521 files unchanged; only the pre-existing C.2 Client
diagnostic difference remains. Bitstream SHA256 unchanged. No owner result file
exists: physical execution is pending. No commit/push or existing source edit.

Publication note: owner USB serial and workstation path replaced with placeholders; original report retained locally.
