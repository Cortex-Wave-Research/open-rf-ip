# Milestone 6.3B: CPU-configured physical I/Q capture

**Physical prefix verification PASS:** 1,024 samples match Python exactly, with
zero I/Q/control-flag mismatches and zero alignment offset. The owner reports
successful programming, D3 ON / D4 OFF and FT2232H channel-B I²C acquisition.
Offline tools validate saved data; programming and LED observations remain
owner provenance, not tool authentication. See the [final milestone report](../../../reports/milestone6_3b_cpu_capture_preparation.md)
and [public evidence/reproduction instructions](../../../reports/milestone6_3b/README.md).
Only the first 1,024 of 10,000 samples were physically captured. Simulation files
named `simulated_*` are separate evidence and must not be presented as hardware data.

## Integration and reuse

```mermaid
flowchart LR
    ROM[Unchanged board_demo firmware] --> CPU[Unchanged VexRiscv system]
    CPU --> WB[Existing DBus adapter and Wishbone CSR]
    WB --> DSP[Existing compact chirp and NCO]
    DSP -->|I/Q, valid, start, end| RAM[Existing capture_store: 1024 records]
    RAM --> MUX[Read data selection]
    CPU -->|Mailbox and bus fault| STATUS[CP63 identity/status]
    STATUS --> MUX
    MUX --> I2C[Existing capture_i2c]
    I2C --> USB[Onboard FT2232H channel B]
```

All production waveform, Wishbone, CPU integration and canonical VexRiscv RTL
are reused without edits. The existing 6.3A firmware is also unchanged. Capture
has no feedback into waveform control and no bus-master function. The CPU
executes ROM instructions and configures the existing CSR bank through Wishbone.

`cpu_capture_top.sv` contains only startup reset and the open-drain SDA pad.
`cpu_capture_core.sv` composes the CPU system, the unchanged
[`capture_store.sv`](../capture/capture_store.sv) and
[`capture_i2c.sv`](../capture/capture_i2c.sv), plus width/error checking and
read-only identity/status. `cpu_capture_sim.sv` resolves the open-drain bus
explicitly for both simulators. A separate test exercises the actual board top.

The old [`read_capture.py`](../capture/read_capture.py) decodes RFC1 unchanged.
[`read_capture_v2.py`](../capture/read_capture_v2.py) also supports RFC1 and
delegates to that decoder. Both remain usable for offline decoding; neither
checks CPU identity. The new [`read_cpu_capture.py`](read_cpu_capture.py) reuses
the existing pure decoder and the same two-byte pointer, repeated START,
64-byte chunks and double-read strategy, while requiring the CP63 status window.
No CPU command, capture-rearm command or waveform-control register is exposed
over I²C.

## Numerical and capture contract

| Property | Value |
|---|---|
| Clock | Nominal native 12 MHz, no PLL |
| Profile | Compact: 32-bit phase, 10-bit LUT address, signed 14-bit I/Q |
| Start word | `0x0AAAAAAB` = 178956971 |
| Signed step | `0x0000D1B7` = +53687 |
| Chirp length / repetition | 10000 samples / enabled |
| Capture | First 1024 consecutive valid samples from first valid `chirp_start` |
| Initial phase / comparison offset | Zero / zero |
| End markers in captured prefix | All zero; sample 9999 is outside the prefix |
| First record | `(0, 8191, 0, 1, 1, 0)` |
| Last record | `(1023, 4425, 6893, 1, 0, 0)` |

At nominal 12 MHz, configured tuning-word endpoints are approximately
500000.000931 Hz and 1999847.453088 Hz. The earlier standalone capture uses
step **53692 (`0xD1BC`)**; its reference settings must not be substituted.
The model uses `W[k]=(start+k*step) mod 2^32` and pre-increment phase
`P[k]=(k*start+step*k*(k-1)/2) mod 2^32` for the first chirp. The unchanged
[`ChirpModel`](../../../models/python/chirp.py) and independent numerical LUT
model generate expectations without reading RTL constants or captured values.

The CPU system sign-extends compact outputs to 18 bits. The capture wrapper
explicitly extracts bits 13:0 and checks bits 17:14 equal four copies of bit 13
on every valid edge. There is no amplitude scaling, saturation or rounding at
this boundary. A width violation is sticky until reset and prevents acceptance
through the CPU reader.

Let E0 be the edge accepting the engine START pulse. The compact NCO emits
sample 0 after E1. The store sees that registered sample at E2 and writes record
0. It writes record 1023 and asserts done at E1025. Capture is armed from reset,
not from the later success mailbox: the verified simulation observes firmware
success 30 cycles after the first sample. Waiting for that mailbox to arm could
miss the zero-phase first chirp. Subsequent chirps are phase-continuous.

RAM freezes after done; a valid gap during acquisition aborts with sticky error.
Reset clears capture state, not RAM contents; payload is gated until done again.
Only reconfiguration/restart rearms the physical board. The inherited startup
circuit increments its counter four times then releases reset. Because of
registered release, downstream logic samples reset on **five edges**, as checked
in the board-top simulation. This clarifies the earlier 6.3A four-edge wording.

## I²C and board constraints

The retained [`capture.pdc`](../capture/capture.pdc) assigns L13 to the native
clock, F20 to SCL, E20 to SDA, E17 to D3 and F13 to D4, all LVCMOS33. FT2232H
BDBUS0 supplies SCL; BDBUS1/2 share SDA. The onboard connection and JP2/JP1
clock settings are documented in the [Lattice board guide, revision 1.7](https://www.latticesemi.com/view_document?document_id=52807),
sections 5–6 and schematic figures A.3/A.7. No external wires are required for
this established readback path.

Host: **25 kHz**, seven-bit address **0x2A**, explicit URL
`ftdi://ftdi:2232h:FT9G6XG5/2`. The FPGA oversamples SCL/SDA at its system clock.
No clock stretching is implemented. SDA drives zero or releases; the build
audits the final bidirectional pad, its constant-zero data and output enable.
The same established Oxide configuration settings disable persistent hard
I²C/I³C/slave-SPI ownership and hard user-I²C persistence. Pack/unpack checks
the resulting configuration. Internal timing analysis does not measure the
physical I²C rise time, metastability rate or native oscillator frequency.

RFC1 remains 4112 bytes: 16 header bytes plus 1024 little-endian 32-bit records.
Record fields are I[13:0], Q[27:14], valid[28], start[29], end[30], reserved[31]=0.
I/Q use signed two's complement. RAM is 1024×32 bits and maps to two EBRs.

The additional 16-byte window at byte address **0x1100** is:

| Offset | Meaning |
|---|---|
| 0–3 | ASCII `CP63` |
| 4 | Version 1 |
| 5 | bit0 capture done; bit1 capture error; bit2 bus fault; bit3 firmware failure; bit4 width error; bit5 firmware success; bits7:6 zero |
| 6 | Component width 14 |
| 7 | Zero |
| 8–11 | Current firmware mailbox, little endian |
| 12–15 | Zero |

Acceptance requires flags **0x21** and mailbox **0x600D600D**. The reader checks
this before and after two complete RFC1 reads; both status reads and both images
must agree. CP63 identifies the design family, not a cryptographic hash of the
loaded bitstream. Owner programming records supply the load provenance.

D3 ON / D4 OFF means capture done, firmware success and no reported errors.
D4 ON indicates capture, CPU/bus, firmware or width error. These meanings differ
from the earlier 6.3A demo, where D4 indicates waveform activity.

## Reproduce the offline preparation

Run from the repository root. None of these commands accesses hardware:

```sh
.venv/bin/python fpga/lifcl40/cpu_capture/build.py
.venv/bin/python scripts/run_cpu_capture_sim.py --sim verilator --output reports/cpu_capture_checks/verilator
.venv/bin/python scripts/run_cpu_capture_sim.py --sim icarus --output reports/cpu_capture_checks/icarus
.venv/bin/python scripts/run_cpu_capture_sim.py --sim verilator --seed 6303 --output reports/cpu_capture_checks/verilator6303
.venv/bin/python scripts/run_cpu_capture_sim.py --board --output reports/cpu_capture_checks/board
.venv/bin/python -m pytest -q analysis/test_cpu_capture.py fpga/lifcl40/capture/test_format.py
.venv/bin/python scripts/run_verification_signoff.py
.venv/bin/python scripts/run_vexriscv_signoff.py --stage adapter-formal
```

Simulation output directories must be new to preserve prior evidence. The build
records source hashes, firmware instruction audit/reproducibility, exact 1024-word
ROM initialization, generic Yosys checks, mapped RAM/ROM, board pads, routing,
timing, bitstream roundtrip and tool versions in `build/lifcl40/cpu_capture/`.
Strict Verilator `--Wall` uses only the established canonical-CPU waivers.

## Exact owner-supervised physical procedure

These steps are for the owner to execute deliberately. They were **not executed
by the agent**. Programming and even the readback command perform hardware
operations: readback configures FTDI and writes an I²C address pointer. The
preparation task's prohibition on agent hardware writes therefore excludes both.

1. With power off, check the expected LIFCL-40 board, JP2 installed and JP1 open.
   Restore normal board power and mini-USB J2. Close serial/FTDI applications.
   Use JTAG channel A and I²C channel B sequentially, never concurrently.
2. Record the run date, operator, board serial `FT9G6XG5`, board/jumper state and
   the exact image path/hash. Confirm the prepared build has passed:

   ```sh
   sha256sum -c build/lifcl40/cpu_capture/bitstream.sha256
   cat build/lifcl40/cpu_capture/audit.json
   .venv/bin/python -m pip show pyftdi pyusb
   ```

   Expected prepared image hash:
   `9d46b166c9f3ffbd9069760e72de896fc2b101d9f42f1c3e9ac63052681e78fb`.
   PyFtdi 0.57.2 and PyUSB 1.3.1 were present during preparation. No installation
   is part of the build or reader. A missing dependency must be resolved before
   attempting readback.
3. Manually load the **new CPU capture image** into temporary FPGA SRAM:

   ```sh
   sudo bash fpga/lifcl40/openfpgaloader_local.sh -b crosslinknx_evn --ftdi-serial FT9G6XG5 --write-sram build/lifcl40/cpu_capture/cpu_capture.bit
   ```

   Save the programmer output and its exit status. No flash operation is used.
   Wait for completion and confirm D3 ON / D4 OFF. Record the observations. Do
   not run the reader if programming failed or D4 is ON. A dark D3 is not proof
   of a stopped clock; preserve the observation for diagnosis.
4. After the programmer exits, choose a fresh capture name. Run the CPU reader:

   ```sh
   sudo .venv/bin/python fpga/lifcl40/cpu_capture/read_cpu_capture.py --url ftdi://ftdi:2232h:FT9G6XG5/2 --build-audit build/lifcl40/cpu_capture/audit.json --output reports/hardware_capture/cpu_6_3b_run01.csv
   ```

   It must save 1024 samples plus `.bin`, `.status.bin` and `.acquisition.json`.
   The latter pins all evidence hashes and embeds the offline build audit. It
   records `hardware_readback`, not numerical PASS. Do not overwrite old captures
   or substitute standalone capture files. Sudo may create root-owned evidence;
   use a separate writable directory for derived comparison results.
5. Run the exact comparison offline, without sudo or further hardware access:

   ```sh
   .venv/bin/python analysis/verify_cpu_capture.py --capture reports/hardware_capture/cpu_6_3b_run01.csv --output-dir reports/cpu_6_3b_run01_comparison
   ```

   Require exit 0 / `PASS`, 1024 samples, raw/CSV equality, zero I/Q/valid/start/end
   mismatches, zero max/RMS I/Q errors and alignment offset 0. Inspect the first
   and last tuples above. There must be one start marker at index 0, all samples
   valid and no end marker in this prefix. Any malformed input or mismatch is
   a failed physical verification; retain the raw evidence and report.
6. Optionally perform a second read to a fresh `run02` name before reloading or
   powering off. The frozen raw `.bin` and `.status.bin` should match run01.
   Reloading restarts CPU and acquisition; loss of power loses FPGA SRAM/RAM.
   Preserve each load/read record separately.

Physical acceptance requires both the owner's successful load/read observations
and the offline exact comparison. A CP63 signature, LED indication, firmware
success or double-read agreement alone is insufficient. The 1024-sample capture
proves only that prefix for this configuration; it cannot establish physical
end-of-chirp or repeat-boundary accuracy, all configurations, analog/RF behavior,
spectral purity or 400 MHz bandwidth.

If access fails, record the complete error and current USB identity; do not
change drivers, EEPROM or permissions automatically. A missing CP63 identity
usually warrants checking the loaded image and pin ownership. Incomplete/error
status or inconsistent reads must be diagnosed, not accepted with relaxed checks.
