# Milestone 6.4B.1 — runtime communication and VexRiscv firmware

**Status: COMPLETE for offline M6.4B.1 verification, 2026-11-24.**
No physical runtime verification has occurred.

## Scope and preserved baseline

Work started from clean `master` at
`34fdd8a233282df7633eec7b379020163212693a`. AGENTS.md, PROJECT_MEMORY.md and the
complete M6.4A architecture report were reviewed before implementation. No
unrelated starting changes were present. This milestone is entirely offline:
no USB/FTDI access, physical I²C transaction, programming, commit or push.

All 244 pre-existing tracked files are pinned in
`milestone6_4b1/preserved_before.json`. Production NCO/chirp/high-purity RTL,
VexRiscv, CPU memory and Wishbone adapter, CSR ABI, original firmware/build
profiles, capture modules and physical evidence are unchanged. The new image
requires a future separately authorized deployment once; subsequent configuration
commands change parameters without bitstream regeneration or CPU reset.

## Implemented architecture

```mermaid
flowchart LR
    H[Future Ubuntu host / offline codec] -->|FT2232H B / I²C 0x2B| T[New command target]
    T --> M[Immutable command mailbox]
    M --> C[Existing VexRiscv / new polling firmware]
    C --> W[Existing Wishbone / shadow CSR / COMMIT]
    W --> N[Existing compact chirp and NCO]
    N --> R[Existing capture RAM]
    R -->|Unchanged I²C 0x2A| H
```

The FTDI/Ubuntu link above describes the future physical connection; simulations
drive SCL/SDA directly. There is one CPU and one internal clock, nominal 12 MHz.
SCL/SDA enter synchronizing shift registers. No second Wishbone master is added.

| New source | Responsibility |
|---|---|
| `fpga/lifcl40/runtime_config/runtime_i2c.sv` | 0x2B target, exact-length staging, STOP publication, timeout, read snapshots |
| `runtime_mailbox.sv` in that directory | Immutable inbox, staged/atomic result, CPU MMIO, guarded local reset |
| `runtime_system.sv` | CPU DBus interposer and composition of unchanged CPU/memory/control modules |
| `runtime_core.sv` | Shared open-drain targets, unchanged first-capture store, capture guard |
| `runtime_top.sv` / `runtime_sim.sv` | Board startup/pads and simulation bus-resolution wrapper |
| `sources.py`, `build.py`, `audit.py`, `README.md` | Separate reproducible offline image and audit |
| `firmware/runtime/control.c` | Persistent real-CPU runtime service |
| `scripts/build_runtime_firmware.py` | Separate runtime profile, ROM fit, RV32I and deterministic-build audit |
| `host/runtime_protocol.py` | Pure Python request/result/status codecs; no USB dependencies |
| `scripts/run_runtime_sim.py`, `verification/runtime/` | Serial host, real CPU tests, independent numerical checks and result audit |

### Explicit M6.4A refinements

The separate-address alternative was selected and explained before implementation:
**0x2A remains unchanged; 0x2B receives commands.** This avoids modifying the
verified readback target and its pointer behavior. Both targets use the existing
SCL/SDA pins; neither drives SDA high. It requires no extra board pins.

B.1 preserves the first capture rather than implementing dynamic capture rearm.
The first 1,024 samples freeze until global reset. Capture-active mutations are
rejected; starting a length below 1,024 is rejected until that first capture is
complete. Subsequent waveform changes cannot overwrite the frozen evidence.
Generation metadata, rearm and read/download locking are deliberately B.2 work.

Session replacement is conservative: one nonzero session token per global boot;
reconnect with the same token. Changing token requires global reset. This is
explicitly narrower than a future ownership-transfer protocol.

## Frozen protocol and mailbox

The normative specification is [docs/runtime_protocol.md](../docs/runtime_protocol.md),
written before RTL/firmware implementation. It defines all byte offsets, command
IDs, payloads, register offsets, states, errors, CRC and timeout behavior.

Version 1 uses 64-byte little-endian binary request fields, a two-byte big-endian
I²C pointer, nonzero 64-bit session and monotonic 32-bit sequence. CRC-32/ISO-HDLC
covers the first 60 bytes. Request pointer is 0x1280; status/result are 128-byte
snapshots at 0x1200/0x1300. Result includes CRC, identity/sequence, terminal state,
CSR status/errors/sequence, waveform epoch and the firmware-confirmed tuple.

Commands are OPEN, APPLY, START, SET_RUN, STOP, RESTART and CLEAR. The complete
configuration contains mode=1, unused NCO word=0, unsigned start tuning word,
signed 32-bit step, nonzero 32-bit length, repeat Boolean, enable Boolean and
reserved zero. There is no floating point on the wire. Zero step produces
constant frequency through the existing chirp engine; runtime tone/high-purity
mode switching is not supported by this elaborated image.

State values are IDLE=0, RECEIVED=1, VALIDATED=2, APPLYING=3, APPLIED=4,
REJECTED=5 and ERROR=6. I²C byte ACK is not execution success. An identical most
recent request returns its cached result without another action. Conflicting
same-sequence and older requests are rejected. Rejected well-formed new sequence
requests consume that sequence; malformed/session-invalid requests do not.

New MMIO occupies only 0x40020000–0x40020FFF. Inbox occupies 0x000–0x03C,
result staging 0x080–0x0FC, controls/status 0x100–0x124. The original CSR window,
CPU ROM/RAM, success mailbox and sticky fault addresses retain their ABI. New
MMIO accepts aligned full-word accesses only. Illegal accesses cause sticky
local fault with no peripheral side effect. Registered response ownership and
backpressure prevent overlap with the existing memory/Wishbone path.

## Firmware and safe reconfiguration

Boot verifies CSR ID/version/capabilities, publishes readiness and success mailbox
0x600D600D, then repeatedly polls the mailbox. Per request it copies the immutable
frame, checks envelope/CRC/session/sequence/opcode/parameters, checks capture and
CSR state, advances VALIDATED/APPLYING, executes, checks completion and publishes
the entire terminal result atomically. Firmware remains alive after rejection
and recoverable timeout. No interrupt controller or second CPU is introduced.

APPLY checks idle before writing all shadows, verifies shadow readback, issues
one COMMIT, checks sequence increment, valid/clean state and errors, then sets
RUN. START checks enabled/valid/clean/idle state and checks BUSY or actual DONE
after acceptance. Plain START retains the existing phase semantics. SET_RUN is
pause/resume, not STOP: a paused chirp remains BUSY and cannot accept COMMIT.

STOP and RESTART request reset only when the Wishbone path is drained. The new
sequencer holds waveform and CSR reset for four system-clock edges. CPU, memory,
mailbox, transport and capture are not reset. Waveform MMIO is blocked during
reset. Firmware polls bounded completion, checks cleared status and sequence,
and RESTART then writes the entire new tuple, COMMITs and STARTs at phase zero.
The epoch increments once per reset. **This creates a deliberate phase
discontinuity; it is not phase-continuous retuning.**

Parameters are validated before any waveform side effect. No incomplete frame
can reach CSRs, and no mixed shadow tuple can become active. Failure after reset
does not restore the old running waveform. The confirmed tuple is invalidated
when reset is issued. During a held-reset timeout, result CSR fields are zero
because they are unavailable, and ERROR/TIMEOUT is explicit. Transition polls
are bounded to 4,096 iterations. The underlying unchanged local Wishbone slave
is assumed to respond; B.1 does not add a watchdog for an arbitrarily wedged CPU
or permanently broken bus. The host deadline is two seconds plus wire time.

The runtime firmware is 2,576 bytes / 644 audited RV32I instructions in the
existing 4,096-byte ROM, with 304 bytes BSS in 1,024-byte RAM. The linker retains
its 512-byte minimum stack reservation. Disassembly has main/reply/CRC frames
112/160/16 bytes (288-byte deepest call chain), without recursion or interrupts.
Two builds produce identical ELF files. `-fno-jump-tables` avoids data embedded
in the instruction-audited text section. M6.3B firmware is not rebuilt or replaced.

## Verification method and results

Final real-CPU signoff (both simulator processes exited0):

| Measure | Result |
|---|---|
| Verilator final | 1 comprehensive serial/CPU test PASS, seed6302, 654.96s |
| Icarus final | Same comprehensive scenarios PASS, seed6302, 1200.75s |
| Exact valid I/Q samples per simulator | **2,291,433** |
| I/Q/valid/start/end mismatches | **0** |
| Atomic commits / waveform STARTs | 10 / 10 |
| Local waveform resets | 11, including injected timeout path |
| Firmware terminal responses checked | 28, including retries and rejections |
| First 1,024 capture samples | Exact Python match; frozen readback unchanged after all reconfigurations |
| Cross-simulator functional results | Identical command responses, configurations, sample counts and reset/start/commit counts |

Evidence: `milestone6_4b1/verilator_clean_signoff/{run.json,result.json,results.xml}`,
`milestone6_4b1/icarus_status_signoff/{run.json,result.json,results.xml}` and
`milestone6_4b1/cross_simulation.log`. The two runs include the final read-after-
submit status alias. Icarus completed with the earlier cancellation-based test
cleanup; Verilator used the final awaited cleanup. Their recorded cycle counts
are5,047,339 and5,047,340 respectively: one final idle teardown edge, with every
functional field identical. The comparison audit permits only this one-edge
teardown difference, never a numerical or command-result difference.
The archived pre-cleanup harness is `milestone6_4b1/runtime_cocotb_before_cleanup.py`.

Independent comparison includes 517,952 initial-chirp samples, 125,768 each at
approximately1MHz and2MHz with zero step, positive and negative chirp slopes,
1,200-sample one-shot operation, pause/resume, and the one-sample/minimum-signed-step
boundary. Full per-configuration counts are in each result JSON. All are
simulation measurements, not additional physical captures.

Completed regression gates:

| Check | Actual result | Evidence |
|---|---|---|
| Existing production/DSP/control/board baseline | 247 passed, 132.10 s | `milestone6_4b1/baseline.xml`, `baseline.log` |
| Offline codec and original CPU-capture parser/comparator | 86 passed (48 new codec + 38 existing) | `milestone6_4b1/parser_protocol.xml` |
| Original CPU-capture Verilator tests | 2 passed | `milestone6_4b1/legacy_capture/run.json` |
| Original physical evidence offline recheck | 1,024 exact records, all five mismatch counts zero, alignment 0, raw/CSV equality | `milestone6_4b1/original_capture_recheck/comparison.json` |
| Pre-existing tracked-file hashes | All 244 unchanged | `milestone6_4b1/preservation.json` |
| Original M6.3B bitstream hash | Unchanged `9d46b166c9f3ffbd9069760e72de896fc2b101d9f42f1c3e9ac63052681e78fb` | Local original bitstream SHA256 recheck |

The physical-evidence validator still says “owner provenance required”: this is
an offline numerical/provenance-file check of the prior owner capture, not new
hardware authentication or a runtime physical test. Historical adapter temporal
induction signoff (8 assertions, k=5) was reviewed, not rerun; no new formal proof
is claimed for the runtime wrappers. The new wrappers are covered by the actual
CPU simulations and implementation checks described here.

The serial test sends real address/pointer/data bits through the RTL target.
VexRiscv fetches and executes the compiled firmware; no mocked command controller
is substituted. The monitor checks CPU DBus ownership, Wishbone requests and
responses against the independent ControlPlane model, then compares I, Q, valid,
chirp-start and chirp-end on **every edge** with the existing independent
ChirpModel/LUT. Signed steps are explicitly converted from 64-bit CSR pairs.
Recorded bus-derived START tuples are also checked against confirmed host tuples.

Simulation uses a 10 ns system period for speed. A full status transaction uses
240 system cycles per SCL half-period, exactly the nominal 12 MHz/25 kHz ratio;
other transactions stress oversampling at five system cycles per half-period.
This tests digital timing ratios, not board analog edge quality or clock accuracy.

Scenarios cover initial original chirp/capture; approximately 500 kHz→1 MHz→2 MHz;
positive/negative step and duration changes; idle APPLY/START; stop and phase-zero
restart; pause/resume and busy rejection; zero length; too-short first capture;
CRC failure; short STOP, repeated START, timeout, overlength and pointer alias;
duplicate/conflicting/stale requests; wrong session/opcode; concurrent submission
NACK and read-after-submit pending status; one-sample duration and minimum signed step after capture; CLEAR; and
continued acceptance after an injected reset-sequencer timeout. The fault is a
testbench-only hold of the reset counter, not a production command/backdoor.

The legacy target is read in full before and after reconfiguration and must
return the identical first 1,024 samples. Additional untouched M6.3B tests run
the original board-demo firmware and reset/capture behavior separately.

Earlier development runs exposed a too-short test timeout, the compiler jump
table audit issue and signed-step decoding in the monitor. They were corrected;
failed/interrupted logs remain local and are not counted as passing signoff.
The final metadata review also made SET_RUN report its confirmed enable value.
One later Verilator invocation wrote functional PASS XML/JSON and then exited
with signal11 during simulator shutdown. That invocation is not clean signoff.
The testbench was changed to stop and await its clock task rather than cancel it,
and to bound the unused DBus event trace. No RTL/firmware change was involved;
the exact shutdown-crash root cause was not established from a native backtrace.
The clean rerun, not the crashing invocation, is the final Verilator gate.
A final protocol review added a read-only status alias at the request pointer,
documented before its RTL change, so pending command status is observable while
new pointer writes NACK. Subsequent results supersede builds without that alias.

## FPGA implementation and timing

The full separate build passed strict Verilator lint, generic Yosys structural
checks, Nexus device synthesis, nextpnr placement/routing and timing at **12 MHz**
on **LIFCL-40-9BG400C**. Seed1/one routing thread and the unchanged capture PDC
were used. Project Oxide pack/unpack/repack was byte-identical. The audit checks
all 1,024 ROM words against the compiled runtime firmware, 32,768-bit capture
RAM, expected capture EBR cells, board pads, open-drain SDA, configuration-port
settings, source hashes and clock constraints.

| Routed measure | M6.3B recorded baseline | M6.4B.1 | Change |
|---|---:|---:|---:|
| OXIDE_COMB | 4,315 | 16,323 | +12,008 |
| OXIDE_FF | 1,552 | 6,331 | +4,779 |
| OXIDE_EBR | 3 | 3 | 0 |
| RAMW | 160 | 160 | 0 |
| Estimated Fmax, MHz | 108.201691 | 69.700981 | -38.500710 |
| Derived setup margin at 12 MHz, ns | +74.091334 | +68.986333 | — |

Utilization is approximately 50.6% of the 32,256 combinational cells and 19.6%
of the 32,256 FFs. The new register-based inbox/staging/snapshot banks and their
wide selection logic are a substantial area cost. They fit this target; consider
word-addressed storage/EBR optimization before scaling command/capture features,
with the same atomic snapshot contract and fresh verification.

The two Yosys warning classes are the existing CSR shadow-array conversion to
registers and limited generic tri-state support at the board SDA assignment;
Nexus pad mapping and the routed open-drain audit pass. Strict Verilator lint
has no warnings beyond the established canonical-CPU waiver mechanism. There
are no timing violations at the specified internal clock. Fmax is static timing
analysis, not measured silicon performance. External asynchronous I²C electrical
setup/hold, pull-ups and real FTDI edges remain physical-verification work.

Evidence: `milestone6_4b1/build-audit.json`, `build-timing.json`,
`build-source_hashes.json`, `build-firmware-manifest.json`, `build.log` and the
individual full build logs under `build/lifcl40/runtime_config/`.
Local unprogrammed bitstream SHA256:
`e565fefa5f8ce7f0440fcd42f594e9aa45f7dc46294bfb1bcd0a7d16db77e502`.
Firmware payload SHA256:
`ae2369867f430f8390c416cabef64e9ae7cf05b37bbacac11145caf45734fd4d`.

## Reproduction, limitations and next milestone

Use the commands in [runtime README](../fpga/lifcl40/runtime_config/README.md).
Full simulator outputs, regressions and preservation manifests are under
`reports/milestone6_4b1/`; generated image/synthesis/routing artifacts are under
`build/lifcl40/runtime_config/`. Existing ignore rules are unchanged. No public
commit or evidence archive is claimed for this uncommitted milestone.

No physical runtime configuration has been demonstrated. The M6.3B physical
capture remains the earlier owner-provenance-backed result, not evidence for
this new image. No analog RF, spectral purity, phase noise, full chirp physical
coverage, 400 MHz bandwidth or deterministic host-trigger latency claim is made.
I²C is a low-rate control/readback path, not a waveform streaming interface.
CRC detects corruption and is not authentication. One outstanding command and
one replay-cache entry are supported. Power loss/global reset loses the session.
Status is transport/firmware state; cached CSR results are not live telemetry.

M6.4B.2 should first add capture rearm/generation metadata and download locking
around the unchanged store, with a runtime-aware comparison using the frozen
captured tuple/phase. Add richer live status and an offline-tested serialized
host client with retry/session recovery before requesting separate authorization
for owner-supervised physical deployment and multi-configuration capture.
Keep the initial 12 MHz clock and existing pinout; GUI implementation comes later.
