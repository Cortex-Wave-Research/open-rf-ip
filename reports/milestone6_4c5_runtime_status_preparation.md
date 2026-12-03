# M6.4C.5 — One-shot runtime status preparation

**OFFLINE SOFTWARE VERIFIED — PHYSICAL RUNTIME STATUS TEST PENDING.**

## Existing physical evidence

Owner reports board power cycle, verified B.2 SRAM loading and a successful0x2A
capability read. The saved `reports/milestone6_4c4/owner-capability-01.json` was
read offline: exact16bytes `52 43 41 50 01 00 00 00 00 04 00 00 80 00 00 00`,
PASS, transaction23915571ns (23.915571ms, rounded23.92ms). SHA256:
`13f4a8647e641768db79308b817ba05b72ea664c75ada678dc5fea822c97ca2a`.
The original file remains unchanged. This verifies consistency of the saved result;
programming and physical acquisition provenance remain owner-reported.
Earlier framing/NACK physical root causes remain unknown. A complete host call
longer than10ms is not evidence of a10ms gap between SCL edges.

## Change and exact transaction

Extended `scripts/diagnose_runtime_i2c.py` and its offline tests in
`verification/transport/test_diagnostic.py`. No existing transport, decoder,
firmware, RTL, constraints or bitstream was modified.

Default CLI behavior remains C.4: a single0x2A:0x1180 capability read, no0x2B access.
New explicit `--runtime-status` selects **only**0x2B:0x1200,128bytes. It does not
perform a capability preflight or combine the two tests. Both modes require
`--execute` to open hardware. Import, no arguments and help remain inert.

Fixed connection: `ftdi://ftdi:2232h:OWNER_SERIAL/2`,25kHz, PyFtdi0.57.2,
clock stretching disabled. The selected worker obtains only the selected port,
allows precisely one matching read request, and rejects all other requests or
replays. Public exchange call for status:

```python
port.exchange(b'\x12\x00', 128, start=True, relax=True)
```

Wire sequence:

```
START 56 ACK 12 ACK 00 ACK REPEATED-START 57 ACK
128 bytes, master ACK first127, NACK last, STOP
```

The two written bytes only select the documented read pointer. No request-frame
write at0x1280, OPEN/APPLY/START/CAPTURE/LOCK/RELEASE, scan, bus clear, reset or
programming operation occurs. `set_retry_count(1)` means one attempt, zero retries.
The C.1 spawned-process open/operation/close deadlines and cleanup are reused.

## Saved result and classification

Existing JSON schema/envelope and capability outcomes remain compatible. Runtime
results record requested/received count and **all128 returned bytes as hex** for
a full response, including invalid frames. Short responses retain every returned
byte. Unexpected overlength data records its actual count and at most the requested
128byte window; it is rejected. No payload beyond that window is inspected.

The unchanged `host.runtime_protocol.decode_status` validates length/signature,
version1, reserved words and command-state enum. A valid snapshot adds
`status_version=1` and `decoded_status` with numeric state, state_name, pending,
transport_error, epoch, ready and fault. No decoded fields are invented on failure.

| Runtime outcome | Meaning |
| --- | --- |
| PASS | Complete status decoded successfully; not a claim that firmware is ready or fault-free |
| SHORT_READ | Fewer than128bytes returned; partial bytes retained |
| FRAMING_ERROR | Wrong signature or overlength response |
| INVALID_STATUS | Correct length/magic but decoder rejects version, reserved fields or state |
| NACK | PyFtdi reported NACK; no automatic replay |
| TIMEOUT | Reported USB/I²C timeout or parent-enforced worker deadline |
| IO_ERROR | Other connection/transport failure |
| CLEANUP_ERROR | Read decoded, but cleanup failed; not reported as PASS |

A valid ready=0 or fault-bearing snapshot remains a successful diagnostic read;
the owner must review those fields before further work. The snapshot decoder's
acceptance rules are unchanged. Status has no CRC; this is one snapshot, not
cryptographic authentication or proof against all bit corruption.

`transaction_duration_ns` surrounds the complete worker exchange including STOP
and USB overhead, excluding status decoding. Parent read-call and total open/read/
close durations are also saved. On forced worker timeout, unavailable worker
measurements/response bytes remain null. Total wall-clock duration does not reveal
maximum bus idle gaps or actual electrical SCL timing.

Public PyFtdi exchange exceptions do not specify which ACK failed. The JSON reports
open/exchange/validation stage and explicitly unavailable exact wire phase; no
private instrumentation or speculative inference is added. Normal cleanup closes
the controller; forced termination cannot guarantee electrical STOP or idle SDA.
No automatic recovery follows failure.

## Exact owner command — once, not executed here

From the repository root, with exclusive channel B ownership and the known loaded
candidate, run once:

```bash
.venv/bin/python scripts/diagnose_runtime_i2c.py --execute --runtime-status --output reports/milestone6_4c5/owner-runtime-status-01.json
```

This directory exists after preparation. The output path must be new: the script
reserves it before USB access and refuses overwrite. Keep the saved JSON and any
console traceback. Exit0 means a decoded read with normal cleanup; other completed
outcomes exit1. An interrupted attempt may leave IN_PROGRESS; do not infer whether
the transaction happened, delete evidence or automatically repeat it.

Do not run the old combined `--identify` command as part of this test. Do not send
waveform commands after PASS. Report raw hex, decoded fields, timing and outcome.
Stop on NACK, timeout, malformed data or uncertain bus ownership; do not scan,
change drivers, reprogram or attempt nine-clock recovery as a workaround. A known
stuck bus is a stop condition. No logic analyzer is required to collect this JSON,
but electrical root-cause diagnosis remains limited without one.

The original capability command without `--runtime-status` is still supported;
its existing result must not be overwritten. No new capability run is requested.

## Offline verification

Executed:

```bash
.venv/bin/python -m pytest -q verification/transport/test_diagnostic.py verification/transport/test_ft2232h.py verification/status_framing/test_diagnostics.py verification/runtime_capture/test_capture_protocol.py verification/runtime_capture/test_evidence.py verification/runtime_capture/test_client.py verification/runtime/test_protocol.py
```

**176 PASS in12.71s:**26 diagnostic tests (13 original plus13 new runtime tests)
and150 existing adapter/diagnostic/protocol regressions. Log:
`reports/milestone6_4c5/offline-tests.log`.

New mocks validate0x2B-only selection, BEpointer1200, read128/repeatedSTART/STOP,
one attempt, complete response preservation including final-byte corruption,
all decoded fields, not-ready snapshot, short/bad-magic/FF/version/reserved/state
rejection, NACK, timeout, hung-worker cleanup, repeated-read/cross-target rejection,
explicit CLI selection, JSON round-trip and existing-output protection.
All mocked evidence remains SIMULATED; no real USB controller was instantiated.
Original C.4 tests remain passing. No test failed in this task.

No FPGA simulation, synthesis or rebuild was appropriate for this Python-only
change. Prior RTL/firmware/reference/evidence files remain unchanged. No hardware
access, reset, programming, commit or push occurred. Project memory records the
owner capability PASS separately from this pending physical runtime-status read.

Publication note: owner USB serial and workstation path replaced with placeholders; original report retained locally.
