#!/usr/bin/env bash
# Reproducible CPU-integrated board bitstream build; never invokes a programmer.
set -euo pipefail
cd "$(dirname "$0")/../../.."
out=build/lifcl40/cpu_demo
mkdir -p "$out"
set -x
.venv/bin/python scripts/generate_control_registers.py --check
.venv/bin/python scripts/build_vexriscv_firmware.py --board-demo --output "$out/firmware-build"
cp "$out/firmware-build/firmware.hex" "$out/firmware.hex"
cp "$out/firmware-build/manifest.json" "$out/firmware-manifest.json"
verilator --lint-only --Wall --timescale 1ns/1ps --top-module cpu_demo_top \
  -Irtl/nco verification/cpu/vexriscv_waivers.vlt \
  $(.venv/bin/python -c 'import sys;sys.path.insert(0,".");from fpga.lifcl40.cpu_demo.sources import SOURCES;print(" ".join(SOURCES))') \
  > "$out/lint.log" 2>&1
.venv/bin/python - "$out/synth.ys" "$out/synth.json" <<'PY'
from pathlib import Path
import sys
from fpga.lifcl40.cpu_demo.sources import SOURCES
Path(sys.argv[1]).write_text(
    "read_verilog -sv -Irtl/nco " + " ".join(SOURCES) + "\n"
    "hierarchy -check -top cpu_demo_top\n"
    "synth_nexus -family lifcl -top cpu_demo_top -json " + sys.argv[2] + "\n"
    "check -assert\nstat\n")
PY
.venv/bin/python - "$out/generic.ys" "$out/generic.json" <<'PY'
from pathlib import Path
import sys
from fpga.lifcl40.cpu_demo.sources import SOURCES
Path(sys.argv[1]).write_text(
    "read_verilog -sv -Irtl/nco " + " ".join(SOURCES) + "\n"
    "hierarchy -check -top cpu_demo_top\nproc\nflatten\nmemory_collect\nopt\n"
    "check -assert\nwrite_json " + sys.argv[2] + "\n")
PY
yosys -Q -T -l "$out/generic-yosys.log" -s "$out/generic.ys"
yosys -Q -T -l "$out/yosys.log" -s "$out/synth.ys"
nextpnr-nexus --device LIFCL-40-9BG400C --json "$out/synth.json" \
  --pdc fpga/lifcl40/cpu_demo/cpu_demo.pdc --freq 12 --seed 1 --threads 1 \
  --write "$out/routed.json" --fasm "$out/routed.fasm" \
  --report "$out/timing.json" --detailed-timing-report --log "$out/nextpnr.log"
prjoxide pack "$out/routed.fasm" "$out/cpu_demo.bit"
prjoxide unpack "$out/cpu_demo.bit" "$out/unpacked.fasm"
prjoxide pack "$out/unpacked.fasm" "$out/repacked.bit"
cmp "$out/cpu_demo.bit" "$out/repacked.bit"
sha256sum "$out/cpu_demo.bit" > "$out/bitstream.sha256"
.venv/bin/python fpga/lifcl40/cpu_demo/audit.py
