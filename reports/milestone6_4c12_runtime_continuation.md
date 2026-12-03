# M6.4C.12 — Explicit runtime continuation across fresh run directories

**OFFLINE SOFTWARE VERIFICATION PASS. 1 MHz and 2 MHz physical continuation pending.**

No FPGA/USB/FTDI/I²C access, programming, RTL/firmware changes, commit or push
occurred. This report supersedes C11's same-directory continuation instructions;
the original report and physical evidence remain unchanged.

## Observed failure and saved hardware evidence

The owner ran the first 500 kHz capture in
`reports/milestone6_4c11/owner-run-01`. Offline revalidation with the unchanged
`analysis.verify_runtime_capture.verify` reports PASS/HARDWARE_READBACK:
1024 complex samples, generation1, configurationID1, zero I/Q/valid/start/end
mismatches, zero alignment/max/RMS error and matching complete raw reads.
`physical-500khz-recheck.json` here records that fresh computation. Physical
acquisition and loaded-image provenance are owner-reported; comparison of saved
bytes is independently performed offline.

The completed journal contains session64110001, READY, pending=null,
next_sequence4, completed[500], generation1, epoch1. Its last ACK matches saved
RELEASE3. The four recorded write intents are OPEN0/CAPTURE1/LOCK2/RELEASE3.

The failed invocation instead named a fresh `owner-run-02` directory without a
previous-run reference. C11 treated each new root as a new session and required
500 kHz, although it supported later frequencies inside the *same* journal root.
Thus this was a host workflow/interface mismatch, not a rejected FPGA command.

The exact C11 code was saved as `workflow-before.py`. Its frequency guard executes
before `root.mkdir`, `save_state`, lock creation, `await t.open()` and every read
or write. It constructs the adapter first, but that constructor only validates
options and initializes Python state; it neither imports PyFtdi nor starts a
worker or opens USB. Therefore the reported exception path performs no hardware
access, journal creation or command submission. Inspection also found no
`reports/milestone6_4c11/owner-run-02` directory. No directory was deleted.
These findings concern this specific reported invocation/code path; absence of a
file alone is not being used to prove an arbitrary hardware history.

## Updated interface and validation

Only host workflow code changed: `scripts/run_physical_runtime.py` adds
`--previous-run`. Every invocation now requires a fresh `--run-dir`; existing
outputs are rejected before opening a transport, including READY/BLOCKED runs.
The 500 kHz guard remains for initial runs. A continuation must name the previous
successful run and request exactly the next stage. It never sends another OPEN.
The existing Client, transport adapter, public protocol and firmware are unchanged.

Before creating output or opening USB, continuation validates:

- Existing journal, expected schema/image hash, READY and no pending command or
  interrupted `state.tmp`; same explicit nonzero session and acquisition origin.
- Completed stages form the 500/1000/2000 prefix. For n completed stages,
  next_sequence=3n+1, generation=n, epoch=n.
- All predecessor evidence still passes the independent comparator, with fresh
  results equal to saved comparison.json, valid source hashes, raw double-read,
  raw/CSV equality, request/ACK identity, phase0 and exact waveform parameters.
- CAPTURE/LOCK/RELEASE sequences, epochs, CSR sequence1, zero CSR errors and
  applied configuration agree. Last journal ACK equals the saved RELEASE bytes.
- Linked predecessors' journal SHA256 and stage ordering remain unchanged.

A continuation copies only validated operational state into the new journal.
It records the absolute previous directory and its journal SHA256; waveform/raw
files remain in their original directories. Legacy C11 single-directory journals
are accepted by this validator. Preserve the linked directory chain at its
recorded paths; moving it is not an implemented recovery operation.

Existing lock files in all ancestor directories are opened read-only and held
with nonblocking exclusive advisory locks for the invocation. This serializes
cooperating descendants/siblings without modifying previous evidence. It does
not exclude unrelated I²C tools or independently created session roots; the owner
must ensure exclusive physical bus use.

After explicit transport open, but before any command frame, the unchanged
capability/status identification checks RCAP and RT64 ready/no fault/no transport
error/no pending. Continuation requires APPLIED at the previous epoch and reads
RS64 at0x2B:1300. The entire result must equal the previous RELEASE ACK, including
session, sequence and configuration. Reset, stale epoch, another executed command
or mismatched session/configuration stops the workflow before CAPTURE. This is
observed state reconciliation, not cryptographic board authentication or atomic
exclusion of a competing external host.

| Stage | FTW / step | Commands | Resulting generation / configID / epoch |
|---|---|---|---|
| Initial500 kHz | 178956971 / 0 | OPEN0, CAPTURE1, LOCK2, RELEASE3 | 1 / 1 / 1 |
| Continue1 MHz | 357913941 / 0 | CAPTURE4, LOCK5, RELEASE6 | 2 / 4 / 2 |
| Continue2 MHz | 715827883 / 0 | CAPTURE7, LOCK8, RELEASE9 | 3 / 7 / 3 |

All use nominal12 MHz, length10000, repetition/output enabled, phase-zero restart,
signed14-bit I/Q and32-bit accumulator. CAPTURE still performs the firmware-owned
local waveform reset, atomic COMMIT, arm/start and1024-sample completion. No CPU
or FPGA-wide reset or bitstream regeneration occurs between configurations.

Durable session/sequence/pending-frame-before-write, nonoptimized PyFtdi0.57.2
reads, no-pointer status alias polling, bounded deadlines, two complete locked
4112-byte reads, metadata validation, exact-ticket RELEASE and runtime comparator
remain in force. Each run saves its own events/raw replies and capture manifest.
No fixed-configuration M6.3B comparator is used.

## Exact next owner command

Prerequisites: same experimental watchdog image remains loaded; no FPGA reset,
reprogramming, power cycle, other session/command activity or unresolved attempt
since the successful500 kHz run. Session64110001 is taken from the saved owner
journal; do not generate a new session for continuation. Local image SHA remains
`21ce404b8ce75096c0c52afe2aab4396a2250641d1de2795e06c6cf86cbc933e`.
The script verifies the local file hash but cannot authenticate the loaded image.

From repository root, for one owner-supervised1 MHz attempt:

```sh
.venv/bin/python scripts/run_physical_runtime.py --execute \
  --previous-run reports/milestone6_4c11/owner-run-01 \
  --run-dir reports/milestone6_4c11/owner-run-02 \
  --session 64110001 --frequency-khz 1000
```

This command was **not executed** during preparation. `owner-run-02` was absent
at inspection. If it exists when the owner proceeds, stop and inspect it; do not
delete or overwrite it, and do not bypass an unresolved attempt with a new name.

Expected evidence:

```
owner-run-01/                  # preserved original500kHz evidence/journal
owner-run-02/
  state.json                  # links owner-run-01, next_sequence7 after success
  owner.lock
  1000khz/events/              # raw responses and durable command intents
  1000khz/capture/             # original downloaded bytes, metadata, ACKs, CSV
  1000khz/comparison.json      # PASS,1024samples,G2/C4,zero mismatch/alignment
```

Only after1 MHz comparison PASS/HARDWARE_READBACK and journal READY, separately:

```sh
.venv/bin/python scripts/run_physical_runtime.py --execute \
  --previous-run reports/milestone6_4c11/owner-run-02 \
  --run-dir reports/milestone6_4c11/owner-run-03 \
  --session 64110001 --frequency-khz 2000
```

No command automatically schedules the next frequency. Do not rerun500 kHz or
reflash the FPGA to work around continuation errors. The repeating digital
waveform remains active after successful capture; deliberate phase restart on
next CAPTURE is expected. No analog RF or phase-continuous retuning claim.

## Failure policy

Missing/malformed/uncertain/not-PASS prior journals, wrong session/order/sequence,
changed ancestor, or existing output fail before hardware opens. Live status,
epoch or last-result mismatch may involve read-only I²C, but no waveform command.
Once output exists, a later exception marks that new journal BLOCKED and preserves
all returned evidence. Previous journals are never updated by continuation.

NACK, USB disconnect, timeout, malformed status, unknown completion, bad metadata,
expired lock, inconsistent raw reads or numerical FAIL stop immediately. There
is no automatic replay, reconnect, OPEN replacement, STOP, RELEASE, bus clear or
FPGA reset. A write may already have executed even if the host saw an exception.
Keep pending frame/sequence and failure events; do not bypass BLOCKED state by
pointing at an earlier READY ancestor. Recovery requires separate owner review.
Lease expiry does not stop the waveform or validate an interrupted download.

## Offline verification

Existing workflow mock tests were adapted to the explicit fresh-directory API;
none were removed. New `verification/physical_runtime/test_continuation.py`
covers missing previous journal, failed comparison, wrong session, corrupt sequence/
epoch/generation, unresolved/pending state, interrupted journal, bad ACK/raw/image,
FPGA reset, stale live epoch/sequence/config/session, disconnection, malformed
status, existing output, uncertain execution/no replay, ancestor locks and altered
ancestor journals. Whole previous directory hashes are checked after continuations
and failure paths. The original new-directory1 MHz guard remains tested inert.

Real workflow + real Client + real process transport/worker operate against an
explicitly substituted PyFtdi mock, with one persistent fake device across three
fresh runs. All three1024-sample captures compare exactly with Python; generations
1/2/3, configurationIDs1/4/7 and epochs1/2/3 are checked. Ten command frames total,
OPEN once, sequences0..9. Mock records remain SIMULATED; this is software-path
verification, not actual VexRiscv execution or new physical evidence.

Final selected regression: **216 PASS in29.78s**, including the existing100
host/protocol tests and40 focused workflow/read-accounting tests. Earlier focused
runs15PASS5.41s and38PASS15.76s are retained. No failures in these runs.

```sh
.venv/bin/python -m pytest -q verification/runtime/test_protocol.py \
  verification/runtime_capture verification/transport \
  verification/status_framing/test_diagnostics.py verification/physical_runtime
```

Logs and audits are in `reports/milestone6_4c12/`. Legacy tests that rewrite old
simulation logs were not run. No RTL simulation, synthesis, routing, firmware
build or247-test DSP baseline rerun was needed or claimed for this host-only fix.

Preservation manifest pins664 existing files: only the workflow script and its
existing mock test changed intentionally. All other662 files, including original
physical run files, C11/C9 evidence, firmware, DSP/CPU RTL and bitstreams retain
exact hashes. New test/report files are additive. PROJECT_MEMORY.md is updated
locally under its established privacy policy. Prior unrelated changes remain.

Remaining limitations: only500 kHz is physically verified so far; subsequent
frequency changes await the owner. Experimental100 ms watchdog, host scheduling,
electrical recovery after a disconnect, single-owner assumptions and finite
capture-lock lease retain their previous limitations.
