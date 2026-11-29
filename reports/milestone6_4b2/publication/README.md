# M6.4A / M6.4B.1 / M6.4B.2 publication checkpoint

**Milestone 6.4B.2: OFFLINE VERIFIED — PHYSICAL RUNTIME VERIFICATION NOT PERFORMED.**

This checkpoint publishes the additive runtime implementation on `master`, based
on `34fdd8a233282df7633eec7b379020163212693a`. The original 244 published files,
including production DSP, canonical VexRiscv, original firmware, independent models
and M6.3B physical evidence, are byte-identical to that baseline. No hardware was
accessed during checkpoint preparation. Runtime physical verification remains M6.4C.

## Implementation and reproduction

- [Architecture investigation](../../milestone6_4a_runtime_configuration_architecture.md).
- [Runtime communication implementation](../../milestone6_4b1_runtime_communication.md)
  and [version 1 protocol](../../../docs/runtime_protocol.md).
- [Runtime capture implementation and owner procedure](../../milestone6_4b2_runtime_capture.md)
  and [capture extension contract](../../../docs/runtime_capture_protocol.md).
- [Communication build/test instructions](../../../fpga/lifcl40/runtime_config/README.md).
- [Capture build/test instructions](../../../fpga/lifcl40/runtime_config/CAPTURE_README.md).

These reports retain their milestone chronology. Statements about uncommitted
work, future B.2 tasks, baseline HEAD, or ignored reports describe their original
investigation/signoff dates. This publication record defines the selected archive.
No production source, runtime RTL, firmware, protocol or test was changed during
publication preparation. Only documentation and derived publication records were added.

The source set includes both firmware profiles/builders, all wrappers and source
lists, host codecs/client/comparator, simulator runners, recovery tests and audits.
A clean export containing only the baseline and publication inventory regenerated
both firmware profiles with identical archived ELF, ROM and payload hashes. Thus
ignored ROM/build outputs are reproducible dependencies, not missing source files.
Existing repository tool/environment setup is required; no tool binaries are bundled.

## Public evidence and checks

[Inventory](inventory.json) lists every new checkpoint file except itself, plus
SHA256 values for all 244 unchanged baseline files. Verify from repository root:

```bash
python3 - <<'PY'
import hashlib, json
from pathlib import Path
p = Path('reports/milestone6_4b2/publication/inventory.json')
m = json.loads(p.read_text())
for group in ('baseline', 'checkpoint'):
    for name, expected in m[group].items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
print('Published source and evidence hashes: PASS')
PY
```

The archive contains original compact build/source/firmware audits, resource and
stack reviews, simulator run/result JSON, and all 18 final serial acquisitions
(nine per simulator). Their binary readbacks, immutable metadata, command and
lock/release proofs and acquisition manifests are unchanged. **All new captures
are SIMULATED**, not physical evidence. Recheck all 18 from this checkout:

```bash
python3 scripts/audit_runtime_capture_sim.py \
  reports/milestone6_4b2/cpu-verilator-02 \
  reports/milestone6_4b2/cpu-icarus-01 \
  --output /tmp/runtime-cross-new.json
python3 verification/runtime/audit_results.py \
  reports/milestone6_4b1/verilator_clean_signoff/result.json \
  reports/milestone6_4b1/icarus_status_signoff/result.json
```

Use a new output path. Individual captures can be checked with
`analysis/verify_runtime_capture.py CAPTURE_DIRECTORY --output NEW_DIRECTORY`.
The full firmware/simulator/build commands are in the linked READMEs; they produce
new local outputs. Full simulations and FPGA implementation were not unnecessarily
rerun for publication; the recorded source/image hashes and clean results were checked.

Fresh checkpoint checks (also repeated in the isolated export where noted):

- 138 tests PASS: 100 runtime host/protocol and 38 original CPU capture parser tests.
- All 18 serial acquisitions independently re-compared: 18,432 complex samples,
  zero I/Q/flag mismatches, zero alignment offset; identical cross-simulator records.
- B.1 command/CPU result audit PASS for both archived simulator runs.
- Both firmware profiles regenerated in isolation; exact ELF/ROM/payload hashes.
- Strict Verilator capture-profile lint PASS in isolation; source/dependency checks PASS.
- Local full signoff integrity audit PASS before publication documentation changes;
  original M6.3B and B.1 bitstream hashes retained, all build source hashes matched.
- Syntax, documentation links, privacy/credential patterns, file sizes and baseline
  preservation checked. No personal home paths or credentials found in the selected files.

Recorded (not newly executed) gates: Verilator/Icarus simulations, 247 baseline
tests, 100 host/protocol tests, 40 legacy parser/capture tests, original CPU capture
(two per simulator), capture-owner tests and recovery tests. The extra recovery
RAM observations contribute 4,096 samples across both simulators, bringing the
historical total to **22,528**. They are direct simulated RAM observations, not
extra serial acquisitions. Synthesis/routing/packing audit PASS: 13,370 COMB,
6,674 FF, four EBR, estimated Fmax 83.724 MHz, setup margin +71.389 ns at 12 MHz.

[Regression summary](regressions.json) is explicitly derived from original XML:
individual test names, durations and outcomes are retained; workstation hostname
and suite timestamps are omitted. Original XML is unchanged locally, with hashes
in that summary. [Local artifact inventory](local-artifacts.json) hashes excluded
historical logs, XML, large timing/netlist data, duplicate artifacts and earlier
failed/interrupted runs. It is a hash inventory, **not a public archive of those files**.
The implementation report preserves the failure history and its limitations.

`scripts/audit_runtime_capture_signoff.py` is the original **local pre-publication
snapshot auditor**: it intentionally requires the original baseline HEAD, private
preservation manifest and local build artifacts. It is retained unchanged as
historical tooling, not advertised as a fresh-clone or post-commit gate. Use the
inventory check and portable capture audits above for the public archive, and
fresh build/test commands for new implementation results.

## Exclusions and next step

Private AGENTS.md and PROJECT_MEMORY.md remain ignored; memory was updated locally.
Build directories, bitstreams, virtual environments, caches, simulator intermediates,
raw machine-specific XML/logs and duplicate CSV comparisons remain local. Original
evidence was neither redacted nor overwritten; the public regression summary is
separately identified. No large bitstream is published. Candidate bitstream hashes
are recorded in the build audits, and the build scripts regenerate the images.

M6.4C should first implement and review a bounded FT2232H channel-B transport
adapter for the existing serialized client, including nine-clock recovery and
lock deadlines. Only after separate hardware authorization should the owner load
one audited image and capture the six documented configurations without reflashing.
Require truthful HARDWARE_READBACK provenance, applied configuration identities,
lock finalization and exact comparisons for every 1,024-sample prefix. No physical
runtime, full-chirp, analog RF or phase-continuous retuning claim is made here.
