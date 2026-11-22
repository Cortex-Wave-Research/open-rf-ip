"""Audit CPU-demo synthesis hierarchy, board pins/timing, ROM and packed image."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
D = ROOT / "build/lifcl40/cpu_demo"

def run(*args):
    result = subprocess.run(args, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, check=True)
    return result.stdout.strip()

firmware = json.loads((D / "firmware-manifest.json").read_text())
assert firmware["result"] == "PASS" and firmware["instructions"] > 0
assert firmware["firmware_profile"] == "board-demo"
assert firmware["sources"] == ["firmware/start.S", "firmware/board_demo.c"]
hex_image = (D / "firmware.hex").read_text().splitlines()
assert len(hex_image) == 1024 and all(re.fullmatch(r"[0-9a-fA-F]{8}", x) for x in hex_image)
assert hashlib.sha256((D / "firmware.hex").read_bytes()).hexdigest() == hashlib.sha256(
    (D / "firmware-build/firmware.hex").read_bytes()).hexdigest()

# The generic pre-map netlist preserves hierarchy names and the $readmemh image.
generic = json.loads((D / "generic.json").read_text())["modules"]["cpu_demo_top"]
gcells = generic["cells"]
assert "system.cpu" in gcells
assert "system.chirp.controlled.control.csr" in gcells
assert "system.chirp.controlled.engine.compact.chirp.nco" in gcells
rom = gcells["system.memory_bus.rom"]
assert rom["type"] == "$mem_v2"
assert int(rom["parameters"]["WIDTH"], 2) == 32
assert int(rom["parameters"]["SIZE"], 2) == 1024
expected_init = "".join(format(int(word, 16), "032b") for word in reversed(hex_image))
assert rom["parameters"]["INIT"] == expected_init, "Synthesized firmware ROM differs from firmware.hex"

routed = json.loads((D / "routed.json").read_text())["modules"]["top"]["cells"]
expected = {"system.chirp.controlled.control.bus_adapter.wb_clk_i_IB_O": "L13",
            "cpu_ready_n_OB_O": "E17",
            "waveform_active_n_OB_O": "F13"}
pins = {}
for cell, pin in expected.items():
    attrs = routed[cell]["attributes"]
    assert attrs["LOC"] == pin and attrs["IO_TYPE"] == "LVCMOS33"
    pins[cell] = {"pin": pin, "io_type": attrs["IO_TYPE"], "bel": attrs["NEXTPNR_BEL"]}

timing = json.loads((D / "timing.json").read_text())
assert len(timing["fmax"]) == 1
clock, fmax = next(iter(timing["fmax"].items()))
assert abs(fmax["constraint"] - 12) < 1e-6 and fmax["achieved"] >= 12
util = {k: v["used"] for k, v in timing["utilization"].items() if v["used"]}
assert util.get("OXIDE_FF", 0) > 1000 and util.get("OXIDE_COMB", 0) > 1000
assert util.get("OXIDE_EBR", 0) >= 1 and not any(k.startswith("MULT") and v for k,v in util.items())
assert "constraining clock net 'clk_12mhz' to 12.00 MHz" in (D / "nextpnr.log").read_text()
mapped = json.loads((D / "synth.json").read_text())["modules"]["cpu_demo_top"]["cells"]
from collections import Counter
mapped_types = Counter(cell["type"] for cell in mapped.values())
assert mapped_types["FD1P3IX"] > 1000 and mapped_types["LUT4"] > 1000
assert mapped_types["DP16K"] == 1, "Compact waveform ROM was not mapped"
assert mapped_types["DPR16X4"] >= 1, "CPU register file memory missing"
bit = D / "cpu_demo.bit"
assert bit.read_bytes() == (D / "repacked.bit").read_bytes()
assert (D / "unpacked.fasm").stat().st_size > 0

result = {
    "result": "PASS_OFFLINE_BITSTREAM_PREPARED", "physical_validation": "NOT_PERFORMED",
    "device": "LIFCL-40-9BG400C", "profile": "compact chirp",
    "clock": {"net": clock, "constraint_mhz": fmax["constraint"],
              "achieved_mhz": fmax["achieved"],
              "setup_slack_ns": 1000/12 - 1000/fmax["achieved"]},
    "utilization": util, "pins": pins,
    "mapped_cell_types": dict(mapped_types),
    "cpu_firmware_rom": {"words": 1024, "width": 32, "init_matches_hex": True},
    "firmware_sha256": firmware["binary_sha256"],
    "rom_hex_sha256": hashlib.sha256((D/"firmware.hex").read_bytes()).hexdigest(),
    "bitstream": str(bit.relative_to(ROOT)),
    "bitstream_sha256": hashlib.sha256(bit.read_bytes()).hexdigest(),
    "tools": {"yosys": run("yosys", "-V"), "nextpnr": run("nextpnr-nexus", "--version"),
              "prjoxide": run("prjoxide", "--version"), "verilator": run("verilator", "--version")},
}
(D / "audit.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
