# Experimental internal I²C diagnostics

**DIAGNOSTIC BUILD — NOT PRODUCTION VERIFIED. No physical test performed.**

Isolated M6.4C.7 variant of M6.4B.2. The original source, bitstream and firmware
are unchanged. Ten saturating event counters and sticky flags are exposed at
0x2A:0x1300–0x133F (`ID27`, version 1), without changing existing capture regions
or the runtime command protocol. The 10 ms watchdog is unchanged.

See the [complete report](../../../reports/milestone6_4c7_internal_i2c_diagnostics.md)
for the binary layout, exact event definitions, limits, results, and proposed
owner-only programming/readback procedure. A reset record uses state 15 because
pre-reset state is not reliably observable at startup. Evidence survives sampled
system reset, but not FPGA configuration or power loss.

From repository root:

```sh
mkdir -p reports/milestone6_4c7
.venv/bin/python fpga/lifcl40/runtime_diagnostic/generate.py
.venv/bin/python -m pytest -q verification/internal_i2c/test_internal.py
.venv/bin/python verification/internal_i2c/run_cross.py
.venv/bin/python -m pytest -q verification/internal_i2c/test_bank.py verification/internal_i2c/test_reader.py
.venv/bin/python fpga/lifcl40/runtime_diagnostic/build.py
```

The cross-check/reader evidence test consumes logs from the preceding simulation
runs. Results go to `reports/milestone6_4c7/`; the build goes only to
`build/lifcl40/runtime_diagnostic/diagnostic.bit`. Baseline runtime artifacts must
be present so the builder can enforce preservation and firmware equality. The
existing LLVM/RISC-V firmware build and Yosys/nextpnr-nexus/Project Oxide tools
are required. Do not edit the three generated copies directly; change the
observation-only generator and rerun verification for any new variant.

`scripts/read_internal_i2c_diagnostics.py --help` is inert. Only explicit
`--execute --output NEW_FILE` opens USB and reads the diagnostic bank twice for
consistency. Never run it against an unknown image or after a bus-ownership error.
There is no automatic retry, bus clear, reprogramming, scan or waveform command.
