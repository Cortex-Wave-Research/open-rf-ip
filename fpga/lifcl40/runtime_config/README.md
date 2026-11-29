# Runtime communication demonstration — M6.4B.1

Offline implementation for LIFCL-40-9BG400C, nominal 12 MHz. This image has **not
been programmed or physically verified**. The separate M6.3B image is unchanged.

The new composition uses the canonical VexRiscv core, CPU memory/Wishbone adapter,
compact controlled chirp, and legacy capture modules without edits. The CPU boots
idle and polls a new mailbox. Firmware is the sole waveform CSR writer. STOP and
RESTART reset only the waveform/control subsystem; RESTART deliberately resets
phase. The command target is 0x2B; the existing capture target remains 0x2A on the
same open-drain SDA pin. All internal state is in the sample-clock domain.

See [frozen protocol](../../../docs/runtime_protocol.md) for byte layout, CRC,
session/retry rules, mailbox addresses and errors. See the local
[milestone report](../../../reports/milestone6_4b1_runtime_communication.md) for
results and limitations. Reports/build products remain ignored by existing policy.

## Reproduce without hardware

Run from the repository root, using the existing LLVM, Verilator, Icarus,
Yosys, nextpnr-nexus and Project Oxide installations:

```sh
.venv/bin/python scripts/build_runtime_firmware.py
.venv/bin/python -m pytest -q verification/runtime/test_protocol.py analysis/test_cpu_capture.py
.venv/bin/python scripts/run_runtime_sim.py --sim verilator --output reports/runtime-rerun-verilator
.venv/bin/python scripts/run_runtime_sim.py --sim icarus --output reports/runtime-rerun-icarus
.venv/bin/python fpga/lifcl40/runtime_config/build.py
```

Simulation evidence directories must be new. Both simulators execute the actual
runtime firmware and compare every waveform edge against independent Python
models. Firmware ROM is read from the build directory; build it before simulation.
The full build performs strict lint, generic/mapped synthesis, routing, timing,
pack/unpack/repack, ROM/pin/capture-memory audits. Packing creates a local file;
none of these commands opens a hardware device or programs a board.

`host/runtime_protocol.py` provides pure offline request/result/status codecs;
it has no USB dependency or connection function. A future host client must
serialize transactions and reconcile timeouts using the same session and sequence.

The first 1,024-sample capture freezes until global reset. It does not follow
subsequent waveform commands. Dynamic capture rearm, generation metadata and
download locking are M6.4B.2 work. Do not feed arbitrary runtime captures to the
fixed-configuration M6.3B validator or label old RAM as a new waveform.
