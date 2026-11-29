# Runtime capture profile (M6.4B.2)

This is an additive, offline-tested candidate profile. It does not replace the
M6.3B physical image or the M6.4B.1 runtime image. No hardware operation is part
of the build or tests below. Final gate status is recorded in
`reports/milestone6_4b2_runtime_capture.md`.

Protocol: `docs/runtime_capture_protocol.md`, extending `docs/runtime_protocol.md`.
The production CPU, waveform/control cores, capture store and capture I²C target
are imported unchanged. `runtime_capture_core` connects a separate capture owner
and a separate runtime firmware image to the existing CPU peripheral interposer.

## Reproduce offline

From the repository root, with the existing environment/toolchain:

```bash
.venv/bin/python scripts/build_runtime_capture_firmware.py
.venv/bin/python -m pytest -q verification/runtime_capture/test_capture_protocol.py verification/runtime_capture/test_evidence.py verification/runtime_capture/test_client.py verification/runtime/test_protocol.py
.venv/bin/python scripts/run_capture_session_sim.py --sim verilator --output reports/milestone6_4b2/session-v-new
.venv/bin/python scripts/run_capture_session_sim.py --sim icarus --output reports/milestone6_4b2/session-i-new
.venv/bin/python scripts/run_runtime_capture_sim.py --sim verilator --output reports/milestone6_4b2/cpu-v-new
.venv/bin/python scripts/run_runtime_capture_sim.py --sim icarus --output reports/milestone6_4b2/cpu-i-new
.venv/bin/python scripts/run_runtime_capture_recovery_sim.py --sim verilator --output reports/milestone6_4b2/recovery-v-new
.venv/bin/python scripts/run_runtime_capture_recovery_sim.py --sim icarus --output reports/milestone6_4b2/recovery-i-new
.venv/bin/python fpga/lifcl40/runtime_config/build_capture.py
```

Evidence output directories must be new. Simulation uses an accelerated 10 ns
system-clock period; metadata describes the target's nominal 12 MHz clock.
Frequency words, phase progression and captured integers are unchanged by this
simulation time scaling. No analog frequency is measured.

`build_capture.py` builds only in `build/lifcl40/runtime_capture/`: firmware,
strict lint, generic and mapped synthesis, place/route, timing, bitstream packing,
unpacking, repacking and audit. It never opens hardware. Its resulting
`runtime.bit` is a candidate for a separate owner-supervised milestone.

## Host API

`host.runtime_capture_client.Client` accepts an injected asynchronous transport.
It contains no USB imports. Supply `write(address,pointer,data)`,
`read(address,pointer,count)`, `sleep(seconds)`, `now()` and an explicit
`evidence_kind`. Every transport operation must have its own finite I/O deadline.
The cocotb transport is in `verification/runtime_capture/runtime_cocotb.py` and
always reports `SIMULATED`.

```python
client = Client(transport, session=persisted_nonzero_u64, next_sequence=1)
await client.identify()
await client.command(Op.OPEN)
await client.acquire(Config(178956971, 0), unique_run_directory)
# Same running FPGA image and CPU, another phase-zero capture:
await client.acquire(Config(357913941, 0), another_unique_directory)
```

Persist the bound session and sequence between reconnects. Do not run concurrent
clients. If acknowledgement times out, use `retry()` for the identical frame;
do not send a different command at the same sequence. If a download is interrupted,
all downloaded bytes remain provisional: recover the I²C bus if necessary, then
restart the complete two-read acquisition under a valid lock. A known current
lock can be released with generation/configuration ID/ticket; an abandoned lock
expires after 60 nominal seconds. Expired tickets can never finalize a download.
The client intentionally does not silently unlock after an uncertain failure.

An ACKed read interrupted while the target drives SDA low may need nine SCL
pulses with master SDA released, followed by STOP. This is transport recovery,
not waveform reset. The owner must qualify the eventual physical adapter's
recovery implementation separately; there is no physical adapter in this profile.

## Verify saved evidence offline

```bash
.venv/bin/python analysis/verify_runtime_capture.py PATH_TO_NEW_RUN --output PATH_TO_NEW_COMPARISON
```

The verifier checks hashes, command/metadata/session/generation associations,
lock finalization, complete matching raw reads and exact independent reference
samples. It never searches for an alignment offset. JSON and derived CSV go into
a new comparison directory. A successful simulated result stays `SIMULATED`.
A `HARDWARE_READBACK` label still needs owner acquisition provenance; numerical
agreement cannot authenticate a physical device.
