# Milestone 6.4B.2 — runtime capture and configuration provenance

**Milestone 6.4B.2: OFFLINE VERIFIED — PHYSICAL RUNTIME VERIFICATION NOT PERFORMED.**

Publication checkpoint: see [publication record](milestone6_4b2/publication/README.md)
for the selected public evidence, fresh checkpoint checks and local-only artifacts.
The implementation results below are the historical pre-publication record;
references to no commit/push and the baseline HEAD describe that original run.

Status: **OFFLINE VERIFIED**. All required simulation, numerical, regression,
synthesis, routing, 12 MHz timing, packing and preservation gates passed.
**No physical validation, hardware access, programming, commit or push occurred.**
Machine-readable final gate audit: `milestone6_4b2/offline_signoff.json`.

## Architecture and preservation

The baseline is master at `34fdd8a233282df7633eec7b379020163212693a`.
All existing uncommitted M6.4A/B.1 work is preserved. The B.2 design is a separate
profile, not an overwrite of the verified physical-capture image:

```text
0x2B command I²C → mailbox → original VexRiscv → original Wishbone/CSR
                                               ↓ local waveform reset + COMMIT
                                      original chirp controller/NCO
                                               ↓ I/Q + flags
                     capture_session → original capture_store RAM
                                               ↓
                     original 0x2A readback ← frozen metadata
                                               ↓
                     serialized host client → independent Python comparison
```

`runtime_system.sv`, canonical CPU, CPU memory/bus subsystem, production CSR and
DSP, original capture store/I²C target, M6.3B firmware/evidence, and all independent
Python models remain unchanged. The original B.1 files also remain unchanged.
`capture_command_i2c.sv` and `capture_command_mailbox.sv` are separate copies with
constant-index per-bank writes replacing variable part-select write muxes. The
latter also exposes capture-MMIO bus faults through the existing sticky fault
view. It does not change old command/result encodings. New selection logic in
`runtime_capture_core.sv` routes only peripheral subpage 0x200 to the capture owner.

## Frozen protocol and ownership

The complete wire and MMIO contract is in `docs/runtime_capture_protocol.md`,
written before implementation. OR64/RS64/RT64 version 1 and existing commands
1–7 remain unchanged. Added commands are CAPTURE=8, LOCK=9, RELEASE=10 and
ABORT_CAPTURE=11. New errors are LOCKED=14, STALE_CAPTURE=15, LOCK_EXPIRED=16,
CAPTURE_ERROR=17. Existing RFC1 data and older evidence decoding are unchanged.

A full CAPTURE request validates before side effects, begins a new generation,
resets only waveform/control state, applies and reads back the complete CSR
configuration, commits, arms the capture, starts the waveform and waits for
completion. APPLIED follows all 1,024 samples and metadata publication. Neither
CPU nor mailbox nor I²C is reset. The phase discontinuity is intentional: every
capture is the first phase-zero prefix of a freshly restarted chirp. Constant
frequency uses zero chirp step. Length must be at least 1,024 and output enabled.

Metadata RC64 is 128 bytes at 0x2A:0x1200, with explicit little-endian fields,
CRC32, capture generation, bound session, accepted configuration command sequence,
actual CSR commit sequence, waveform reset epoch, confirmed parameters, initial
phase, count, completion/error status, firmware mailbox and numerical widths.
The 32-word metadata RAM is not reset; a complete written mask plus publication
bit prevents partial or uninitialized reads. Old completed samples and metadata
survive subsequent waveform-only changes. A newer requested configuration never
relabels old data. A new accepted BEGIN deliberately invalidates the previous
capture; a later execution error does not restore it. Invalid requests never BEGIN.

The new MMIO page is 0x40020200–0x400202FF; its complete register table is in the
contract. Expected semantic races return action error codes, not permanent bus
faults. Unsupported MMIO accesses still generate sticky faults.

## Download locking and failure recovery

A lock pins exact generation/configuration IDs; its ticket is the LOCK request
sequence in the existing bound session. Held locks reject rearm and capture abort.
The 720,000,000-cycle lease expires after 60 nominal seconds. Expiry revokes the
ticket; it never implicitly starts capture or overwrites RAM. Only a subsequent
explicit accepted BEGIN can replace it.

Data is provisional until RELEASE atomically validates generation/configuration/
ticket and succeeds. An expired or replaced ticket cannot finalize matching reads.
The client checks metadata before/after and downloads the entire RFC1 image twice;
it never combines partial reads. Its download deadline is ten seconds, below the
lease, and transport I/O must itself be bounded. A host disconnect can therefore
be recovered without permanent capture lock. The session token must be retained;
losing it still needs the separate global recovery allowed by B.1.

An abandoned read after master ACK can leave the target driving SDA low. A mere
attempted STOP is then insufficient. The simulated transport explicitly releases
master SDA, clocks nine cycles and issues STOP before restarting a full read.
This changes no legacy RTL. Physical transport bus recovery remains to be qualified.

## Firmware and host implementation

Separate `firmware/runtime_capture/control.c` uses the existing RV32I build and
link conventions. It retains commands 1–7 and the last-frame retry cache, adds
capture and lock commands, and polls completion with a 4,096-iteration bound.
Hardware additionally bounds an acquisition to 120,000 clocks. No blocking
capture wait can permanently stop command service. The main mailbox service loop
is intentionally continuous. Local reset clears phase and CSR but preserves CPU,
command ownership, capture RAM (unless explicitly rearmed) and serial state.

The reproducible image contains 3,404 code bytes and 304 bytes of BSS in the
existing 4 KiB ROM / 1 KiB CPU RAM layout. Stack and code are kept in the existing
memory architecture; no processor or firmware baseline image is overwritten.
Compiled disassembly review finds a deepest direct call chain main → reply → crc
of 192 + 160 + 16 = 368 stack bytes, leaving 352 bytes between BSS and stack in
this image. This is a static call-graph review, not a dynamic high-water test; see
`milestone6_4b2/firmware-stack-review.json` and the archived disassembly.

`host/runtime_capture_protocol.py` supplies the extension codec without changing
the B.1 codec. `host/runtime_capture_client.py` serializes commands, tracks sequence,
requires terminal acknowledgement, retains unresolved requests for identical
retry, acquires/finalizes locks, preserves both binary reads and metadata, and
writes a new run directory. It contains no hardware-access imports. The injected
cocotb transport is explicitly SIMULATED. Physical transport is not implemented
or claimed qualified by this offline milestone.

`analysis/verify_runtime_capture.py` validates file hashes, request/acknowledgement
and lock-release identities, metadata CRC/ranges, complete matching RFC1 reads,
and optional raw/CSV equality. It instantiates the unchanged independent
`ChirpModel` from acknowledged metadata, with phase zero and alignment zero.
All I/Q/valid/start/end differences use integers; maximum and RMS errors are
reported. No alignment fitting, interpolation or altered captured samples are
used. Numerical PASS cannot authenticate hardware acquisition.

## Verification evidence and failure history

Evidence directory: `reports/milestone6_4b2/`. Tests and logs are retained,
including unsuccessful runs. Final gate results follow; earlier failures are
retained and are not counted as passing signoff runs.

- Strict Verilator lint: PASS (`lint-initial.log`).
- Firmware reproducibility/build: PASS (`firmware-build.log`).
- Capture owner tests: clean Verilator and Icarus passes; rearm, sample count,
  incomplete metadata publication, gap/watchdog errors, lock ownership, stale
  ticket rejection, expiry and recovery.
- Host/protocol tests: 100 PASS (`host-tests-signoff.xml`).
- Existing production baseline: 247 PASS (`baseline.xml`), 217.18 seconds.
- Legacy parser/capture checks: 40 PASS (`legacy-parser.xml`).
- Existing CPU-capture Verilator and Icarus: two PASS each, both processes exited zero.
- Focused CPU abort/duplicate recovery: clean PASS on both simulators; two extra
  configurations (500 kHz, length 1024 one-shot; 2 MHz start, step 53687, length
  2048 repeating), 2,048 samples per simulator observed directly in capture RAM.
  These are additional simulation checks, not additional serial downloads.
- Repeated runtime CPU Verilator and Icarus: clean PASS on both, nine exported
  captures / six distinct configurations / 9,216 samples per simulator, zero
  mismatches. Elapsed simulation runs: 541.71 s Verilator, 2498.44 s Icarus.
- Cross-simulator audit: PASS; raw samples, metadata and checked acknowledgements
  match byte-for-byte (`cross-simulator.json`). Both processes exited zero.
- Final offline signoff: PASS; 265 preserved files unchanged, with PROJECT_MEMORY.md
  the sole intentionally updated starting file. Original M6.3B and B.1 bitstreams
  also retain their hashes. Git remains on master at the baseline commit.

The first owner-unit run passed assertions but Verilator exited -11 during
shutdown; it is not a clean pass. Explicit clock coroutine cleanup yielded a
clean rerun. No native backtrace established the precise crash cause.
The first full Verilator run compared eight captures successfully but failed its
interrupted-read scenario: attempted STOP after ACK did not reliably release the
target. The test transport now performs bus clear before retry. The original log
remains in `cpu-verilator-01`. A Python test-module basename collision and an
existing-output-path test failure were also preserved and corrected. No later
PASS is used to erase these earlier failures.

## Scenario coverage

The main test executes actual RV32I firmware through serial I²C, never a mocked
configuration controller. One boot/image serves the entire sequence. The two
simulators run the same test source; all exported acquisitions are SIMULATED.

| Requirement | Exercise and assertion |
|---|---|
| A–C: approximately 500 kHz, 1 MHz, 2 MHz | Zero-step configurations, exact 1,024 I/Q and flag comparisons for each |
| D: original FMCW chirp | Start 178956971, step 53687, length 10000, repeat |
| E: different step | Step -12000, length 4096; signed arithmetic checked against Python |
| F: different duration | Length 1024, step 12345, one-shot; end flag at sample 1023 |
| G: repeated configuration | Same CPU/ROM/global reset interval throughout all commands |
| H: completed capture rearm | Generations increment across the eight initial downloaded captures |
| I: protected download | CAPTURE rejected LOCKED; samples and metadata remain unchanged |
| J: invalid configuration | CRC-valid frame with zero length reaches firmware, is rejected, preserves old data |
| K: interrupted command | 23-byte partial frame followed by STOP; no generation/configuration change |
| L: interrupted download | ACKed partial read, explicit bus clear, then complete read matches protected data |
| M: stale configuration ID | LOCK rejection and independent saved-evidence identity rejection |
| N: stale generation ID | LOCK rejection and independent saved-evidence identity rejection |
| O: timeout/recovery | Explicit lease/watchdog counter fault injection, expired RELEASE rejected, good capture after firmware TIMEOUT |
| P: repeated recovery | Final complete serial capture after error paths, no sticky CPU/peripheral fault |
| Additional abort coverage | Real CPU rejects ABORT while locked, accepts it after release, and captures correctly afterward |

The capture-owner unit test separately checks natural expiry with shortened
parameters, incomplete metadata publication, valid gaps and rearm after errors.
Host tests exercise download deadlines, unresolved-command serialization, waiting
for mailbox availability before identical retry, file preservation, CRC/schema/
phase/identity failures and numerical corruption. These host unit fixtures are
explicitly synthetic and are not counted as CPU-generated sample evidence.

Main serial test: six distinct parameter tuples, nine downloaded acquisitions,
9,216 complex samples per simulator. Focused recovery test: two additional tuples,
two capture-RAM observations, 2,048 complex samples per simulator. The latter
are direct RAM observations rather than host downloads. Final totals are 11,264 complex samples per simulator: 22,528 across both
simulator executions, all exact. This comprises 18,432 serial-download samples
and 4,096 additional direct-RAM samples across the two simulators. These are
repeated offline scenarios, not independent physical measurements.
Repeated reads and cached retries are not counted as additional unique captures.
The main sequence also executes an unexported duplicate-command probe; its command
idempotence/generation is checked, but it is not counted as another numerical
acquisition. The focused test checks duplicate-capture RAM contents explicitly.

No full new formal proof, long-duration soak, or elapsed 60-second physical lease
experiment is claimed. Lease/watchdog fault injection is testbench-only: the RTL
contains no host-accessible bypass. Legacy B.1 full CPU signoff is recorded prior
milestone evidence, not a newly rerun full B.1 suite; its 48 codec regressions,
unchanged source hashes and the original CPU-capture tests are checked here.

## Resource investigation and build gates

B.1 baseline: 16,323 combinational cells, 6,331 FF, 3 EBR, 160 RAMW;
69.700981 MHz estimated Fmax and +68.986333 ns derived setup margin at 12 MHz.
The preserved synthesis JSON and mapped-name attribution show:

| Group | FF | LUT4 | WIDEFN9 | Other memory |
|---|---:|---:|---:|---|
| Command I²C snapshots/staging | 2,116 | 2,693 | 598 | none |
| Mailbox/inbox/result banks | 2,631 | 1,683 | 971 | none |
| CPU core | 558 | 537 | 146 | 32 DPR16X4 |
| CPU memory/ROM/bus | 188 | 3,050 | 590 | 128 DPR16X4 |
| Waveform/control | 750 | 757 | 105 | one DP16K |
| Capture sample store | 13 | 26 | 0 | two PDPSC16K |

These are reliable counts for retained cell-name groups, but optimized logic may
move or merge; they are not isolated marginal costs or a hierarchy-preserving
synthesis experiment. In particular, 4,747 FF belong to command snapshots and
mailbox banks. The CPU firmware ROM mapped to logic, not an additional EBR. CPU
RAM and register file used distributed RAM. This explains much of B.1's increase
without blaming the waveform datapath.

B.2 uses constant-index writes in its separate command-bank copies to reduce
variable write muxes and an inferred metadata RAM rather than another reset
register bank. Mapped B.2 packed utilization is 13,370 COMB / 6,674 FF / 4 EBR / 160 RAMW,
after successful routing. Compared with B.1 this is -2,953 COMB, +343 FF
and +1 EBR. Metadata mapped to one PDPSC16K. CPU ROM logic increased with the
larger program (3,907 LUT4 / 698 WIDEFN9 in the CPU-memory name group). The
command-bank mux reductions offset that growth and the new capture controller.
Full name-group counts are in `milestone6_4b2/resource_attribution.json`.

Further snapshot sharing and ROM remapping are possible future
optimizations, requiring separate latency/protocol verification. Neither the
verified processor nor production waveform RTL is changed for optimization.

Final B.2 synthesis, routing, packing and timing: PASS_OFFLINE_BUILD. Estimated
Fmax 83.7240448 MHz; derived setup margin +71.3893332 ns at the required 12 MHz.
No new clock or pin constraint was introduced. The critical routed path traverses
CPU address/decode and mailbox result-bank enable logic (11.94 ns including setup).
The familiar CSR shadow-register and board tri-state synthesis warnings were
reviewed; routed SDA open-drain/pin audits pass. Strict lint has no new waivers.
Pack → unpack → repack is byte-identical; ROM, source and board audits PASS.
Candidate `build/lifcl40/runtime_capture/runtime.bit` SHA256:
`d6f234e7b8f4e276b7acbc8880e95a4d68b8e80d2142cfae823857071af0b9fa`.
See `milestone6_4b2/build-audit.json` and archived build logs. Build scripts are
`build_capture.py` and `audit_capture.py`; output is isolated in
`build/lifcl40/runtime_capture/`. No FPGA programming is performed.

## Source inventory

All implementation changes are additive; existing B.1 implementation files were
not edited. PROJECT_MEMORY.md is updated with the final investigation and results.

| Area | New files |
|---|---|
| Board RTL | `fpga/lifcl40/runtime_config/capture_session.sv`, `capture_command_i2c.sv`, `capture_command_mailbox.sv`, `runtime_capture_core.sv`, `runtime_capture_top.sv`, `runtime_capture_sim.sv` |
| Board build | `capture_sources.py`, `build_capture.py`, `audit_capture.py`, `CAPTURE_README.md` in the same directory |
| Firmware | `firmware/runtime_capture/control.c`, `scripts/build_runtime_capture_firmware.py` |
| Host and comparison | `host/runtime_capture_protocol.py`, `host/runtime_capture_client.py`, `analysis/verify_runtime_capture.py` |
| Tests | `verification/runtime_capture/session_cocotb.py`, `runtime_cocotb.py`, `recovery_cocotb.py`, `test_capture_protocol.py`, `test_evidence.py`, `test_client.py` |
| Runners/audits | `scripts/run_capture_session_sim.py`, `run_runtime_capture_sim.py`, `run_runtime_capture_recovery_sim.py`, `audit_runtime_capture_sim.py`, `audit_runtime_capture_signoff.py`, `runtime_capture_resources.py` |
| Contract/report | `docs/runtime_capture_protocol.md`, this report, local evidence under `reports/milestone6_4b2/` |

The latest host guards (existing-directory preflight, exact requested/applied
matching, CSV export, and waiting for an executing mailbox before retry) were
checked by the final host unit suite after the long serial simulations started.
They do not change FPGA/firmware or successful wire frames. Current comparator
code was rerun against every saved acquisition from both simulators. The original
raw evidence stays unchanged; derived comparison JSON/CSVs are in
`comparisons-verilator/` and `comparisons-icarus/`.

## Reproduction and future owner-supervised physical verification

Offline commands are in `fpga/lifcl40/runtime_config/CAPTURE_README.md`. Fresh
output directories prevent evidence overwrite. Use `scripts/audit_runtime_capture_sim.py`
to validate and compare the two clean simulator result directories.

Physical verification is a separate authorization and qualification step:

1. Require completed offline gate report and the audited candidate bitstream hash.
   Preserve the M6.3B image/evidence and B.1 image. Record board identity, date,
   target part and owner observations separately from tool-authenticated evidence.
2. Implement/review the physical transport adapter against the documented client
   API: FT2232H channel B only, existing pins, nominal 25 kHz I²C, bounded reads,
   nine-clock bus-clear recovery, 0x2A/0x2B addresses. Qualify transport deadlines
   and recovery before acquisition. No physical adapter has been exercised here.
3. The owner verifies the candidate hash, manually programs it once using the
   existing reviewed board procedure, and records programming result and LEDs.
   After separate physical authorization, the owner command for this candidate is:

   ```bash
   sha256sum build/lifcl40/runtime_capture/runtime.bit
   sudo bash fpga/lifcl40/openfpgaloader_local.sh -b crosslinknx_evn --ftdi-serial FT9G6XG5 --write-sram build/lifcl40/runtime_capture/runtime.bit
   ```

   These commands are documentation for the owner, not operations executed in this
   milestone. Use SRAM programming only, and verify the hash above first. The
   expected existing channel-B URL is `ftdi://ftdi:2232h:FT9G6XG5/2`.
   Do not substitute an old image based on a similar filename.
4. With no further reflash, use one persisted nonzero session and monotonic
   sequences. Identify RCAP/RT64/CP63 and firmware success 0x600D600D; OPEN once.
5. CAPTURE the six test tuples: (178956971,0,10000,repeat),
   (357913941,0,10000,repeat), (715827883,0,10000,repeat),
   (178956971,53687,10000,repeat), (178956971,-12000,4096,repeat),
   (357913941,12345,1024,one-shot). Output enabled for each. Wait for APPLIED,
   then lock exact generation/configuration, read metadata, RFC1 twice, metadata,
   and require successful exact-ticket RELEASE. All captures start at phase zero.
6. Save every run in a unique directory with the transport's truthful
   HARDWARE_READBACK origin, both raw reads, metadata, command/lock/release proof,
   hashes and CSV. Attach owner programming/acquisition provenance. Run the
   offline comparator on each directory; require zero errors in all five fields
   and alignment zero. Never relabel existing SIMULATED evidence as hardware.
7. Repeat configurations without reflashing; test rejected rearm while locked and
   interrupted read recovery under owner supervision. If a lock expires, discard
   provisional bytes and obtain a new valid lock/full read. No timeout may silently
   make an old download valid. Stop on any metadata, identity or numerical error.

Until steps 1–7 are actually conducted, this is not physical runtime verification.
Coverage is 1,024 digital samples per capture, not full long-chirp coverage or
analog RF, spectral purity, phase noise, 400 MHz bandwidth or commercial readiness.
Capture failure does not roll back a configuration already committed; the waveform
may continue and STOP is explicit. Fatal sticky bus faults retain the B.1 global
recovery requirement; recoverable capture/lock failures do not reset the CPU. IDs
reset on FPGA/global reset, so a known reset requires a fresh host session.
The GUI, phase-continuous capture, new waveform modes, cross-session takeover and
physical transport qualification are outside this implementation.
