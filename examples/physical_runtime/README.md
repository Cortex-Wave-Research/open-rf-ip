# M6.4C public physical capture dataset

Three byte-identical copies of the owner-operated 500 kHz, 1 MHz and 2 MHz
capture evidence sets. No original sample, protocol frame or CSV was edited.
Generation/configuration IDs are 1/1, 2/4 and 3/7. Each contains 1,024 complex
signed 14-bit I/Q records. The manifest hashes the raw evidence; the public
inventory additionally hashes CSV and comparison files.

USB serials, workstation paths, operational journals and event logs are excluded.
The numeric session identifier inside the protocol frames is retained because
it is required for association/CRC validation; it is not an authentication key.
Do not reuse it for a new hardware session.

## Offline numerical reproduction from a fresh clone

Install `requirements-dev.txt` (no USB library or FPGA connection needed), then:

```sh
python analysis/verify_runtime_capture.py examples/physical_runtime/run-1/capture --output /tmp/openrf-public-500
python analysis/verify_runtime_capture.py examples/physical_runtime/run-2/capture --output /tmp/openrf-public-1000
python analysis/verify_runtime_capture.py examples/physical_runtime/run-3/capture --output /tmp/openrf-public-2000
```

Output directories must be new. Every result must be PASS with zero I/Q and flag
mismatches, zero alignment offset and zero maximum/RMS error. The unchanged
independent Python model regenerates references from the acknowledged metadata.
Raw/CSV equality, two raw reads, CRCs, CAPTURE/LOCK/RELEASE identities and hashes
are checked. No normalization or sample shifting is permitted.

The complete original C13 plotting workflow also validates private journal/event
chains and thus requires locally retained owner files; it is not reproducible
from this public subset alone. The seven verified PNGs and their original hash
inventory are published unchanged. Exact numerical verification **is** reproducible
from these included inputs. The optional poster is conceptual, not numerical data.

HARDWARE_READBACK records the owner acquisition path, not authenticated hardware
identity. Same-bitstream operation is owner-reported and supported by locally
validated session/acknowledgment continuity. No continuous programming audit was
performed. Frequencies use nominal 12 MHz, FTWs 178956971/357913941/715827883;
step zero, length 10,000, repeat enabled and phase-zero restart. Only the first
1,024 samples per configuration are measured, with no analog RF claim.
