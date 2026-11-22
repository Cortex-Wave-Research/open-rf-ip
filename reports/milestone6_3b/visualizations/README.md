# Physical CPU capture graphics

Regenerate offline from the repository root:

```sh
.venv/bin/python analysis/plot_cpu_capture.py
```

Requires the existing NumPy, Matplotlib and Pillow environment. No hardware,
firmware build or FPGA configuration is involved. Optional --capture,
--comparison-dir and --output-dir select paths. Use a separate output directory.
The script overwrites only derived graphics/audit on rerun and rejects changed
input hashes relative to an existing visualization audit.

Inputs are reports/hardware_capture/cpu_6_3b_run01.csv plus its BIN, status and
acquisition sidecars, and reports/cpu_6_3b_run01_comparison/. The established
compare() validator checks raw/CSV equality, hashes and CPU status. The plotter
requires hardware_readback provenance, matching saved comparison JSON/CSV and
unchanged audited build sources. Expectations are freshly generated through
expected_rows(), the independent ChirpModel and numerical LUT, never from RTL
constants or measured amplitudes. Configuration: start 178956971, step 53687,
length 10000, repeat enabled, 32-bit phase, signed 14-bit I/Q, nominal 12 MHz.

- fig01_fpga_vs_python_iq.png: complete capture and samples 0–47 zoom for I and Q.
- fig02_fmcw_chirp.png: captured I/Q overlays, calculated full tuning trajectory,
  and unsmoothed frequency estimated from adjacent physical complex samples.
- fig03_numerical_error.png: exact signed-integer differences at all 1024 indices;
  zero errors with an explicit nondegenerate vertical scale.
- fig04_linkedin_fpga_verification.png: navy engineering presentation, actual
  samples 0–95 shown prominently, architecture and metrics for the full capture.

All four files are 2400 × 1350 pixels. Physical measurements use markers;
dashed Python connections are visual guides between discrete reference samples,
not added measurements. No resampling, interpolation or amplitude normalization.
The exact integer comparison has zero I/Q/valid/start/end mismatches, zero maximum
and RMS I/Q error, and offset zero. Rendering checks compare plotted arrays to
validated CSV values. A generated, local visualization_audit.json pins inputs, models and PNG hashes.
The published [SHA256SUMS](../SHA256SUMS) pins the original evidence and PNGs;
the local audit is excluded because it contains absolute workstation paths.

Frequency estimate: angle(z[k+1] * conj(z[k])) * Fs / (2*pi), with z=I+jQ.
It is assigned to interval start k under the pre-increment phase contract. All
1023 adjacent intervals are shown without smoothing. LUT phase and amplitude
quantization produce ripple; this is not FPGA-versus-Python error. Frequency and
time use nominal Fs, not an independently measured clock. Only samples 0–1023
(0–85.25 µs) were captured. The full 10000-sample frequency ramp is calculated,
not a full physical measurement. No analog RF, spectrum or phase-noise claim.
Physical acquisition provenance rests on the saved hardware manifest and owner's
report; the plotting script does not contact the device or attest programming.

Validation: script ran successfully, all PNGs passed Pillow integrity/dimension
checks and were visually inspected after layout refinement. Existing comparator
and parser suite: 45 passed. Original evidence hashes remained unchanged.

Publication includes the unchanged original capture sidecars and comparison
files at the input paths above, so regeneration works from a public checkout.
For a fresh derived output without altering published graphics:

```sh
.venv/bin/python analysis/plot_cpu_capture.py --output-dir reports/cpu_capture_regenerated_figures
```

See [owner provenance](../README.md) for the distinction between owner-reported
programming and automatically verified numerical results.
