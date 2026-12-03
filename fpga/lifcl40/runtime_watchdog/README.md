# M6.4C.9 experimental watchdog correction

**EXPERIMENTAL WATCHDOG BUILD — NOT PRODUCTION VERIFIED. Physical retest pending.**

Isolated fork of the C7 internal diagnostic image, motivated by the owner-provided
C8 counter evidence of an actual TX watchdog expiry. The original B2 and C7 source
and bitstreams remain untouched. The public runtime command and capture protocols,
firmware, DSP/CPU, 25 kHz I²C, native 12 MHz clock and pins are unchanged.

Default inactivity limit: 1,200,000 clocks (100 nominal ms), a 21-bit counter.
Supported signed 32-bit integer parameter range: 1..12,000,000 clocks. A constant
guard rejects other values; counter width is max(1,clog2(N)), terminal value N−1.
100 ms is an experimental test value, not a production USB latency guarantee.
Recovery still releases SDA, clears the in-progress write and returns to IDLE.

ID27 retains its 0x2A:0x1300 address, 64-byte layout and all field offsets, with
version **2** at offset 4: the existing u32 idle field at offset 0x28 now carries
all 32 bits instead of reserving its upper 15 bits. Old C7 version-1 evidence is
still decoded by `scripts/read_watchdog_diagnostics.py`. The original C7 reader
correctly rejects version 2 and is preserved. No waveform command ABI changed.

From repository root, offline:

```sh
mkdir -p reports/milestone6_4c9
.venv/bin/python fpga/lifcl40/runtime_watchdog/generate.py
.venv/bin/python verification/watchdog/run.py --sim icarus
.venv/bin/python verification/watchdog/run.py --sim verilator
.venv/bin/python -m pytest -q verification/watchdog/test_parameters.py verification/watchdog/test_watchdog_reader.py
.venv/bin/python fpga/lifcl40/runtime_watchdog/build.py
```

Reader evidence tests consume the saved simulation logs and original owner C8
records. Build requires the existing baseline artifacts for preservation checks;
firmware is rebuilt separately and checked byte-identical. Generated source copies
must be regenerated and reverified after any generator edit. New image:
`build/lifcl40/runtime_watchdog/watchdog.bit`. No build script programs hardware.

See the [report](../../../reports/milestone6_4c9_watchdog_correction.md) for policy
alternatives, RTL diff, exact results, limits and conditional owner procedure.
