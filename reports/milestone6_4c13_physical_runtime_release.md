# Milestone 6.4C — Physical Runtime FPGA Waveform Reconfiguration

## 1. Executive Summary

**PHYSICAL DIGITAL FPGA RUNTIME RECONFIGURATION VERIFIED.** Three owner-operated
captures (500 kHz, 1 MHz, 2 MHz) contain 3,072 complex samples / 6,144 signed
component values. Every I/Q value and valid/start/end flag matches the independent
Python model exactly. No reported FPGA reprogramming occurred between captures.
That continuity is owner-reported and consistent with saved session/acknowledgment
records, not an independently authenticated continuous programming audit.

## 2. FPGA Architecture

Ubuntu uses FT2232H channel B at 25 kHz I²C. Address 0x2B accepts versioned runtime
commands into a mailbox. The existing VexRiscv processor validates and applies
complete configurations through Wishbone and atomic CSR COMMIT. The unchanged
compact NCO/chirp produces signed 14-bit digital I/Q. Capture RAM holds 1,024
records; address 0x2A provides metadata and locked readback. Two raw reads,
identity checks and explicit RELEASE precede evidence acceptance. The independent
Python comparison executes offline. The CPU controls the waveform; it is not the
sample-generation datapath. Production DSP, CPU RTL, firmware and CSR ABI remain
unchanged by this release.

## 3. Development Background

Earlier milestones verified compact/high-purity NCO and chirp cores, added a
VexRiscv/Wishbone control plane, and physically captured the CPU-configured M6.3B
chirp prefix. M6.4A/B established runtime commands, firmware-controlled local reset,
atomic configuration, rearm, generation metadata and download locking in simulation.
The B2 results (22,528 complex comparisons across Icarus/Verilator and the 247-test
baseline) are historical offline results, not additional physical measurements.

C1–C6 prepared the transport and investigated framing/NACK failures. C7 added an
isolated read-only internal diagnostic bank. Owner C8 counters established that
the 10 ms watchdog expired in TX before the first status byte completed, with no
additional sampled reset. The electrical cause of the inactivity remains unknown.
C9 introduced a separately built, correctly sized, parameterized 100 ms watchdog.
Its status test passed physically; C11 disabled optimized PyFtdi reads after an
offline reproduction of extra queued byte operations. C12 added explicit fresh-run
continuation, and C13 revalidated all three physical captures and prepared figures.
The original runtime and diagnostic bitstreams were preserved.

## 4. Physical Test Configuration

| Parameter | Value |
| --- | --- |
| Device | Lattice CrossLink-NX LIFCL-40-9BG400C evaluation board |
| Host | Ubuntu / FT2232H channel B / PyFtdi 0.57.2, nonoptimized reads |
| Clock | Nominal 12 MHz; no independent frequency calibration |
| Format | Signed 14-bit I/Q, 32-bit phase accumulator |
| Capture | First 1,024 of 10,000 configured samples |
| Constant-frequency mode | Zero-step repeating chirp; output enabled |
| Restart | Local waveform reset, phase zero per configuration |
| I²C watchdog | Experimental 1,200,000 clock cycles / nominal 100 ms |

| Label | Applied tuning word | Calculated frequency at nominal clock (Hz) |
| --- | ---: | ---: |
| 500 kHz | 178956971 | 500000.0009313226 |
| 1 MHz | 357913941 | 999999.9990686774 |
| 2 MHz | 715827883 | 2000000.0009313226 |

Owner-reported image: `build/lifcl40/runtime_watchdog/watchdog.bit`, SHA256
`21ce404b8ce75096c0c52afe2aab4396a2250641d1de2795e06c6cf86cbc933e`.
The local image hash and recorded acquisition profiles agree. This identifies the
file, not a cryptographically authenticated loaded FPGA. Generated bitstreams and
large tool intermediates are excluded; source/build procedures are included.

## 5. Physical Verification Results

| Frequency | Complex samples | Generation | Config ID | I / Q mismatches | Flags | Alignment |
| --- | ---: | ---: | ---: | --- | --- | ---: |
| 500 kHz | 1,024 | 1 | 1 | 0 / 0 | 0 | 0 |
| 1 MHz | 1,024 | 2 | 4 | 0 / 0 | 0 | 0 |
| 2 MHz | 1,024 | 3 | 7 | 0 / 0 | 0 | 0 |
| Total | 3,072 | — | — | 0 / 0 | 0 | 0 |

Every capture: PASS / HARDWARE_READBACK, zero mismatched records, maximum absolute
I/Q error [0,0], RMS [0.0,0.0], and exact equality of both raw reads and decoded CSV.
Each prefix contains 1,024 valid flags, one start at index 0 and no end flag
(the end at index 9,999 lies outside the capture). Original evidence hashes and
C13 image hashes were rechecked before publication; original files were not edited.

## 6. Runtime Reconfiguration

One owner-selected session begins with OPEN sequence 0. CAPTURE/LOCK/RELEASE
sequences are 1/2/3, then 4/5/6, then 7/8/9. Successful acknowledgments identify
configuration IDs 1/4/7 and capture generations 1/2/3. Linked predecessor journals
and live last-result reconciliation support continuity. CAPTURE performs the
firmware-owned local waveform reset, atomic COMMIT, arm/start and completion wait.
It does not reset VexRiscv or replace FPGA configuration memory.

Each invocation handles one frequency and requires the previous PASS before the
next. Errors preserve a BLOCKED journal; there is no blind command replay, implicit
reset or reconnect. The workflow retains bounded transaction/download deadlines
and a 60-second capture-lock lease. No configuration-latency measurement or
uninterrupted phase continuity is claimed. Journal file mtimes are not acquisition
timestamps. See [continuation procedure](milestone6_4c12_runtime_continuation.md).

## 7. Numerical Comparison

The established runtime comparator validates manifest hashes, protocol CRCs,
request/applied configuration, generation/session identity, lock/release ticket,
metadata consistency, phase-zero semantics, record count and raw/CSV equality.
The independent `models/python/chirp.py`, `nco.py` and `nco_lut.py` regenerate
samples from acknowledged tuning words. Integer subtraction checks every sample
and flag at offset zero, without normalization, smoothing or alignment search.
C13 additionally independently unpacks RFC1 records with NumPy and reconciles the
full locally retained journal/event chain.

[Public evidence](../examples/physical_runtime/README.md) includes byte-identical
raw records, CSV, protocol metadata/acknowledgments, manifests and comparison
reports. No USB serial, private path or operational session journal is published.
A numeric protocol session identifier remains in raw frames because CRC/association
validation needs it; it is not an authentication credential. Full continuity audit
and original plotting entry point require retained private journals. A fresh clone
can reproduce exact numerical comparisons using the included public dataset, but
cannot independently reproduce the private operational-history audit.

## 8. Engineering Figures

The seven numerical/engineering PNGs below are unchanged verified 2400 × 1350
images. Their SHA256 values remain in the original
[verification summary](milestone6_4c13/visualizations/verification_summary.json).

### Runtime frequency reconfiguration

[![Runtime frequency reconfiguration](milestone6_4c13/visualizations/fig01_physical_runtime_frequencies.png)](milestone6_4c13/visualizations/fig01_physical_runtime_frequencies.png)

Three captured digital I/Q waveforms on a common nominal time axis.

### Physical FPGA versus Python

[![Physical FPGA versus Python](milestone6_4c13/visualizations/fig02_hardware_vs_python.png)](milestone6_4c13/visualizations/fig02_hardware_vs_python.png)

Physical samples overlaid with independently computed Python references.

### Digital I/Q constellations

[![Digital I/Q constellations](milestone6_4c13/visualizations/fig03_iq_constellations.png)](milestone6_4c13/visualizations/fig03_iq_constellations.png)

Captured signed 14-bit digital codes; no analog modulation-quality claim.

### Exact numerical verification

[![Exact numerical verification](milestone6_4c13/visualizations/fig04_numerical_error.png)](milestone6_4c13/visualizations/fig04_numerical_error.png)

All 3,072 complex records have zero integer error and zero flag mismatches.

### Runtime configuration timeline

[![Runtime configuration timeline](milestone6_4c13/visualizations/fig05_runtime_configuration_timeline.png)](milestone6_4c13/visualizations/fig05_runtime_configuration_timeline.png)

Recorded command order, generations and configuration IDs; spacing is not elapsed time.

### Engineering verification dashboard

[![Engineering verification dashboard](milestone6_4c13/visualizations/fig06_engineering_summary.png)](milestone6_4c13/visualizations/fig06_engineering_summary.png)

Verified digital-path totals and the experimental watchdog architecture.

### Runtime verification infographic

[![Runtime verification infographic](milestone6_4c13/visualizations/fig07_linkedin_fpga_runtime.png)](milestone6_4c13/visualizations/fig07_linkedin_fpga_runtime.png)

Summary of owner-operated physical captures with explicit provenance qualifications.

## 9. Limitations

Digital FPGA verification only; nominal 12 MHz rather than calibrated timing.
Only 1,024 samples per configuration, not complete 10,000-sample sweeps. No analog
RF output, physical SFDR, phase noise, 400 MHz bandwidth or 8 GHz carrier was
measured. The watchdog remains experimental; arbitrary host/USB pauses, electrical
bus recovery and production reliability are not qualified. Same-image continuity
is owner-reported and supported by records, not independently authenticated.

Historical C9 offline implementation: strict lint, synthesis, routing, packing
roundtrip and audit PASS; 13,994 combinational cells, 7,175 flip-flops, four EBRs,
160 RAMW, estimated Fmax 81.572723 MHz and +71.074334 ns setup margin at 12 MHz.
These reports were reviewed, not rebuilt during publication. Experimental source
is isolated under `fpga/lifcl40/runtime_watchdog/`; canonical production cores
remain unchanged. [Build audit](milestone6_4c9/build-audit.json).

For a fresh build, run the B2 `fpga/lifcl40/runtime_config/build_capture.py`, then
C7 `fpga/lifcl40/runtime_diagnostic/build.py`, then C9
`fpga/lifcl40/runtime_watchdog/build.py`, using the documented open-source toolchain.
The latter builds require prior artifacts to audit preservation/firmware equality.
Rebuilt identity must be checked; different tool versions may produce different
bitstreams. No publication command accesses hardware.

Public transport preparation now takes the explicit owner URL from
`OPENRF_FTDI_URL` (format `ftdi://ftdi:2232h:OWNER_SERIAL/2`) instead of embedding
a board serial. Set it before any future owner-operated hardware invocation;
leaving the placeholder does not select the first connected board. Do not execute
historical hardware commands merely to reproduce the offline results.

## 10. Next Milestone

**Milestone 6.5 — Runtime FMCW Chirp Verification** is planned: owner-supervised
runtime chirp configurations, bounded capture/readback and exact independent
comparison, with explicit capture coverage and watchdog qualification. No M6.5
implementation or hardware work was performed in this release.

### Publication checks

Fresh local selected regression: 255 PASS (30.54 s). The same suite passed in
an isolated public-only export: 255 PASS (30.64 s), including the real host
client/process-adapter path with mocked PyFtdi and synthetic image fixtures. Two
new inert-import/device-selection tests also passed. All three public datasets
independently reproduced the saved exact PASS reports. Original owner input
hashes, seven numerical image hashes, protected production files and all three
bitstreams were checked unchanged. The seven C9 FPGA source/build files still
match the recorded build-source hashes. No FPGA build, full 247-test baseline
or new RTL simulation was rerun for publication.

The [optional combined poster](milestone6_4c13/visualizations/fig08_combined_runtime_overview.png)
is included unchanged at its actual 1672 × 941 resolution, as a conceptual
overview only. It is outside the seven verified numerical figures and is not
used to establish sample agreement. No image was regenerated.

Source changes made specifically for public reproducibility: board URL selection
uses the explicit OPENRF_FTDI_URL environment variable; mock workflow tests use
a synthetic image identity rather than requiring an ignored bitstream; saved
simulator reader tests use compact extracted protocol fixtures; physical C8
reader tests use clearly identified public response-only copies. Raw sample
evidence and original local diagnostic records remain unchanged. Historical
reports retain their original milestone statuses, with owner serial/workstation
paths replaced only in publication documentation. Original documents and memory
are backed up locally. No production RTL, firmware or numerical model changed.

For the focused software suite after installing requirements-dev.txt and
host/requirements-ft2232h.txt:

```sh
python -m pytest -q verification/runtime/test_protocol.py verification/runtime_capture verification/transport verification/status_framing/test_diagnostics.py verification/physical_runtime verification/internal_i2c/test_reader.py verification/watchdog/test_watchdog_reader.py
```

Other historical RTL simulation runners write logs under reports/. Use an isolated
checkout with new build/report directories to avoid overwriting retained logs.
The C7/C9 README commands explain simulator/build ordering. Installing optional
PyFtdi dependencies or running the mock suite does not access USB.

Final public-only export regression, including the two new URL tests: **257 PASS in 30.54 s**. All three included public datasets also independently reproduced their exact saved PASS reports in that export.
