# M6.4C.13 — Physical runtime reconfiguration visualizations

Three owner-operated physical captures independently rechecked **PASS**:
**3,072 complex I/Q samples (6,144 scalar I/Q values)**, zero I/Q and valid/start/end
mismatches, zero mismatched records, zero alignment offset and zero maximum/RMS
error. Two complete raw reads match for every capture. No new hardware operation
was performed to prepare these figures.

## Regenerate offline

From repository root, using the existing NumPy, Matplotlib and Pillow environment:

```sh
.venv/bin/python analysis/plot_physical_runtime.py
```

Optional separate derived output: `--output-dir /tmp/openrf-physical-figures`.
The script creates only its seven PNGs and verification_summary.json; original
acquisitions and prior milestone graphics are never written. All evidence gates
run before plotting. Missing or corrupt files, changed pinned model sources,
inconsistent journals/metadata or nonzero numerical errors raise a clear exception.
No hardware module is opened, no commands issued and no simulated substitute is
permitted. The pure previous-journal validator is reused without calling the
workflow or transport open path.

## Original evidence and exact configurations

| Capture root under reports/milestone6_4c11 | Nominal label | FTW | Calculated frequency (Hz) | G / C / epoch |
|---|---|---:|---:|---|
| owner-run-01/500khz/capture | 500 kHz | 178956971 | 500000.0009313226 | 1 / 1 / 1 |
| owner-run-02/1000khz/capture | 1 MHz | 357913941 | 999999.9990686774 | 2 / 4 / 2 |
| owner-run-03/2000khz/capture | 2 MHz | 715827883 | 2000000.0009313226 | 3 / 7 / 3 |

Frequencies are calculated from acknowledged tuning words at **nominal12 MHz**,
not measured oscillator frequencies. Exact rational frequencies are in the JSON.
All captures use step0, length10000, repeat/output enabled, phase0, signed14-bit
I/Q and32-bit accumulator. This is constant-frequency operation through the
existing zero-step chirp engine. Each dataset contains only the first1024 samples.
Time is index/12 MHz: last sample at85.25 µs,1024 sample slots occupy85.333333 µs.
No sample-clock calibration is present in the evidence.

The plotter discovers each acquisition by its manifest and validates its actual
metadata instead of inferring configuration from the directory name. It reads
all journal/event JSON and raw responses, source manifests, CSV, CAPTURE/APPLIED,
LOCK/RELEASE request/response pairs and before/after metadata. The established
comparator checks CRCs, hashes, identities, phase contract, flags and exact values.
A second NumPy unpack independently decodes every RFC1 little-endian record and
14-bit signed I/Q field and cross-checks the established decoder. A fresh
ChirpModel produces1024 reference records using unchanged nco_lut/nco numerical
models; no RTL LUT or captured amplitude is reused as reference. Integer
subtraction supplies error statistics. No offset search, normalization, smoothing,
interpolation or omitted measurements are used to obtain PASS.

## Figures (all 2400 × 1350 PNG)

1. `fig01_physical_runtime_frequencies.png`: common-time three-panel I/Q display,
   contiguous samples0–95. Markers are real FPGA samples; thin lines connect
   neighboring samples as guides, not analog reconstruction.
2. `fig02_hardware_vs_python.png`: separate I/Q panels for each frequency,
   samples0–47, hollow physical markers and thin dashed independent reference.
   Legends sit outside the waveform region.
3. `fig03_iq_constellations.png`: all1024 samples per tone, equal I/Q axes. Stars
   mark sample0; repeated points overlap. Lower panel shows unwrapped atan2(Q,I)
   over samples0–47, derived from quantized digital codes, not accumulator telemetry
   or analog EVM/phase-noise measurement.
4. `fig04_numerical_error.png`: all1024 integer I/Q errors per tone, with explicit
   ±1-code scale, per-frequency maximum/RMS/mismatch/alignment results and total.
5. `fig05_runtime_configuration_timeline.png`: recorded order, session64110001,
   generations1/2/3, configurationIDs1/4/7 and command sequences. Spacing is ordinal,
   never elapsed time. Available journal filesystem mtimes are labeled as such;
   **no acquisition timestamps were recorded**. Copying files may change mtimes.
6. `fig06_engineering_summary.png`: platform, runtime architecture, representative
   I/Q overlays, experimental100 ms watchdog and verified numerical totals.
7. `fig07_linkedin_fpga_runtime.png`: publication-ready landscape infographic;
   three real physical I/reference overlays, prominent frequencies, architecture,
   totals and explicit qualifications.

Frequency colors are teal500 kHz, blue1 MHz and orange2 MHz (brighter matching
hues on dark slides). I/Q channels use distinct marker/line styles. The complex
sample count counts each I/Q pair once, not each channel or the redundant raw read.

## Provenance and continuity limitations

All three original manifests state HARDWARE_READBACK. Owner reports describe the
same experimental100 ms watchdog image with SHA256
`21ce404b8ce75096c0c52afe2aab4396a2250641d1de2795e06c6cf86cbc933e`.
The same image hash occurs in acquisition profiles and journals. Linked journal
hashes, unchanged session64110001, command sequences0..9, and live preflight last
ACKs matching prior RELEASE responses support the reported continuous session.
OPEN appears once; configuration epochs increment once per intentional local
waveform reset. There is no observed unexpected epoch transition in these events.

These are not cryptographically authenticated hardware identities or an
independent continuous programming/reset audit. No-reflash/single-loaded-image
statements are qualified as **owner-reported and consistent with saved records**.
The data alone cannot prove absence of all intervening hardware activity. File
mtimes are not acquisition times or I²C timing measurements. Only the captured
digital FPGA path is verified; no full10000-sample run, analog RF, spectral purity,
400 MHz bandwidth,8 GHz carrier or universal watchdog qualification is claimed.

## Quality checks

The plotter ran successfully after layout refinement. Every PNG passed Pillow
format, dimensions and integrity checks. All seven figures were visually
inspected; the initial infographic headline overlap was corrected and waveform
legends moved outside plotted data. Changed layouts were reviewed again.
The existing100 runtime host/protocol tests passed (0.33s). No RTL simulation,
synthesis, firmware build or hardware access was needed or claimed.

`verification_summary.json` records recomputed comparisons, integer aggregate
statistics, exact frequency calculations, original paths, complete input SHA256
inventory, plotting-script hash, output PNG hashes and provenance limitations.
Task-level preservation hashes and logs are in the parent directory. Original
captures, prior images, production RTL, firmware and bitstreams remain unchanged.

## Public release reproduction scope

The full plotter above requires locally retained owner journals/event responses,
which are excluded for privacy. A fresh clone can independently reproduce every
numerical result using the byte-identical [public evidence](../../../examples/physical_runtime/README.md).
The published figures and original verification summary remain byte-identical.
See the [release report](../../milestone6_4c13_physical_runtime_release.md) for
current physical status; historical preparation reports retain their original
pending statuses.

## Optional conceptual overview

[![Conceptual runtime overview](fig08_combined_runtime_overview.png)](fig08_combined_runtime_overview.png)

The separately supplied combined poster is retained unchanged at **1672 × 941**,
not 2400 × 1350. It is an optional conceptual engineering illustration, outside
the original seven-figure numerical hash inventory. Its illustrative waveform
and architecture elements are not numerical verification evidence. No-reflash
wording is qualified by the owner-reported provenance described above. The
publication inventory records its actual dimensions and hash; none of the seven
verified images is replaced or regenerated.
