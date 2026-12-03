# M6.4C.1 — FT2232H transport preparation

**OFFLINE SOFTWARE VERIFIED — PHYSICAL TRANSPORT NOT YET TESTED.**

Baseline: `879ad5f0f80cb9830b9a7b913fe0f3a774473016`, branch `master`.
No hardware opening, USB scan, physical transaction, programming, RTL build,
firmware change, constraint change, commit or push occurred in this task.
The prior untracked runtime plotting script and derived visualizations remain intact.

## Implementation and compatibility

Added [host/ft2232h_transport.py](../host/ft2232h_transport.py),
[offline tests](../verification/transport/test_ft2232h.py), and
[optional pinned dependencies](../host/requirements-ft2232h.txt).
The existing Client, codecs, command protocol, simulation transports and evidence
formats are unchanged. `Ft2232hTransport` supplies the exact asynchronous
`write(address,pointer,data)`, `read(address,pointer,count)`, `sleep(seconds)` API,
monotonic `now()`, and `evidence_kind='HARDWARE_READBACK'`. This label describes
the transport source; it does not authenticate board identity or owner provenance.
Tests explicitly use `SIMULATED`, including their temporary evidence files.

Construction and import do not import PyFtdi/PyUSB or enumerate devices.
Only explicit `await transport.open()` or asynchronous context entry starts a
spawned worker and opens `ftdi://ftdi:2232h:OWNER_SERIAL/2` at 25,000 Hz.
The URL and speed are fixed for this qualification. No `/dev/ttyUSB` path is used.
Only ports 0x2A and 0x2B are obtained; obtaining them does not scan addresses.
Clock stretching is disabled: PyFtdi's additional feedback wiring is not assumed.
Existing board wiring stays unchanged: channel B BDBUS0 SCL, BDBUS1/2 SDA,
FPGA F20 SCL / E20 SDA, existing pull-ups; L13 is the nominal 12 MHz clock.
Review the existing board documentation and constraints before physical work.

One Client, one transport, one event loop, and exclusive external ownership of
channel B are required. The adapter serializes complete bus operations, including
pointer plus read, using an asyncio lock and one worker. The existing Client
serializes the longer CAPTURE / LOCK / double-read / RELEASE sequence. This is
not a distributed lock protecting against another host process or a second Client.

## Transaction mapping

| Operation | Exact physical transaction |
| --- | --- |
| Command | 0x2B write: BE16 pointer `12 80`, unchanged 64-byte command, STOP |
| Ordinary read | Address+W, BE16 pointer, repeated START, address+R, exact bytes, final NACK/STOP |
| Pending status alias | 0x2B address+R only, 128 bytes, final NACK/STOP; no pointer write |

Command fields remain little-endian with their existing CRC; the two-byte bus
pointer is big-endian. `I2cPort.write(..., start=True, relax=True)` commits the
whole command at STOP. `exchange(pointer,count,start=True,relax=True)` implements
the repeated START. `read(count,start=True,relax=True)` implements the alias.
Every response must have the requested length. Supported reads are RFC1 4112 bytes
at 0x2A:0, CP63 16 bytes at 0x1100, RCAP 16 bytes at 0x1180, metadata 128 bytes
at 0x1200; and runtime status/alias/result 128 bytes at 0x1200/0x1280/0x1300.
Other address/length combinations and incomplete command writes are rejected locally.
No changes to protocol versions or FPGA semantics are needed.

The command target rejects address+W while its mailbox is pending. Therefore
status polling cannot use an ordinary pointer exchange. A successful command
write establishes the alias pointer, which the target resets on subsequent reads.
A fresh connection does not establish that pointer. A normal status/result read
also invalidates this knowledge (the last NACKed byte does not increment the RTL
pointer). Unknown-alias reads fail explicitly rather than writing speculatively.
This deliberately limits automatic recovery after connection loss.

## Dependencies and bounded execution

Inspected installed PyFtdi **0.57.2**, PyUSB **1.3.1**, and their local source.
Optional installation in an owner-managed environment:

```bash
.venv/bin/python -m pip install -r host/requirements-ft2232h.txt
```

No dependency installation or driver/permission change was performed here.
PyUSB also needs an available libusb backend and pre-existing owner access rights.
PyFtdi source inspection confirmed:

- `set_retry_count(1)` means one attempt and **zero automatic retries** for read,
  write and exchange. Defaults must not be used for waveform commands.
- `exchange` generates the repeated START and attempts STOP in its error epilogue.
- A 4112-byte read fits its `0xFF00 / 3 - 1` exchange limit.
- `close()` is the supported cleanup API; `terminate()` is deprecated.
- Public I²C GPIO APIs reject access to the reserved I²C pins.

Default worker startup deadline is 10 seconds; each submitted operation has a
5-second deadline. Queue acquisition is separately bounded to 5 seconds, so a
contended call may take their sum. Tests use shorter deadlines. Allowed overrides
are finite, positive, at most 15 seconds. The client supplies its separate command
and download deadlines (default 10 seconds, always below 30 seconds).
A full raw read alone needs about 1.48 seconds of nominal wire time at 25 kHz;
USB and software overhead must be measured, not inferred from that lower bound.
The firmware lock lease remains 60 nominal seconds. No adapter call renews it.

PyFtdi is synchronous and a Python thread timeout cannot stop an ongoing USB call.
A spawned process instead contains all such calls. On timeout, cancellation,
short read or non-NACK I/O failure, the adapter is invalidated and the worker is
terminated/reaped (up to two 0.2-second join waits). No new operation is submitted
on that adapter. Normal close asks PyFtdi to release its resource first; stalled
close is also bounded. OS scheduling is not a hard real-time guarantee.
Forced termination releases process resources but **does not guarantee an I²C
STOP, electrically idle lines, or cancellation of a command already accepted by
firmware**. Timeout is never reported as successful execution.

## Recovery contract and limitations

| Condition | Handling and required recovery |
| --- | --- |
| NACK | Raise `NackError`, no replay. PyFtdi attempts STOP. Connection remains available for explicit reconciliation only. A known alias permits pending-status polling. |
| Incomplete read / USB error / cancelled operation | Raise or propagate cancellation, close/invalidate worker, discard provisional acquisition; no automatic reconnect or command replay. |
| Uncertain command completion | Preserve Client pending frame/session/sequence. On an intact bus with known alias, caller may explicitly use existing `Client.retry()` to wait and replay identical bytes under firmware deduplication. Never issue a different command at that sequence. |
| Connection lost / alias unknown | Stop automated recovery. Persist pending frame/session/sequence and evidence. Reopening does not establish pointer state or prove whether a command executed. Owner must reconcile idle firmware/result and bus state before proceeding; do not blindly OPEN another session. |
| Interrupted capture download | Existing Client creates no completed evidence directory, does not implicitly release an uncertain lock, and does not rearm. Recover bus first; use known G/C/ticket to release, or allow lease expiry, then obtain a new lock and restart both complete reads. |
| Expired lock | Firmware `LOCK_EXPIRED` propagates as `CommandRejected`; no final evidence. A new accepted LOCK and complete double read are required; old bytes/ticket cannot be finalized. |
| Stuck SDA/SCL | Stop. `recover_bus()` closes the transport then raises `RecoveryRequired`; it does not claim to clear the bus. |

A stopped legacy capture read may require **nine SCL clocks with SDA released,
then STOP**, with line levels verified. PyFtdi's public I²C GPIO controller reserves
these pins; neither close/reopen, FIFO flush nor a dummy I²C transaction establishes
that safe recovery sequence. No private MPSSE, push-pull bitbang, EEPROM, driver,
or permission workaround is implemented. A qualified open-drain recovery method
and physical stuck-bus testing remain a separate prerequisite for unattended use.
If SCL is held low, do not force clocks. Any owner-approved board reset/power cycle
belongs to a separate physical recovery procedure and invalidates prior sessions.

The adapter does not provide durable session journaling or a resumed-download
orchestrator. The existing client API remains available for explicit recovery.
The first-connection CLI below is identification-only, not an acquisition tool.

## Offline verification results

Final command (no physical worker; all worker tests replace PyFtdi with mocks):

```bash
.venv/bin/python -m pytest -q verification/transport/test_ft2232h.py verification/runtime_capture/test_capture_protocol.py verification/runtime_capture/test_evidence.py verification/runtime_capture/test_client.py verification/runtime/test_protocol.py
```

**142 PASS: 42 new adapter tests plus all 100 existing host/protocol tests.**
Local retained log: `milestone6_4c1/offline-tests-final.log` (not published).
Earlier development runs: 31 adapter tests PASS; then 140 combined tests PASS
before adding the two final download-error cases. No failing run occurred.

Coverage includes both addresses, exact BE pointer/command bytes, repeated START
mapping, status alias with no write, no automatic NACK retry, explicit recovery
ordering, queue serialization/deadline, read/open/close stalls, USB disconnection,
short reads, cancellation with a queued request, context cleanup, invalid input,
and inert import. A real existing Client runs through the production worker with
mocked PyFtdi, LOCK / metadata / double-read / RELEASE, saving SIMULATED evidence
that passes the independent comparator. Expired-lock and interrupted-download
cases save no completed evidence. These tests do not model electrical signaling
or substitute for earlier RTL CPU simulations.

Fresh saved-evidence revalidation:

```bash
.venv/bin/python scripts/audit_runtime_capture_sim.py reports/milestone6_4b2/cpu-verilator-02 reports/milestone6_4b2/cpu-icarus-01 --output reports/milestone6_4c1/saved-evidence-audit.json
```

**PASS:** 18 saved captures, 6 distinct configurations, 18,432 complex samples;
zero I/Q/control-flag mismatches and zero alignment offset. Fresh comparisons
match the archived results and cross-simulator bytes agree. These are existing
SIMULATED records, not new hardware captures or newly executed RTL simulations.
The broader historical 22,528 count includes other non-exported recovery checks
and is not claimed as freshly rerun here.

SHA256 verification against the published inventory: **244 baseline files and
278 checkpoint files unchanged**, including production DSP, canonical VexRiscv,
firmware, Python models and original physical/simulator evidence.
Local retained audit: `milestone6_4c1/preservation.json` (not published).
No synthesis/timing run is appropriate for this Python-only addition; prior
M6.4B.2 FPGA implementation results remain historical and unchanged.

## Exact next owner-supervised physical step (not executed)

1. Separately authorize the physical session. Confirm the board is already running
   the audited M6.4B.2 runtime-capture image through the owner's programming record
   and bitstream hash. This task does not program or rebuild it. If the running
   image is unknown or still M6.3B, stop before transport qualification.
2. Review unchanged board wiring/pull-ups and ensure exclusive FT2232H channel B
   ownership; no UART software or other capture application may hold the interface.
   Verify the existing bus is idle. If it is stuck, stop; do not run this adapter as
   a bus-clear tool. Do not change drivers, permissions or jumpers as a workaround.
3. From the repository root, explicitly run **identification only**:

   ```bash
   .venv/bin/python -m host.ft2232h_transport --identify
   ```

   This is the first hardware-opening command and is **for the owner to run later**.
   It opens only the fixed serial/channel at 25 kHz, reads RCAP at 0x2A:0x1180 and
   firmware status at 0x2B:0x1200, then closes. It sends register-pointer writes,
   but no waveform commands, OPEN-session command, LOCK, CAPTURE or programming
   operation. Expected capability: RCAP version 1 / 1024 samples / 128 metadata
   bytes, firmware ready=1 and fault=0. Save output and owner image/board provenance.
   No arguments or `--help` only prints help and never opens hardware.
4. Stop on NACK, timeout, USB failure, bad capability/status, unexpected firmware
   session, or non-idle bus. Do not loop the command, raise I²C speed or replay
   waveform requests to diagnose it. Resolve the specific failure first.

After identification succeeds, a separately supervised qualification should:

- Observe SCL/SDA with suitable instrumentation: confirm 25 kHz, open-drain bus
  behavior, pointer repeated START, final NACK/STOP, and receiver inter-edge gaps
  below the runtime target's 120,000-clock timeout (10 ms at nominal 12 MHz).
  PyFtdi's per-byte USB round trips have not been qualified against this limit.
- Persist an owner-chosen nonzero session and sequence before commands. Establish
  OPEN only on known idle firmware, then CAPTURE a 500 kHz tone using
  `Config(178956971,0)`, followed by 1 MHz `357913941`, 2 MHz `715827883`, and the
  documented chirp tuple. Use one Client/transport, new evidence directory each
  time, unchanged bitstream, and exact APPLIED/LOCK/RELEASE acknowledgements.
- Measure actual command/download durations against deadlines and the 60-second
  lease. Do not extend timeouts beyond the existing lease contract to obtain PASS.
  Verify each saved run with `analysis/verify_runtime_capture.py` and retain raw
  double reads, CRC/hash metadata and owner provenance. A read match alone is not
  numerical verification, and HARDWARE_READBACK alone is not provenance.
- Only after a safe recovery method is qualified, exercise deliberate interrupted
  reads, NACK, disconnect and abandoned-lock recovery. Keep these out of the first
  connection test. Stop on any stuck line, stale identity, mismatched data,
  expired-ticket finalization, unexplained command result or uncertain ownership.

Physical acceptance is pending. No GHz/analog RF, phase-noise, bandwidth, complete
chirp verification or production-readiness claim follows from this preparation.

Publication note: owner USB serial and workstation path replaced with placeholders; original report retained locally.
