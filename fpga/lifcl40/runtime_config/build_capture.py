"""Offline M6.4B.2 build: firmware, strict lint, Yosys, routing, pack and audit."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from fpga.lifcl40.runtime_config.capture_sources import SOURCES
from scripts.build_runtime_capture_firmware import build

D = ROOT / "build/lifcl40/runtime_capture"
PDC = "fpga/lifcl40/capture/capture.pdc"
SETTINGS = """CIB_R0C77__EFB_1_OSC.SYSCONFIG.SLAVE_I2C_PORT.DISABLE
CIB_R0C75__EFB_0.SYSCONFIG.SLAVE_I3C_PORT.DISABLE
CIB_R0C77__EFB_1_OSC.SYSCONFIG.SLAVE_SPI_PORT.DISABLE
CIB_R0C77__EFB_1_OSC.CONFIG_IP_CORE.MCPERSISTUI2C.DIS
"""


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def run(name, args):
    (D / (name + "-command.json")).write_text(json.dumps(args, indent=2) + "\n")
    print(name, flush=True)
    with (D / (name + ".log")).open("w") as log:
        subprocess.run(args, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)


def main():
    D.mkdir(parents=True, exist_ok=True)
    provenance = SOURCES + [
        "rtl/nco/sine_lut_12b.svh", "firmware/start.S", "firmware/runtime_capture/control.c",
        "firmware/openrf.h", "firmware/link.ld", "scripts/build_runtime_capture_firmware.py",
        "scripts/build_runtime_firmware.py",
        "fpga/lifcl40/cpu_demo/sources.py", "fpga/lifcl40/runtime_config/capture_sources.py",
        "fpga/lifcl40/runtime_config/build_capture.py", "fpga/lifcl40/runtime_config/audit_capture.py",
        "verification/cpu/vexriscv_waivers.vlt", PDC,
    ]
    before = {p: sha(ROOT / p) for p in provenance}
    (D / "source_hashes.json").write_text(json.dumps(before, indent=2) + "\n")
    run("register-check", [sys.executable, "scripts/generate_control_registers.py", "--check"])
    build(D / "firmware-build")
    shutil.copyfile(D / "firmware-build/firmware.hex", D / "firmware.hex")
    shutil.copyfile(D / "firmware-build/manifest.json", D / "firmware-manifest.json")
    run("lint", ["verilator", "--lint-only", "--Wall", "--timescale", "1ns/1ps",
                 "--top-module", "runtime_capture_top", "-Irtl/nco",
                 "verification/cpu/vexriscv_waivers.vlt", *SOURCES])
    read = "read_verilog -sv -Irtl/nco " + " ".join(SOURCES) + "\n"
    generic = (read + "hierarchy -check -top runtime_capture_top\nproc\nflatten\n"
               "memory_collect\nopt\ncheck -assert\nwrite_json " + str(D / "generic.json") + "\n")
    mapped = (read + "hierarchy -check -top runtime_capture_top\n"
              "synth_nexus -family lifcl -top runtime_capture_top -json " + str(D / "synth.json") +
              "\ncheck -assert\nstat\n")
    for name, script in (("generic", generic), ("synth", mapped)):
        (D / (name + ".ys")).write_text(script)
        run(name, ["yosys", "-Q", "-T", "-s", str(D / (name + ".ys"))])
    run("nextpnr", ["nextpnr-nexus", "--device", "LIFCL-40-9BG400C",
        "--json", str(D / "synth.json"), "--pdc", PDC, "--freq", "12", "--seed", "1",
        "--threads", "1", "--write", str(D / "routed.json"),
        "--fasm", str(D / "routed.fasm"), "--report", str(D / "timing.json"),
        "--detailed-timing-report"])
    (D / "packed.fasm").write_text((D / "routed.fasm").read_text() + "\n" + SETTINGS)
    run("pack", ["prjoxide", "pack", str(D / "packed.fasm"), str(D / "runtime.bit")])
    run("unpack", ["prjoxide", "unpack", str(D / "runtime.bit"), str(D / "unpacked.fasm")])
    run("repack", ["prjoxide", "pack", str(D / "unpacked.fasm"), str(D / "repacked.bit")])
    assert (D / "runtime.bit").read_bytes() == (D / "repacked.bit").read_bytes()
    assert before == {p: sha(ROOT / p) for p in provenance}, "Source changed during build"
    run("audit", [sys.executable, "fpga/lifcl40/runtime_config/audit_capture.py"])
    print((D / "audit.json").read_text())


if __name__ == "__main__":
    main()
