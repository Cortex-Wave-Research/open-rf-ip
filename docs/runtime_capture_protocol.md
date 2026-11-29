# Runtime capture extension 1 — M6.4B.2 frozen contract

This contract precedes implementation. The OR64/RS64/RT64 version1 envelope,
byte order, CRC, session/retry rules and commands1–7 in runtime_protocol.md stay
unchanged. Separate capture profile; original B.1 sources/image remain available.
No change to production CSR ABI, DSP, CPU, numerical models or RFC1 format.

## Commands at 0x2B

Use the same64-byte frame, pointer0x1280, CRC32, one outstanding command and
monotonic sequence. New IDs, otherwise unrecognized by B.1:

| ID | Name | Eight u32 payload words |
|---|---|---|
|8|CAPTURE|Same full configuration as RESTART; enable1 and length>=1024|
|9|LOCK|generation, configuration ID, then six zero words|
|10|RELEASE|generation, configuration ID, lock ticket, then five zero words|
|11|ABORT_CAPTURE|Eight zero words|

CAPTURE validates before side effects, rejects active acquisition or held lock,
begins a new generation, locally resets the waveform, applies all shadows through
the existing COMMIT path, verifies acceptance, arms before START, and waits for
1024 consecutive valid samples. It publishes metadata only after DONE, then
returns APPLIED. Timeout or gap returns ERROR with no valid metadata. No FPGA,
CPU or I²C reset is involved. Every capture is a phase-zero first-chirp prefix;
phase-continuous capture/rearm is not supported. Zero step is constant-frequency
chirp, not an invented runtime MODE_TONE. Repeat and one-shot both supported.

Configuration ID is the successful CAPTURE request sequence within its bound
64-bit session. Also retain actual CSR CONFIG_SEQUENCE and waveform reset epoch.
Generation increments on each accepted BEGIN (including later failed captures),
never wraps: reject BEGIN at0xFFFFFFFF. Invalid requests preserve previous data.
After a valid destructive BEGIN, failures do not restore the previous capture.
A failed CAPTURE is not a rollback: the complete new configuration may already
be active, but no successful capture metadata is published. Waveform generation
may continue after a capture error; STOP is the explicit waveform-reset operation.
ABORT_CAPTURE explicitly invalidates/disarms acquisition and reports an aborted
capture; it does not reset the waveform. A held download lock rejects abort.

New error codes:14 LOCKED,15 STALE_CAPTURE (generation/configuration/ticket),
16 LOCK_EXPIRED,17 CAPTURE_ERROR. Existing errors and command states unchanged.
The result reserved words20–30 stay zero; old decoders remain valid for old
commands. CAPTURE errors use ERROR; validation/identity/lock rejections REJECTED.

## Capture store and compatibility

Wrap unchanged capture_store.sv with separate reset/arm control. Preserve its
1024x32 RAM and RFC1 bytes at0x2A:0x0000–0x100F. Original capture_i2c stays
unchanged. Boot permits the old automatic first capture for commands1–7;
this legacy capture has no runtime metadata. Explicit CAPTURE replaces it only
after validation. During an explicit capture, mutation is rejected until
completion/error or explicit abort. Completed data and metadata survive later
waveform-only operations, retaining their original identities.

Metadata is exposed at0x2A:0x1200–0x127F; other existing read regions retain their
meaning. A small static feature record at0x1180–0x118F is ASCII RCAP, LEu32
extension version1, sample count1024 and metadata bytes128. It identifies this
profile without altering RT64 reserved fields or CP63 legacy status.

## Immutable metadata (128 bytes)

32 little-endian u32 words:

| Word | Meaning |
|---|---|
|0|ASCII RC64|
|1|Metadata version1|
|2|Capture generation|
|3|Configuration ID = accepted CAPTURE request sequence|
|4,5|Session low/high|
|6|Actual waveform reset epoch|
|7|Actual CSR CONFIG_SEQUENCE after verified COMMIT|
|8|Initial phase0|
|9|Actual completed sample count1024|
|10|Flags3: bit0 complete, bit1 phase-zero restart; other bits0|
|11|Capture error0|
|12–19|Full firmware-confirmed eight-word configuration tuple|
|20|Firmware success mailbox0x600D600D|
|21,22,23|I/Q width14, phase width32, nominal sample clock12000000|
|24–30|Reserved0|
|31|CRC-32/ISO-HDLC over first124bytes|

Only acknowledged applied settings may populate metadata. The firmware checks
shadow readback, COMMIT sequence/valid/dirty/error, then copies its confirmed
tuple. Hardware writes samples directly; CPU never copies1024samples into RAM.
Metadata word memory has no reset; an all-word-written mask plus publication
valid bit prevents incomplete/uninitialized data exposure. Reads return zero
until atomic publication. Once published, metadata is immutable until BEGIN or
explicit ABORT. Firmware errors never publish successful metadata.

## Download lock and lease

LOCK validates generation/configuration ID and completed published metadata.
Owner is the existing bound session; ticket equals that LOCK command sequence.
One lock at a time; duplicate request uses existing cached reply without renewed
side effects. A new LOCK while held is LOCKED. Capture-buffer rearm/reset/abort is blocked
while held; waveform-only commands may run without changing frozen capture data.

Lease is720000000 system clocks (60 nominal seconds), with no implicit renewal
from I²C activity or retries. On expiry, ticket is explicitly revoked and lock
state becomes EXPIRED; data stays frozen until another explicit accepted BEGIN.
A new lock may pin the same generation with a new ticket. A disconnected owner
may reconnect using its persisted session/sequence and release, or wait for
expiry; no global reset is needed to clear an abandoned lock. Session replacement
rules remain B.1: losing the session token requires separate global recovery.
Use a fresh session after a known FPGA/global reset; reconnect without reset uses
the persisted session and sequence. IDs are not persistent across FPGA reset.

**A download is provisional until RELEASE succeeds for the exact generation,
configuration ID and ticket.** RELEASE is an atomic validation-and-release, not
an unchecked unlock. Expired/replaced tickets fail even if two raw reads match.
Therefore expiry may permit explicit rearm but can never silently validate an
overwritten download. Client deadline10seconds is below the60second lease; every
transport operation has a deadline. Host timeout is not release or cancellation.
After interrupted reads, restart both complete reads under a valid lock. Never
concatenate fragments from different attempts. No automatic acceptance after
reconnect, power loss, generation/configuration mismatch or failed finalization.

Client sequence: identify RT64/RCAP; OPEN; CAPTURE→APPLIED; read/CRC-check metadata;
LOCK exact IDs; read metadata, RFC1 twice, metadata again; require identical data
and metadata; RELEASE exact ticket→APPLIED; preserve evidence; compare Python.
If metadata changed between initial read and LOCK, reject/reconcile, not relabel.
CRC/double reads provide integrity checks, not cryptographic authentication.

## New CPU MMIO subpage (old mailbox unchanged)

New interposer selection within existing0x40020000 page, offsets0x200–0x2FF:

|Offset|Access|Meaning|
|---|---|---|
|200|RO|State: LEGACY0, PREPARING1, ARMED2, CAPTURING3, COMPLETE4, ERROR5|
|204|RO|Generation|
|208|RO|Capture error: NONE0, GAP1, TIMEOUT2, ABORTED3, FAILED4|
|20C|RO|Lock state FREE0, HELD1, EXPIRED2|
|210|RO|Current/last ticket|
|214|RO|Capture configuration ID|
|218|RO|Actual sample count|
|21C|RO|Metadata valid|
|220|WO|Action BEGIN1, PUBLISH2, ARM3, ABORT4, LOCK5, RELEASE6, FAIL7|
|224|RO|Last action error (protocol error codes), updated on action edge|
|228,22C,230|RW|Expected generation, expected configuration ID, requested ticket|
|234|WO|Set configuration ID while PREPARING, after successful COMMIT|
|280–2FC|WO|32 metadata words; only COMPLETE and unpublished/unlocked|

Actions enforce state/lock/identity checks in hardware and return semantic errors
through224; they do not poison the bus for an expected lock race. Unsupported
addresses, sizes, alignment or register writes remain bus faults. Firmware polls
capture completion at most4096 iterations; hardware capture watchdog120000clocks
also terminates missing-start/valid-gap failures. No hardware test backdoor.
Tests may accelerate watchdog/lease expiry with explicit testbench fault injection.

## Evidence and preservation

Each run uses a new directory and preserves both raw reads, metadata before/after,
command acknowledgements, release proof, CSV, file hashes and acquisition JSON.
Origin is exactly SIMULATED or HARDWARE_READBACK, supplied by the transport, never
inferred from successful comparison. Simulator transports cannot claim hardware.
Hardware provenance still requires owner programming/acquisition records.
Comparator validates hashes/identity/finalization and generates an independent
ChirpModel reference from metadata with phase0/alignment0; no fitted shift,
interpolation or modification of captured values. Earlier evidence/decoders and
reference models remain unchanged.
