# Milestone 6.4A — Runtime waveform configuration architecture

Date: 2026-11-23. **Architecture investigation complete; implementation not started.**
Inspected clean `master` at `34fdd8a233282df7633eec7b379020163212693a`.
The local upstream reference matches; no network or hardware access was needed.
AGENTS.md and the complete project memory were read, retaining the earlier full
bounded reads in this conversation and reading the subsequent publication entry.

## 1. Recommendation and scope

Reuse the populated FT2232H channel-B I²C connection at address **0x2A / 25 kHz**,
with a **new board-specific writable transport and command mailbox**. Keep the
CPU as the sole Wishbone master. New polling firmware validates complete host
requests and performs ordinary writes to the existing waveform CSRs. Keep the
native nominal 12 MHz clock and the compact chirp profile for the first build.

The current image cannot do this: I²C only writes its read pointer, the CPU has
no command-input peripheral, and its firmware loops forever after initial setup.
A new runtime-capable FPGA image, including firmware ROM, must be built and
loaded once in a later authorized milestone. Parameter changes thereafter need
neither rebuilding nor reprogramming. Do not confuse that initial deployment
with per-frequency reflashing, or promise that the already loaded 6.3B image can
be upgraded through its readback interface.

For active repeating chirps, use an explicit **ABORT_RESET / restart** operation
implemented by the new wrapper: reset the unchanged controlled-waveform block,
while leaving CPU, memory and host transport running. This deliberately resets
phase and interrupts output. Preserve pause/resume as a separate phase-preserving
operation. Continuous, phase-preserving retuning during a repeating chirp is not
supported by the existing frozen contract and is not proposed for 6.4B.

```mermaid
flowchart LR
    GUI[Future Python GUI] --> API[Python command API / CLI]
    API --> USB[Existing FT2232H channel B]
    USB --> I2C[New writable fabric I2C target]
    I2C --> CMD[Immutable request mailbox]
    CMD --> MMIO[New CPU MMIO interposer]
    MMIO --> CPU[Unchanged VexRiscv + new polling firmware]
    CPU --> WB[Existing memory / DBus-Wishbone adapter]
    WB --> CSR[Unchanged CSR + controlled chirp wrapper]
    CSR --> DSP[Unchanged chirp + NCO]
    DSP --> RAM[Unchanged capture_store]
    RAM --> I2C
    CPU --> RESPONSE[Response / capture metadata]
    RESPONSE --> I2C
    CPU --> RESET[New guarded waveform reset / capture control]
    RESET --> CSR
    RESET --> RAM
```

All new addresses, packet layouts and names below are **proposals**, not existing
ABI features. Freeze their exact encoding in a separate runtime-protocol spec
before implementation; do not change `spec/control_registers.json` ABI 1.0.

## 2. What the existing design supports

Authoritative sources: [CSR implementation](../rtl/control/openrf_csr_core.sv),
[register specification](../spec/control_registers.json),
[ABI contract](../docs/control_plane.md), [controlled chirp](../rtl/control/openrf_controlled_chirp.sv),
[controlled tone](../rtl/control/openrf_controlled_nco.sv), and
[chirp scheduler](../rtl/chirp/chirp_controller.sv).

CSR offsets below are byte offsets from CPU address `0x40000000`.

| Requested control | Existing capability | Current 6.3B compact-chirp image |
|---|---|---|
| NCO frequency | `0x28/0x2C` LOW/HIGH shadow, COMMIT | Stored and validated but **unused** by chirp wrapper; not a tone-mode selector |
| Chirp start | `0x30/0x34` shadow | Runtime-capable when idle, before START |
| Signed chirp step | `0x38/0x3C` shadow | Runtime-capable when idle, including zero and negative steps |
| Duration | `0x40`, nonzero unsigned 32-bit sample count | Length / nominal Fs is enabled-sample duration; pauses extend wall-clock time |
| Repetition | `0x44` bit 0 | Committed then latched at START; no live termination by clearing shadow repeat |
| Output enable | `0x24` bit 0, immediate RUN_ENABLE | Pauses/resumes progression; holds I/Q, clears valid/markers while paused; not an amplitude-zero output command |
| Waveform mode | `0x20` must equal elaborated ENGINE_KIND | Fixed chirp; writing tone mode makes COMMIT invalid |
| Purity / widths | Elaboration parameters | Fixed compact 32-bit phase, signed 14-bit I/Q, 10-bit LUT address |

Tone-only builds support frequency changes by RUN_ENABLE=0, shadow write, COMMIT,
then RUN_ENABLE=1; tone START is BAD_COMMAND. That does not make a chirp-only
bitstream switchable to the dedicated tone engine. A zero-step repeating chirp
does provide a continuous constant-frequency digital waveform, with chirp markers
and chirp busy semantics. Expose it as **constant-frequency chirp**, not as a
new MODE_TONE capability. Real runtime selection of both engines would need a
separate design decision, extra hardware/control mapping and verification.

COMMIT is COMMAND=1, START=2, CLEAR_STATUS=4, each a separate full-word write to
`0x10`. Configuration reads return **shadow**, not active, values. COMMIT validates
the whole tuple, copies all active fields on one edge, clears DIRTY, sets VALID
and increments `0x1C CONFIG_SEQUENCE`. In compact mode unsigned HIGH words must
be zero and signed-step HIGH must sign-extend LOW. Even unused pairs are checked.
No clamp, endpoint correction or frequency-in-Hz arithmetic is implemented in RTL.

Chirp START requires clean valid configuration, enabled output and !BUSY.
An unfinished chirp stays BUSY when paused; repeat stays BUSY indefinitely until
reset. COMMIT while BUSY fails without changing active values or sequence. A
Wishbone ACK can accompany a **semantic rejection**, so firmware must read error,
status and sequence; bus ACK alone is not configuration success. DONE is sticky
and is not equivalent to idle during repetition. CLEAR_STATUS clears status,
not the engine or its configuration. Natural one-shot completion allows another
COMMIT/START, preserving phase unless a reset is explicitly requested.

For the first chirp, `W[k]=(start+k*step) mod 2^32` and
`P[k]=(P0+k*start+step*k*(k-1)/2) mod 2^32`. Frequency conversion should use the
existing Python rational rounding helpers, report the actual quantized words,
and label Fs nominal. For N samples there are N-1 endpoint intervals. A GUI
must distinguish requested Hz/duration, quantized values and signed/modular
behavior rather than silently saturating or assuming every word is below Nyquist.

## 3. Present host path, memory map, clocks and reset

[board_demo.c](../firmware/board_demo.c) checks identity/capabilities, programs
start 178956971, step 53687, length 10000, repeat=1, issues COMMIT/RUN/START,
writes `0x600D600D`, and then executes an infinite loop. It cannot receive input.
The [system composition](../rtl/cpu/openrf_vexriscv_system.sv) exposes waveform,
mailbox and fault outputs only; there is no external command port.

The [CPU memory decoder](../rtl/cpu/openrf_cpu_memory.sv) currently decodes:

| CPU byte address | Existing use |
|---|---|
| `0x80000000–0x80000FFF` | 4 KiB ROM, instruction and data reads |
| `0x80010000–0x800103FF` | 1 KiB data/stack RAM |
| `0x40000000–0x4000FFFF` | Existing waveform Wishbone aperture |
| `0x40010000` | CPU-written progress/PASS/FAIL mailbox |
| `0x40010004` | Sticky CPU data-bus fault |

Other addresses fail. The existing progress mailbox is not a host inbox and is
not an atomic waveform-state signal. The CPU ignores native bus-error inputs;
new peripheral faults therefore also need sticky status and explicit firmware
checks, not a trap-based recovery assumption.

[capture_i2c.sv](../fpga/lifcl40/capture/capture_i2c.sv) accepts address+W, two
big-endian pointer bytes, then returns to IDLE. It has **no payload-write state,
write strobe or command output**. A repeated START with address+R reads data;
the pointer increments on master ACK. Pointer width is 13 bits; high bits of the
first pointer byte are discarded. This aliasing must not become an accidental
write alias in the new target: validate the full pointer before accepting commands.

[capture_store.sv](../fpga/lifcl40/capture/capture_store.sv) records 1024 consecutive
valid samples beginning at a start marker, aborts on a valid gap, then freezes
until reset. Its RAM is not cleared on reset, but payload reads are gated by DONE.
RFC1 is `0x0000–0x100F`: 16-byte header + 4096-byte payload. The
[CPU capture wrapper](../fpga/lifcl40/cpu_capture/cpu_capture_core.sv) places CP63
status at `0x1100–0x110F`. It has no host rearm or configuration function.
Both existing readers and decoders remain useful for their original profiles;
[the CPU reader](../fpga/lifcl40/cpu_capture/read_cpu_capture.py) additionally
requires CP63 status before/after two identical full reads.

CPU, memory, Wishbone, waveform, RAM and transport logic share nominal 12 MHz.
SCL/SDA enter three-stage sampled histories; fabric I²C does not clock the design
directly and does not stretch SCL. The new transport should preserve this scheme.
There is no new clock-domain crossing between mailbox, firmware MMIO and engine.
Multi-byte consistency still requires explicit snapshots even in one clock domain.

[Board startup](../fpga/lifcl40/cpu_capture/cpu_capture_top.sv) holds downstream
reset for five sampled edges (four counter increments plus registered release).
Global reset presently resets CPU/control/engine/capture/transport together.
VexRiscv reset input is asynchronous; retain established synchronous release.
New local waveform/capture resets must be synchronous to 12 MHz and must **not**
reset the CPU or interrupt host response delivery.

## 4. Alternatives and selection

| Approach | Benefits | Constraints / decision |
|---|---|---|
| New I²C target + CPU mailbox | Existing USB/pins, preserves capture transport concept; CPU owns configuration | Requires write receive/framing, MMIO and firmware; **recommended** |
| New command I²C address beside unchanged read target | Keeps old capture_i2c instance byte-identical | Two target state machines share open-drain SDA; extra address/arbitration/reset testing and resource cost; fallback if single-target compatibility proves difficult |
| Direct I²C-to-Wishbone master | Avoids a firmware service loop | Adds CPU/host arbitration and competing CSR owners; bypasses intended CPU control; not recommended |
| UART | Simple host serial command interface | Existing board investigation reports DNI R15/R17 on FTDI UART path; not established as usable with current population; external adapter/pin review would be needed |
| Application SPI, JTAG or USB FIFO | Potentially higher throughput | No established application path in this design; configuration-pin/flash ownership or additional interface logic; unnecessary for parameter updates |
| CPU RAM patching / firmware reload | Could change software parameters | No existing host RAM-write path; races and provenance problems; does not solve safe command delivery |

Board wiring conclusions use the retained 6.3B capture guide and earlier repository
board investigation, not a new physical inspection. Channel A remains programming;
channel B remains application I²C. No new jumper, driver, EEPROM or pin changes
are proposed. One host process must own the PyFtdi interface; a future GUI should
use the same library/API as the CLI with a worker and serialized operations.
Do not open programmer and application transport concurrently.

## 5. New composition without changing verified modules

Add a separate `fpga/lifcl40/runtime_config/` demonstration. Do not attempt to
drive internal nets of the sealed `openrf_vexriscv_system` through hierarchy.
A new composition instantiates the same VexRiscv, existing CPU memory/adapter,
existing controlled chirp, and capture_store, with only explicit new wiring:

1. Interpose a small CPU DBus decoder for proposed **`0x40020000–0x40020FFF`**.
   Route every other request to the unchanged memory block. The new page hosts
   inbox, outbox, reset/capture controls and local sticky faults. It must never
   reach the old decoder, which would reject it. Do not place it within `0x4000xxxx`
   because that entire region is already forwarded to waveform Wishbone.
2. Preserve instruction wiring, reset vector, ROM/RAM and existing fault/mailbox
   addresses. Interposer owns one accepted command, backpressures subsequent
   requests, and waits for prior old-memory/Wishbone traffic to drain. Writes
   have no CPU response; reads receive exactly one registered response, at least
   the next cycle. Gate forwarding and mux responses by recorded owner, not live
   address. The adapter's REARM interval and local-memory pending/read response
   must finish before ownership moves. Full-word aligned access only on the new
   page; reject other accesses without side effects and latch a new local fault.
3. Drive the unchanged controlled-chirp `wb_rst_i` with global reset OR a guarded
   local waveform reset. New hardware waits until Wishbone CYC/STB and owned
   transactions are idle, blocks new waveform requests, asserts reset for four
   full clock edges, releases, then acknowledges completion. Firmware must not
   poll waveform CSRs during that interval; it polls the separate runtime page.
   Use a bounded timeout/error if traffic cannot drain; never reset a live bus
   transaction to manufacture an ACK.
4. Provide independent capture-store reset/arming and frozen metadata. Capture
   reset does not reset CPU, bus, transport or waveform. Hold store reset until
   the selected acquisition is armed; release before the accepted waveform START.
5. New writable I²C target preserves RFC1 byte reads and synchronous RAM-read
   settling, adds framed requests and coherent response reads. Leave original
   capture_i2c source and all 6.3B tops/builds available unchanged.

An alternative is adding optional ports to existing CPU system/memory modules;
this is fewer composition lines but changes verified integration boundaries.
The separate interposer/composition is recommended to preserve the old build.
It still requires substantial bus-ordering regression; source reuse alone is
not proof of correctness.

## 6. Proposed command protocol and ownership

Keep seven-bit I²C address 0x2A and big-endian two-byte pointers. Multi-byte
protocol fields are little-endian. Proposed non-overlapping wire map:

| Byte range | Meaning |
|---|---|
| `0x0000–0x100F` | Existing RFC1 capture, read-only |
| `0x1100–0x110F` | Existing CP63-compatible status; not configuration identity |
| `0x1200–0x127F` | New `RT64` protocol ID, capabilities, session, queue state, last result sequence, waveform epoch/status, capture metadata; read-only snapshot |
| `0x1280–0x12BF` | One 64-byte request frame, write-only |
| `0x1300–0x137F` | Immutable 128-byte result record, read-only |
| Other offsets | Reserved; no write effect; explicitly defined zero reads |

These I²C byte offsets are unrelated to CPU MMIO addresses. Do not expose arbitrary
CPU RAM, firmware ROM or direct waveform-register writes over this interface.
CPU MMIO proposal: offsets `0x000–0x03F` inbox, `0x080–0x0FF` outbox staging,
and `0x100–0x13F` CLAIM/PUBLISH/queue/reset/capture control/status registers.
Define separate RO/WO ownership and reserved-bit checks in the runtime spec.

Proposed fixed 64-byte envelope:

| Offset | Field |
|---|---|
| 0 | 4-byte magic `OR64` |
| 4 / 6 | u16 version=1 / u16 length=64 |
| 8 | u64 host-generated session token |
| 16 | u32 sequence number |
| 20 / 22 | u16 opcode / u16 flags, initially all flags zero |
| 24–55 | 32-byte opcode payload |
| 56–59 | Reserved zero |
| 60–63 | CRC-32/ISO-HDLC over bytes 0–59, little-endian |

CRC convention: reflected polynomial 0xEDB88320, init/final XOR 0xFFFFFFFF,
check value 0xCBF43926 for ASCII `123456789`; Python `zlib.crc32` convention.
Firmware validates CRC and all envelope/payload fields before any waveform write.
No cryptographic authentication or hostile-host security is claimed.

The transport stages exactly 64 payload bytes after pointer 0x1280. A STOP after
exact length publishes a frozen request to the CPU; short/long frames, invalid
pointer, bus timeout or repeated START during a partial frame discard staging.
Pointer-only writes followed by repeated START for legacy reads remain supported.
Do not overload the pointer-write transaction as a command. Reject additional
command frames while the mailbox is occupied, and retain a transport error code.
No SCL stretching while firmware works. I²C ACK means byte receipt, **not**
CRC validity, configuration acceptance or operation completion.

Use a one-entry request queue and one persistent result, no streaming FIFO:
EMPTY → RECEIVED → EXECUTING → COMPLETE/ERROR. Firmware CLAIM freezes ownership;
firmware writes all response fields then PUBLISH atomically exposes them. Result
includes version, session/sequence/opcode, execution outcome, CSR error bits and
sequence, waveform epoch, applied tuple, capture generation/state and response
CRC. Reads latch a complete snapshot at transaction start; chunked readers use
generation before/after or a pinned snapshot to avoid torn multi-transaction data.
Live status reads must not overwrite the last completed command response.

OPEN_SESSION binds a nonzero host token after boot; hard reset clears session,
queue and reply validity. Reopening with the same token is idempotent. A different
token requires no outstanding work or capture download lock and an explicit
ownership transfer; it does not silently stop the waveform. Each session accepts
strictly increasing sequences, one outstanding command. Retain the last complete
request bytes and result: an identical retry returns its previous result without
re-execution; same sequence with different bytes is SEQUENCE_CONFLICT, older
sequence is STALE. Do not wrap sequence numbers; open a new session at exhaustion.
This provides retry safety within the live session, not exactly-once execution
across power loss. After disconnect/timeout, query status and resend the same
request; never blindly issue a new START or reset sequence. After reboot, reconcile
state and explicitly establish a new session rather than replaying old commands.

Minimum operation set (numeric opcodes to be frozen in 6.4B protocol spec):

| Command | Semantics |
|---|---|
| OPEN_SESSION | Establish ownership and retry namespace; no waveform action |
| APPLY_CONFIG | Full validated tuple, idle only; COMMIT but do not start |
| START | Enabled, valid, clean, idle chirp only; no implicit COMMIT |
| SET_RUN | Boolean pause/resume; not STOP or reset |
| CLEAR_ERRORS | Explicitly clear CSR status and eligible runtime errors; no hidden action |
| ABORT_RESET | Explicit discontinuity; locally reset waveform/CSR, invalidate active configuration, advance waveform epoch |
| RESTART_CAPTURE | Full tuple, explicit abort/reset, configure, rearm, START and capture first 1024 samples from phase zero |
| LOCK_CAPTURE / RELEASE_CAPTURE | Pin/unpin a completed capture by generation for download |
| ABORT_CAPTURE | Explicitly mark acquisition invalid and disarm; no silent acceptance of partial data |

APPLY_CONFIG/RESTART_CAPTURE payload: u32 mode, u32 NCO word, u32 chirp start,
i32 chirp step, u32 length, u32 repeat (0/1), eight reserved zero bytes. For initial
chirp-only service require mode=1 and unused NCO word=0. Other opcode payloads
must be zero except their defined fields. Future 64-bit profiles need a new
advertised packet extension/version; do not truncate into this compact packet.
Status queries use the read-only status snapshot rather than enqueueing commands.

Distinguish errors: BAD_FRAME/CRC/VERSION/OPCODE/RANGE, QUEUE_BUSY, ENGINE_BUSY,
CAPTURE_BUSY/LOCKED, SESSION/SEQUENCE, CSR_REJECTED, BUS_FAULT and TIMEOUT.
Report command state separately from waveform BUSY and capture DONE. START success
means the request was executed, not that the chirp finished. Capture acceptance
and capture completion are also separate states.

## 7. Atomic updates, active-chirp policy and capture consistency

Three different atomic boundaries are required: receipt of a whole host frame;
publication of an immutable request/result; and existing CSR COMMIT. None alone
guarantees the other two.

For APPLY_CONFIG, firmware validates the entire tuple and rejects BUSY **before
writing any shadow fields**. Check prior sticky errors; require explicit clearing
or preserve/report them rather than hiding them. Write every shadow field,
including unused pairs and compact sign-extension HIGH words. Verify shadow
readback, then COMMIT once. Check CONFIG_SEQUENCE advanced exactly once modulo
2^32, VALID=1, DIRTY=0 and no new error/bus fault. Store the successfully applied
tuple in firmware/runtime metadata; call it firmware-confirmed configuration,
not hardware active-register readback. Only then report APPLIED. START and RUN
are subsequent explicit actions. A failed COMMIT preserves old active state, but
can leave dirty shadows; report that and rewrite the full tuple on a later retry.

For one-shots, host may wait until BUSY=0 and apply; a paused one-shot will not
finish until resumed. For repeats, immediate APPLY is ENGINE_BUSY even after
SET_RUN=0. ABORT_RESET is the explicit escape: firmware uses the separate reset
controller, waits for completion and checks reset CSR state, then applies a new
tuple. CPU and I²C stay alive. Reset clears CSR sequence/status/active settings,
so an independent monotonically advancing waveform epoch is needed in metadata.
No completion/DONE is fabricated for an aborted chirp.

RESTART_CAPTURE is a convenience transaction with explicit destructive semantics:
validate first; reject download lock; disarm/reset capture, drain and reset the
controlled waveform, configure with COMMIT, release capture reset before RUN/START,
and record the new capture generation, applied tuple, waveform epoch and phase=0.
If a later step fails after reset, return failure with output stopped/unconfigured
as appropriate; there is **no rollback to the previously running waveform**.
This is atomic parameter publication, not a glitch-free or rollback-capable
waveform replacement. Bound command waiting and surface failures to the host.

Preserve capture_store/RFC1 without modifying their RTL/format. For initial
runtime captures require chirp length >=1024, even in repeat mode, so each record
is a prefix of a single chirp. Shorter nonzero waveforms may be configured without
capture, but cannot be declared 1024-sample prefix captures. While CAPTURING,
reject mutation/pause/reset requests unless the owner explicitly ABORT_CAPTUREs
first; otherwise a valid gap would corrupt acquisition. Frozen DONE data may
survive later waveform-only resets/configuration, with its **original** metadata.
Never relabel old RAM data with the newly applied tuple.

LOCK_CAPTURE succeeds only for a completed valid generation. It prevents rearm,
capture reset or destructive restart until RELEASE_CAPTURE of that generation.
Download RFC1 twice, with generation/configuration/status checks before and after.
Reject incomplete capture, width/error flags or any identity change. No automatic
lock expiry may replace RAM during a slow download; disconnected hosts must
explicitly reconcile/release the lock. Global FPGA reset invalidates everything.

The old CPU comparator hardcodes the 6.3B configuration and must remain unchanged.
Add a runtime comparator that obtains the exact captured tuple and phase contract
from immutable acquisition metadata and independently generates expectations.
Do not infer configuration from the waveform, fit offsets or use current shadows
as capture provenance. CP63 alone cannot distinguish dynamic configurations.
New readers must require RT64 identity/version and capture metadata; preserve the
old tools for the original bitstream, not as dynamic-waveform validators.

## 8. Firmware and host work required

Add a separate runtime firmware profile; leave board_demo.c and existing self-test
firmware intact. Retain deterministic RV32I startup, ROM/RAM map, capability checks
and mailbox conventions. A polling loop claims, validates, executes and publishes
one request at a time. No interrupts, CPU replacement, OS or sample-generation
loop is needed. Polling and host traffic must never stall waveform sample logic.
On a new runtime image, boot can reproduce the original 6.3B default chirp and
first capture, then enter the service loop; publish boot/RT64 readiness separately
from capture completion. Mailbox success alone remains insufficient acceptance.

Use bounded firmware timeouts and explicit peripheral/CSR faults. Avoid dynamic
allocation, floating point and unsupported instructions. Keep Hz conversion on
the host. Check compiled instruction audit, reproducibility, linker size and stack
budget: current ROM is 4096 bytes, RAM 1024 bytes, with at least 512 stack bytes
reserved by the linker. Current board payload is 572 bytes; that is headroom,
not proof that protocol firmware fits. CRC or wide arithmetic may introduce
compiler helpers; audit/link/test them rather than assuming RV32I flags suffice.
If it does not fit, stop for a documented memory-budget decision; do not silently
change the frozen memory module.

Python library should separate transport, serialization, command lifecycle,
unit conversion and evidence validation. Build a CLI first. GUI controls later
reflect advertised capabilities and busy/capture/lock state, show quantized values,
and distinguish pause from destructive restart. Save unique capture files with
raw/status/config/session/sequence/epoch/build provenance and hashes; never replace
the 6.3B physical evidence. One host lock serializes GUI commands and readback.

## 9. Resource, timing and throughput considerations

Historical 6.3B audited build: 4315 OXIDE_COMB, 1552 OXIDE_FF, 3 EBR (one NCO ROM,
two capture RAM), 160 RAMW; routed Fmax estimate 108.201690674 MHz and derived
internal setup margin +74.091333566 ns against 12 MHz. These are baseline results,
**not estimates or measurements of the proposed design**. Original build audit:
[build-audit.json](milestone6_3b/build-audit.json).

New overhead is a small receive FSM, staged/frozen request storage, response and
snapshot storage, metadata, MMIO mux/ownership logic and reset/capture sequencers.
For scale, two 64-byte request banks use 1024 bits and two 128-byte response banks
use 2048 bits before metadata/control; actual implementation may require further
snapshot storage. Do not promise a particular FF/LUT/EBR count or zero extra EBRs.
Keep the 32768-bit capture RAM and one waveform datapath; no CPU copy of the full
capture into 1 KiB RAM. Review mux fanout, CPU memory timing and inferred storage
after synthesis; the old timing margin does not prove the new route.

At 25 kHz, 64 payload bytes alone cost 64*9/25000 = 23.04 ms (plus address/pointer,
START/STOP, USB and firmware latency). One 4112-byte image alone costs about
1.48032 s; two reads cost at least 2.96064 s before protocol/chunk/USB overhead.
This is adequate for interactive parameter updates and frozen snapshots, not
continuous 12 MS/s sample streaming or deterministic host-timed chirp triggers.
Keep 25 kHz initially; no increased bus-speed or physical timing claim is needed.

## 10. Verification plan for 6.4B

No new simulation, regression, lint, synthesis or route was run in this
architecture-only task. The following are implementation acceptance gates:

1. Preserve original source/evidence hashes and rerun the existing 247-test
   signoff plus CPU/capture regressions. Do not move frozen numerical/ABI baselines.
2. Independent Python protocol/state model: frame/CRC/endian validation, bounds,
   sessions, duplicates/conflicts/stale sequences, queue ownership, snapshots,
   capture locks and failure states. Test interrupted/extra-byte/repeated-START
   writes, wrong address, reserved aliases, invalid command/length/mode, host
   disconnect/timeouts and reset at every request phase. Malformed commands
   must not change active configuration or emit a START/reset.
3. Real VexRiscv execution in Verilator and Icarus with identical host I²C stimulus;
   no testbench Wishbone substitution. Verify every native-bus owner/response and
   Wishbone transaction, accepted writes, meaningful read data, CSR state and
   result transcript. Exercise old RAM/mailbox/ROM traffic interleaved with the
   new page, byte-mask/alignment errors, delayed responses and reset draining.
4. Exact independent-model waveform/phase/valid/start/end checks through positive,
   negative and zero steps; one-shot/repeat; pause/resume; failed busy COMMIT;
   explicit abort/restart; several configurations with no image reload. Prove
   unchanged samples during receipt/validation and exactly one COMMIT/START for
   retries. Verify local reset clears phase/CSR but not CPU/transport/session.
5. Capture tests: boot baseline, arm-before-first-sample, 1024 exact prefix,
   disallow short captures, valid-gap rejection, frozen data across new configs,
   generation pinning during slow/chunked double reads, lock/rearm conflicts,
   partial-command/global-reset recovery and phase-zero restart comparisons.
6. Formal/safety checks for one outstanding DBus owner, no double response,
   immutable mailbox until release, atomic response publish, no reset while WB
   active and no capture overwrite while locked. Keep existing adapter/CSR
   properties and document any environment assumptions or unproven liveness.
7. Strict Verilator lint (existing narrow third-party waivers only), RV32I
   firmware/disassembly/size/reproducibility audit, generic Yosys check, Nexus
   synthesis, nextpnr actual board route at 12 MHz, pin/open-drain/configuration
   persistence audit and Oxide pack/unpack/repack. No timing relaxation. Record
   actual resources/timing and source/image hashes before physical use.

## 11. Later owner-supervised physical verification

This is a plan, not authorization to access hardware in 6.4A or proof of 6.4B.
After offline gates pass and a separate physical step is authorized:

1. Owner records the new runtime image hash, board identity and existing power/
   jumper requirements, loads the image once, and records programmer/LED results.
2. Identify RT64 version/capabilities/session. First reproduce the original
   178956971/53687/10000/repeat configuration and compare a phase-zero 1024-prefix
   against the unchanged 6.3B reference as a compatibility check.
3. Without reprogramming, exercise several documented configurations through the
   CLI: different start, positive/negative/zero step, length and repeat; explicit
   rejection during busy repeat; pause/resume; ABORT_RESET then reconfiguration.
   Keep waveform-only short-length checks distinct from 1024-sample capture tests.
4. For each numerical acceptance run use RESTART_CAPTURE with length >=1024,
   lock generation, read twice, preserve raw/CSV/status/configuration/provenance
   separately and run exact independent comparison. Exercise retry idempotency
   and frozen-data preservation while changing a different current configuration.
5. Owner records disconnect/reconnect and failure behavior as supervised tests;
   do not auto-reprogram or change USB permissions/EEPROM to recover. Distinguish
   software-verified evidence from owner programming/LED observations as in 6.3B.

A prefix capture still cannot verify uncaptured chirp ends/repeat boundaries,
arbitrary configurations, analog RF, spectral purity, phase noise, calibrated
sample clock or 400 MHz bandwidth. Broader physical coverage would need an
explicit follow-on capture design/plan; do not claim it from these snapshots.

## 12. Unchanged modules and proposed implementation sequence

Remain completely unchanged: canonical `third_party/vexriscv/VexRiscv.v`;
all `rtl/nco/`, `rtl/chirp/`, `rtl/control/` production modules and generated ABI;
`openrf_cpu_memory.sv`, `openrf_dbus_wishbone.sv`, existing
`openrf_vexriscv_system.sv`; existing CPU demo/capture tops; capture_store,
capture_i2c, RFC1/RFC2 decoders; independent numerical models; board_demo.c,
existing self-test/startup/linker sources; original readers/comparators and all
6.3B acquisition/comparison/PNG evidence. New composition uses the lower-level
modules because the unchanged old system has no command ports.

New work is limited to a board wrapper/interposer/runtime peripheral and writable
transport, a separate firmware profile, Python command/evidence API, new tests
and build/audit integration. The existing firmware builder may need an explicit
new profile selector; retain previous profile output hashes. ROM/RAM size changes,
dual-engine selection and seamless active-chirp updates are not assumed approved.

Proposed 6.4B tasks, in dependency order:

1. Freeze protocol/address/ownership/reset/capture contracts and independent
   Python model with negative tests. First scope: compact chirp plus zero-step
   constant-frequency chirp; polling, one command, 25 kHz, 12 MHz.
2. Implement and separately verify writable target/mailbox and DBus interposer,
   preserving legacy capture reads. Prove malformed input has no control effect.
3. Add polling firmware and real-CPU command/CSR tests; idle APPLY, START,
   SET_RUN, status and duplicate handling first.
4. Add guarded waveform reset, explicit restart, capture rearm/metadata/lock;
   test active-repeat replacement and capture provenance without datapath edits.
5. Add CLI and runtime comparator, complete two-simulator/formal/regression gates,
   lint/synthesis/route/pack audits, and document the owner procedure.
6. Stop for review of concrete offline results before any separately authorized
   hardware step. A GUI is a later client of the tested API, not a prerequisite.

Architecture risks to resolve in those gates: DBus response ordering, reset while
transactions are outstanding, firmware fit, torn multi-byte reads, stale capture
identity, repeat-mode pause mistaken for idle, and host retry causing duplicate
execution. No new production defect was demonstrated in this investigation.
