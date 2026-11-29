# Runtime waveform protocol 1 — M6.4B.1

Frozen before RTL/firmware implementation. All numbers below are integers.
This is a new optional compact-chirp demonstration, not a change to CSR ABI 1.0.
No hardware validation is implied. One later runtime image deployment is needed;
parameter changes thereafter require neither a new bitstream nor CPU reset.

## Transport and framing

FT2232H channel B, nominal 25 kHz I²C, new seven-bit address **0x2B**. Existing
0x2A capture_store/capture_i2c and RFC1 reads remain unchanged, sharing open-drain
SDA. No clock stretching. All FPGA logic uses nominal 12 MHz. This selects the
separate-address alternative in 6.4A; command offsets cannot alias legacy RAM.

Two-byte **big-endian** pointer. Write exactly 64 request bytes at 0x1280 then
STOP. Only a complete frame is published. A repeated START discards an unfinished
command. Short/long writes, wrong pointers and inactivity for 120000 FPGA cycles
(10 ms at 12 MHz between bus transitions) discard staging. A complete frame must
terminate before timeout. A busy mailbox NACKs address+W; address+R remains usable
at the current pointer. Immediately after submitting a command, address+R reads
a status snapshot through the read-only alias 0x1280–0x12FF. Thus a host can
observe pending/state without a pointer write. Host must serialize submissions;
wait for mailbox availability before selecting another pointer.
The host sends read-pointer writes only when address+W is accepted.

Read 128-byte result at 0x1300, or 128-byte status at 0x1200 (also readable at
0x1280 immediately after submission). Each address+R while the pointer is in
0x1280–0x12FF restarts this alias at its first byte, permitting repeated coherent
status polls without a pointer write. Other read pages retain ordinary pointer
increment semantics. Each address+R
latches one snapshot, held until the next address+R. Read full records in one
transaction; snapshots across separate transactions are not promised identical.
Unmapped reads return zero. Full 16-bit pointer validation prevents aliases.
I²C ACK confirms transport receipt only; firmware separately validates CRC/data.
The transport never writes waveform CSRs.

## Request, 64 bytes, little-endian fields

| Bytes | Field |
|---|---|
| 0–3 | ASCII OR64 |
| 4–5 / 6–7 | u16 version 1 / u16 length 64 |
| 8–15 | nonzero u64 session token, chosen by host |
| 16–19 | u32 sequence; OPEN uses 0, others increase strictly, no wrap |
| 20–21 / 22–23 | u16 opcode / flags=0 |
| 24–55 | eight u32 payload words |
| 56–59 | reserved zero |
| 60–63 | CRC-32/ISO-HDLC of bytes 0–59 |

CRC uses reflected polynomial 0xEDB88320, initial/final XOR 0xFFFFFFFF; ASCII
123456789 gives 0xCBF43926; matches Python zlib.crc32. No authentication claim.

| Opcode | Name | Payload / effect |
|---|---|---|
| 1 | OPEN | zero payload, sequence 0; bind session |
| 2 | APPLY | full configuration, idle only; COMMIT and set output enable, no START |
| 3 | START | zero payload; existing clean/valid/enabled/idle checks |
| 4 | SET_RUN | word0 Boolean, remaining zero; pause/resume, not stop |
| 5 | STOP | zero payload; guarded local waveform/CSR reset, invalidates config |
| 6 | RESTART | full configuration, output enable must be 1; reset, COMMIT, START |
| 7 | CLEAR | zero payload; clear CSR errors/DONE; no implicit restart |

Configuration words: MODE=1, unused NCO word=0, start u32, step i32 two's
complement, length u32 in 1..0xFFFFFFFF, repeat Boolean, output enable Boolean,
reserved=0. All start words and signed steps are permitted; arithmetic is modulo
2^32, no frequency clamp. Firmware supplies HIGH=0 for unsigned pairs and sign
extension for step. Zero step gives constant-frequency **chirp**, not MODE_TONE.
True tone mode and high-purity selection are not runtime features of this image.
Changing duration changes enabled-sample count, not wall time while paused.
SET_RUN=0 deasserts sample-valid and holds the last digital I/Q values; it does
not drive zeros or represent an analog RF mute.

## Session, retries and acknowledgement

State encodings: IDLE=0, RECEIVED=1, VALIDATED=2, APPLYING=3, APPLIED=4,
REJECTED=5, ERROR=6. These describe commands, not waveform BUSY or capture DONE.
Firmware writes states 2/3 only after validation and before side effects. Publishes
4/5/6 with result atomically; APPLIED follows CSR/error/sequence and transition
checks. A one-sample START may already have completed: BUSY or real DONE proves
acceptance, not a requirement that it still be running.

OPEN with same token/sequence is idempotent while it is the last cached request.
After later commands, sequence zero is stale. Changing a nonzero existing session
is rejected: reconnect must use the saved token; a new token requires global
reset/redeployment. This conservative subset of 6.4A avoids silent ownership
transfer in B.1. Global reset clears token, sequence, queue, responses and CPU;
local STOP/RESTART does not. No exactly-once claim across global reset/power loss.

One request pending/executing at a time. Last valid session/sequence request bytes
and terminal result are retained. An identical last request republishes the cached
result without action. Same sequence/different bytes is CONFLICT; smaller sequence
is STALE. Validation failures with a new, correctly framed/session sequence consume
that sequence and cache their rejection; framing/session/stale/conflict failures
do not replace the replay cache. Host timeout never implies cancellation: query
status, then retry identical bytes, never invent another sequence automatically.

Errors: OK=0, FRAME=1, CRC=2, SESSION=3, STALE=4, CONFLICT=5, OPCODE=6,
CONFIG=7, BUSY=8, CSR=9, TIMEOUT=10, BUS=11, STATE=12, CAPTURE_BUSY=13.
Malformed envelopes/parameters use REJECTED; execution/bus/timeout failures ERROR.
Transport diagnostic: 0 clear, 1 incomplete/overlength/interrupted frame,
2 inactivity timeout, 3 invalid pointer. Cleared by the next valid publication.
Mailbox busy is an I²C NACK and never replaces the previous result.

Firmware polls bounded transitions at most 4096 iterations. Host command deadline
is 2 seconds plus transport time; upon timeout reconcile state. Idle service loop
is intentionally persistent and never waits indefinitely for a requested action.
No arbitrary delay/CPU mutation test hook is exposed on the wire.

## Results and status

Result is 32 little-endian u32 words (128 bytes): word0 ASCII RS64, word1 version1,
word2/3 session low/high, word4 sequence, word5 opcode, word6 terminal state,
word7 error, word8 CSR STATUS, word9 ERROR_STATUS, word10 CONFIG_SEQUENCE,
word11 waveform-reset epoch; word12..19 last firmware-confirmed applied config;
words20..30 reserved zero; word31 CRC over first124bytes. These config fields
are firmware confirmation, not active CSR readback (CSR reads are shadows).
Issuing local reset clears that confirmed tuple, including on reset timeout.
Successful SET_RUN updates its output-enable field when a confirmed configuration
exists. While reset remains busy, result CSR status/error/sequence fields are zero
(unavailable), and ERROR/TIMEOUT must not be interpreted as an idle/healthy CSR.
Rejected commands preserve the tuple. Cached duplicate
results describe original completion, not live status.

Status: word0 ASCII RT64, word1 version1, word2 command state, word3 pending,
word4 transport diagnostic, word5 epoch, word6 firmware ready (1), word7 local
bus-fault bit, word8..31 zero. Status is a transport snapshot, no CRC; use the
CRC-protected result for parameter confirmation. Live waveform status can be
queried via a serialized CLEAR only if clearing is desired; B.1 status does not
pretend the cached result is live waveform state. GUI must use command state and
cached CSR status with that qualification; richer telemetry belongs to B.2.

## CPU mailbox page, 0x40020000–0x40020FFF

Full-word aligned transactions only, size2/maskF. All other addresses, RO writes,
invalid control values and sizes set sticky local fault and return error/zero on
reads without side effects. Existing CPU memory/map/adapter remain unchanged.

| Offset | Access | Meaning |
|---|---|---|
| 0x000–0x03C | RO | 16 immutable inbox words while pending |
| 0x080–0x0FC | RW | 32 result staging words |
| 0x100 | RO | pending (1 until firmware publishes) |
| 0x104 | WO | state=2 or3 while pending |
| 0x108 | WO | terminal state4/5/6: publish staging and release inbox |
| 0x10C | RW | firmware ready Boolean |
| 0x110 | WO | value1 requests waveform reset; only when drained |
| 0x114 | RO | reset busy Boolean |
| 0x118 | RO | waveform epoch |
| 0x11C | RO | local sticky bus fault |
| 0x120 | RO | legacy capture active (started, not done/error) |
| 0x124 | RO | legacy capture done Boolean |

Native DBus interposer gates old-memory commands and waits for prior response
and adapter readiness. New reads have registered responses; stores have no CPU
response. Waveform accesses stall during local reset. Reset request is accepted
only with no owned Wishbone operation; hold waveform/control reset for four
edges, release, then firmware checks cleared CSR state. CPU, memory, command
mailbox and I²C do not reset. Epoch increments once per local reset.

## Atomicity, stop and capture boundaries

Validate full frame/session/payload before shadow writes or reset. APPLY rejects
BUSY before any write. Write all shadows, verify them, COMMIT once, check sequence,
VALID/clean/error state, then set RUN. START is separate. RESTART validates first,
resets phase and complete CSR, applies whole tuple, enables, STARTs and verifies
acceptance. START alone follows existing engine semantics and does not reset phase;
use STOP followed by APPLY/START, or RESTART, for phase-zero restart.
STOP resets waveform/CSR only. Pause leaves chirp BUSY and cannot
permit COMMIT. Reset is a deliberate phase discontinuity, not phase-continuous
retuning. Failure after reset is not rollback to an old running waveform.

The legacy capture records the first 1024 valid/start samples and freezes until
global reset; B.1 does not rearm it. Any waveform mutation while capture is active
is CAPTURE_BUSY, preserving first capture. Before the first capture, configurations
with length<1024 must not be STARTed (STATE rejection), avoiding a stuck partial
one-shot capture. Such lengths remain configurable and can run once capture is
done, or in future capture-disabled integration. Capture data after subsequent
commands still belongs to the first configuration, not current result metadata.
RT64 readers must not label it dynamically; rearm/metadata/locking are B.2 work.
The original M6.3B build, firmware, readback and evidence remain untouched.
