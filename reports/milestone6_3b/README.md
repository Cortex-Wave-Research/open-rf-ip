# Milestone 6.3B — physical FPGA verification evidence

Milestone 6.3B is complete for the tested digital prefix/configuration: **1,024
physical samples match independent Python exactly**. See the [milestone report](../milestone6_3b_cpu_capture_preparation.md)
for architecture, recorded verification/build results and limitations, and the
[capture guide](../../fpga/lifcl40/cpu_capture/README.md) for the owner-supervised procedure.

## Owner provenance

The owner supplied the following observations in the milestone finalization
request on 2026-11-22. This is a record of their report, not an automated attestation:

- Board: Lattice CrossLink-NX evaluation board, FT2232H serial `FT9G6XG5`.
- Manually programmed `build/lifcl40/cpu_capture/cpu_capture.bit`: SUCCESS.
- Identified image SHA256: `9d46b166c9f3ffbd9069760e72de896fc2b101d9f42f1c3e9ac63052681e78fb`.
- Physical LEDs: D3 ON; D4 OFF.
- FT2232H channel B I²C readback succeeded; 1,024 samples retrieved.

The acquisition manifest records host UTC time `2026-11-22T14:03:04.813512+00:00`,
25 kHz I²C, address 0x2A, matching double reads, CP63 identity and mailbox
`0x600D600D`. Offline validation checks that record, hashes, raw/CSV equality and
numerical agreement. CP63 is not cryptographic authentication of the programmed
image. A programmer transcript, observed programming timestamp and explicit
jumper observations were not supplied for this archive. JP2 installed / JP1 open
remain the documented operating requirements.

The original comparison's `physical_validation: owner provenance required` is
preserved. The observations above supply the owner portion of provenance without
claiming the comparator authenticated them. Acquisition-time `numerical_comparison:
NOT_PERFORMED` and build-time `physical_validation: NOT_PERFORMED` likewise remain
unaltered historical fields; the subsequent comparison is PASS.

## Published evidence

Original files are included directly, byte-for-byte; no redaction was necessary:

- [Physical CSV](../hardware_capture/cpu_6_3b_run01.csv), [RFC1 raw image](../hardware_capture/cpu_6_3b_run01.bin), [status bytes](../hardware_capture/cpu_6_3b_run01.status.bin), [acquisition manifest](../hardware_capture/cpu_6_3b_run01.acquisition.json).
- [Original numerical result](../cpu_6_3b_run01_comparison/comparison.json) and [all comparison records](../cpu_6_3b_run01_comparison/comparison.csv).
- [Build audit](build-audit.json), [baseline signoff](signoff_results.json), [adapter formal](adapter_formal_results.json), [cross-simulator summary](cross_simulation.json), and compact simulator result/run records under `verilator/`, `icarus/`, `verilator-seed6303/`, `board/`.
- [Four 2400 × 1350 graphics and regeneration guide](visualizations/README.md).
- [SHA256SUMS](SHA256SUMS), relative to the repository root, pins these evidence files and images.

Board serial and acquisition timestamp are retained as necessary provenance.
Compiler versions may include upstream compiler-build paths such as `/checkout`;
these are not owner home directories or secrets. Simulation and physical raw
payloads happen to be identical because both exactly implement the same configured
sequence; their acquisition manifests remain distinct. No simulated waveform is
substituted for a physical measurement.

Large bitstreams/netlists/logs, simulator intermediates, tool caches, environments,
private project memory and local visualization audits are intentionally excluded.
Build scripts reproduce the FPGA implementation offline; the tested image hash is
preserved, but no bitstream binary is distributed. Tool-version-dependent rebuilds
must be audited anew before any separately authorized physical use.

The existing root ignore rules are deliberately retained because the verification
baseline freezes them. Only the explicitly reviewed report files are tracked;
all other generated reports remain ignored. `reports/.gitattributes` preserves
new evidence bytes without changing the frozen root attributes.

## Reproduce validation without hardware

From the repository root, use the existing Python environment (NumPy, Matplotlib,
Pillow and pytest; the normal development requirements include Matplotlib and its
Pillow dependency). All evidence is available in the public checkout; no local
bitstream or FPGA connection is required:

```sh
sha256sum -c reports/milestone6_3b/SHA256SUMS
.venv/bin/python analysis/verify_cpu_capture.py --capture reports/hardware_capture/cpu_6_3b_run01.csv --output-dir reports/cpu_capture_recheck
.venv/bin/python analysis/plot_cpu_capture.py --output-dir reports/cpu_capture_regenerated_figures
.venv/bin/python -m pytest -q analysis/test_cpu_capture.py fpga/lifcl40/capture/test_format.py
```

Choose a fresh comparison output directory on each run. Plotting verifies the
original saved comparison, acquisition provenance and embedded build-source hashes
before independently generating reference samples. Neither command invokes USB.

Finalization checks actually rerun: comparator/parser suite **45 passed**; original
physical comparison reproduced byte-identically; all four PNGs regenerated
byte-identically, validated with Pillow and visually reviewed. Original physical
files and published comparison were unchanged. Production/frozen hashes (151
baseline files, 170 protected files and 206 pre-capture files) passed. Register
map generation check, source syntax, shell syntax and repository whitespace
checks passed. An isolated export containing only the intended public files
also passed SHA256SUMS, physical comparison, figure regeneration and all 45
regression cases (0.29 s); no private build or evidence files were required.

Previously executed preparation results were reviewed, not rerun as new builds:
247-test baseline signoff, strict lint, randomized reset and Verilator/Icarus replay,
133 formal assertions / 49 covers; adapter 8 assertions / 6 covers; capture
simulation in both simulators and two Verilator seeds; actual board-top simulation;
Yosys generic/Nexus synthesis, nextpnr routing/timing and Oxide roundtrip. The
recorded final route uses 4315 COMB, 1552 FF and 3 EBR, Fmax estimate 108.201691 MHz
and +74.091334 ns internal setup margin against 12 MHz. Build/source hashes,
original route report, image hash and byte-identical repack were rechecked offline.
No synthesis, routing, bitstream generation or hardware access was performed
for publication. These estimates are not measured maximum hardware clock rates.

## Coverage and next milestone

Configuration: start 178956971, signed step 53687, length 10000, repeat enabled,
32-bit phase, signed 14-bit I/Q, nominal 12 MHz. All five fields (I, Q, valid,
chirp-start, chirp-end) have zero mismatches, mismatched records 0, alignment offset
0, maximum absolute I/Q error 0 and RMS I/Q error 0. First tuple is
`(0,8191,0,1,1,0)`; last is `(1023,4425,6893,1,0,0)`.

Only the first 1,024 samples are physical evidence. The full chirp, end/repeat
boundary, arbitrary runtime configurations, calibrated oscillator frequency,
analog RF, spectral purity, phase noise and 400 MHz bandwidth are not verified by
this capture. Plotted full-sweep frequency is programmed/calculated; the separate
prefix estimate uses unsmoothed adjacent physical I/Q phases and includes LUT
quantization ripple.

Next: Milestone 6.4 — Runtime Waveform Configuration. Start with a command and
state-transition specification, retaining the Wishbone shadow/atomic-COMMIT ABI.
Define safe behavior while busy/repeating (currently reset is required to abort),
then independent-model and negative-case tests. No 6.4 implementation is included.
