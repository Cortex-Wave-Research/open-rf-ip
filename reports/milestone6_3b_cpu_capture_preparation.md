# Milestone 6.3B — Physically verified CPU-controlled FMCW generator

**PASS: 1,024 physical digital I/Q samples match the independent Python model
exactly.** The owner reports successful manual SRAM programming of the CPU capture
image, D3 ON / D4 OFF and successful FT2232H channel-B I²C acquisition. These
owner observations provide provenance; they were not independently authenticated
by the comparison tool. No hardware access occurred during publication.

The original comparison still says `physical_validation: owner provenance required`.
That field is preserved. See [owner provenance and evidence](milestone6_3b/README.md)
for the supplied observations, hashes, public evidence inventory and offline commands.
The original acquisition records numerical comparison as not yet performed because
comparison happened afterward; the embedded build audit likewise describes its
earlier offline scope. Neither historical field invalidates the subsequent exact
comparison, nor should either be rewritten as a programming attestation.

This report retains the completed preparation results below and adds final physical
acceptance. The filename is retained for existing references. The publication
includes the previously uncommitted 6.3A support files needed by this architecture.

## Physical acceptance and visualizations

Acquisition timestamp: `2026-11-22T14:03:04.813512+00:00` (saved host timestamp).
Board identity: CrossLink-NX evaluation board, FT2232H serial `FT9G6XG5`.
The owner identifies the loaded image as `build/lifcl40/cpu_capture/cpu_capture.bit`,
SHA256 `9d46b166c9f3ffbd9069760e72de896fc2b101d9f42f1c3e9ac63052681e78fb`.
Programming SUCCESS and LED states are owner-reported; no programmer transcript
or independently measured programming time is supplied in this public archive.
Jumper positions remain procedural requirements, not newly reported observations.

Automatically checked from the original saved files:

| Check | Physical result |
|---|---|
| Captured records | 1,024; raw RFC1 / CSV equality PASS |
| CPU identity / mailbox | CP63 / `0x600D600D`; flags `0x21` |
| I / Q mismatches | 0 / 0 |
| Valid / chirp-start / chirp-end mismatches | 0 / 0 / 0 |
| Mismatched records / alignment offset | 0 / 0 |
| Maximum absolute I / Q error | 0 / 0 codes |
| RMS I / Q error | 0 / 0 codes |

The independent unchanged Python chirp/LUT models regenerate the exact configured
sequence; no fitting, alignment search, interpolation or captured-value reference
is used. All statistics come from integer comparison of the physical files.
Only samples 0–1023 of a 10,000-sample repeating chirp were captured, spanning
0–85.25 µs at nominal 12 MHz. End/repeat behavior is simulated, not measured by
this physical prefix. No analog RF, spectral purity, phase noise, 400 MHz bandwidth,
or oscillator calibration claim follows.

The [four publication graphics](milestone6_3b/visualizations/README.md) are
2400 × 1350 PNGs: I/Q overlay and zoom, FMCW programmed/phase-derived frequency,
exact integer error, and the Open RF IP engineering presentation. The full sweep
is explicitly calculated; only the captured prefix supplies physical measurements.
`analysis/plot_cpu_capture.py` regenerates them offline with provenance, saved
comparison and source-hash gates. Publication reruns and historical build/signoff
results are distinguished in [the evidence summary](milestone6_3b/README.md).

## Result and integration

The new board-only wrapper taps the actual registered I/Q and markers of the
unchanged `openrf_vexriscv_system`, compact chirp profile. It retains the existing
6.3A firmware, memory system, CPU/DBus/Wishbone/CSR chain and numerical engine.
No sample emulation, host bus master or CPU sample-processing loop was added.

The unchanged `capture_store` captures 1024 consecutive samples from the first
valid/start pair and freezes; `capture_i2c` reads the original RFC1 image through
FT2232H channel B. The wrapper explicitly checks the 18-to-14-bit sign extension.
A separate CP63 status window at 0x1100 adds CPU identity/mailbox/error checks
without altering the original RFC1 format, transport or decoder. The new host
reader requires success before/after two matching image reads. The existing
RFC1 reader and RFC1/RFC2 reader both decode the simulated image identically.

Firmware configuration remains start `0x0AAAAAAB`, signed step `0x0000D1B7`
(53687), length 10000, repeat enabled. The older standalone capture uses 53692;
the new reference explicitly uses the CPU firmware values. Independent
`ChirpModel`/numerical LUT source is unchanged. All I/Q and valid/start/end fields
are compared exactly with reset phase zero and alignment offset zero.

The first compact sample appears one edge after START acceptance. The store
writes each registered sample on the next edge. The full integrated test records
START acceptance at cycle 3040, sample zero at 3041, firmware success at 3071,
and capture done at 4065 (zero-based cycles, eight test reset edges). This
demonstrates why arming on the later mailbox would miss the first chirp.
The actual board wrapper independently passes 20010 exact samples and checks
five downstream reset edges: four counter increments plus registered release.
The prior 6.3A memory wording of four reset edges did not count that release edge.

## Preparation verification (recorded earlier; not rerun for publication)

| Check | Result |
|---|---|
| Verilator integrated capture, seed 6302 | 2 cocotb tests PASS |
| Icarus integrated capture, seed 6302 | Same 2 tests PASS |
| Verilator integrated capture, seed 6303 | Same 2 tests PASS |
| Actual board top, Verilator seed 6302 | 1 test PASS; 20010 exact samples; five reset edges |
| New comparator/reader plus existing RFC1 parser tests | 45 pytest cases PASS in 0.30 s |
| Existing full verification signoff | PASS; 247 baseline tests in 120.64 s, strict lint, reset stress, cross-simulation, 133 formal assertion instances, 49 covers, frozen hashes |
| CPU DBus/Wishbone adapter formal | PASS; 8 assertions by induction at depth 5; all 6 covers reachable |
| New board strict Verilator lint | PASS, zero residual warnings |
| Yosys generic pre-map and Nexus synthesis | Both `check -assert` PASS |
| nextpnr route/timing, native 12 MHz | PASS |
| Oxide pack/unpack/repack | PASS; bitstreams byte-identical |
| Preservation audit | All 206 pre-existing inventoried files byte-identical |

Integrated tests check CPU request ownership, Wishbone completions and every-edge
CSR state against the existing independent model. They check 20010 consecutive
waveform samples, reset after 137 partial-capture samples, reset during an I²C
pointer transaction, reset/reboot recovery, wrong-address NACK, range/boundary
reads, and RAM freeze while the CPU waveform continues across many repeats.
Two complete 4112-byte images are read through simulated serial transactions,
not by exporting capture RAM directly. Header/status reads use 240 system clocks
per I²C half-bit (25 kHz at a 12 MHz system clock). Full image reads use 20 clocks
per half-bit to stress faster readback and bound runtime. Physical electrical
timing is not simulated. Existing capture gap-error/flag tests also reran in the
247-test baseline.

All complete result JSON, CSR transcripts, raw capture, status bytes and CSV bytes
are identical between both simulators and both Verilator seeds. Per-field
mismatch counts, maximum/RMS I/Q error and alignment offset are all zero.
First tuple `(index,I,Q,valid,start,end)`: `(0,8191,0,1,1,0)`.
Last: `(1023,4425,6893,1,0,0)`. Exactly one start at zero; all valid; all end zero.
Simulated raw image SHA256:
`bc8d8cd001d69d7036428936994def0962585547283667eed778e9a4a1fbbd9d`.
These bytes are **simulation evidence only**.

Comparator tests reject corrupted status and reserved bits, inconsistent double
reads, byte/CSV tampering, missing/duplicate/reordered records, wrong columns,
invalid flags, per-component single-code errors, incorrect end markers, shifted
I/Q and the previous standalone physical capture. CLI mismatch and missing-raw
cases return exit 1 and preserve FAIL/REJECTED reports. Outputs refuse overwrites.

Commands and evidence:

```sh
.venv/bin/python fpga/lifcl40/cpu_capture/build.py
.venv/bin/python scripts/run_cpu_capture_sim.py --sim verilator --output reports/milestone6_3b/verilator
.venv/bin/python scripts/run_cpu_capture_sim.py --sim icarus --output reports/milestone6_3b/icarus
.venv/bin/python scripts/run_cpu_capture_sim.py --sim verilator --seed 6303 --output reports/milestone6_3b/verilator-seed6303
.venv/bin/python scripts/run_cpu_capture_sim.py --board --output reports/milestone6_3b/board
.venv/bin/python -m pytest -q analysis/test_cpu_capture.py fpga/lifcl40/capture/test_format.py
.venv/bin/python scripts/run_verification_signoff.py
.venv/bin/python scripts/run_vexriscv_signoff.py --stage adapter-formal
.venv/bin/python analysis/verify_cpu_capture.py --capture reports/milestone6_3b/verilator/simulated_cpu_1024.csv --output-dir reports/milestone6_3b/simulated-comparison
```

The three readers were additionally run with offline `--input`, with fresh output
directories `legacy-rfc1-decoder`, `legacy-decoder` and `offline-reader`. No `--url`
or programmer command was executed. Cross-result comparison is recorded in
[cross_simulation.json](milestone6_3b/cross_simulation.json).

## Prepared implementation

Image: `build/lifcl40/cpu_capture/cpu_capture.bit`.
SHA256: `9d46b166c9f3ffbd9069760e72de896fc2b101d9f42f1c3e9ac63052681e78fb`.

| Item | Measured offline result |
|---|---|
| Device | LIFCL-40-9BG400C |
| Timing constraint | 12 MHz |
| Routed Fmax estimate | 108.2016907 MHz |
| Derived internal setup margin | +74.0913336 ns |
| OXIDE_COMB / OXIDE_FF | 4315 / 1552 |
| EBR | 3: one DP16K waveform ROM, two PDPSC16K capture RAMs |
| RAMW / DCC / SEIO33_CORE | 160 / 1 / 5 |
| Firmware | 143 audited RV32I instructions, 572 payload bytes, 4096-byte ROM |
| CPU ROM initialization | All 1024 words equal the audited firmware hex |

Firmware binary SHA256 remains
`1d302c3c8c43f8717cdc9a3dcf27ce7fc2f5cb942cfda6626b8648e6f9e8e1a6`;
ROM hex SHA256 remains
`a3ca76b2d511bb6437c54e393ed2ce2809cedfdf498f37b361a59662069dfc56`.
The canonical VexRiscv hash remains
`0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c`.
Old 6.3A image hash `6fe18e84…7941a` and standalone capture hash
`16b03150…3f67e` were rechecked and preserved in the full hash inventory.

Actual routed pins are L13 clock, F20 SCL, E20 SDA, E17 D3 and F13 D4, all
LVCMOS33. SDA is bidirectional, with constant-zero output data and variable
enable. Hard configuration-port release settings survive packing/unpacking.
These agree with the retained board PDC and the [Lattice board guide](https://www.latticesemi.com/view_document?document_id=52807).

Versions: Verilator 5.032, Icarus 12.0, Yosys 0.52 fee39a3284,
nextpnr-nexus 0.11.1-31-g3edea68e, prjoxide 0.1, Clang/LLVM 21.1.8,
LLD 22.1.8. Python package inspection found PyFtdi 0.57.2 and PyUSB 1.3.1.
No package or tool was installed.

Yosys retained its existing CSR shadow-array lowering warning, its generic
tristate-support warning at the board SDA pad, and ABC's combinational-network
notice. Final mapped/routed pad structure is explicitly audited. No warning was
suppressed; project-owned Verilator RTL remains strict, with only the existing
narrow canonical-CPU waivers. The timing estimate covers internal synchronous
paths, not asynchronous I²C electrical timing or measured oscillator accuracy.

## Development failures and recovery

The first structural audit incorrectly required three DP16K cells. Mapping
actually produced one DP16K ROM and two PDPSC16K RAMs. The new auditor was fixed
to assert those exact types and capture instance names; no RTL change was needed.
Initial audit/build logs are retained. No numerical or functional test failed.

A daemon restart interrupted tool-session visibility during the build. Recovery
saved the available intermediate artifacts and restarted the offline build; an
older invocation was still finishing and rejected an intervening audit-source
change at the source-preservation gate. It is not counted as a pass. The final
build invocation completed exit 0 with matching source hashes, independent audit,
complete route/pack artifacts and the image hash above. Recovery history is
recorded separately; no hardware action was involved.

## Files and owner handoff

Implementation files: eight files under `fpga/lifcl40/cpu_capture/`
(`cpu_capture_core.sv`, `cpu_capture_top.sv`, `cpu_capture_sim.sv`, `sources.py`,
`build.py`, `audit.py`, `read_cpu_capture.py`, `README.md`),
`analysis/verify_cpu_capture.py`, `analysis/test_cpu_capture.py`,
`scripts/run_cpu_capture_sim.py`, and
`verification/lifcl40/{cpu_capture_cocotb,cpu_capture_board_cocotb}.py`.
Production RTL, canonical CPU, independent models and firmware remain unchanged
during finalization. Compact evidence and graphics are included; large build
intermediates and private history stay local.

The complete owner procedure, expected status, new image load command, readback
command, comparison command and failure handling are in
[cpu_capture/README.md](../fpga/lifcl40/cpu_capture/README.md#exact-owner-supervised-physical-procedure).
Readback itself configures FTDI and writes an I²C pointer, so it is deliberately
left to the owner along with programming. Required evidence is the load hash/log,
operator/jumper/LED observations, raw/CSV/status/acquisition files and a zero-error
offline comparison. CP63 alone does not attest the exact loaded image hash.

Milestone 6.3B is closed for the verified physical prefix and configuration.
Before implementing Milestone 6.4, specify the runtime command/transport interface,
configuration validation, atomic COMMIT and behavior while busy/repeating. The
current repeat mode remains busy until reset; do not assume live reconfiguration
or a stop command exists. Preserve this evidence as the regression baseline and
define acceptance tests before extending the control demonstration. No 6.4
implementation is part of this publication.
