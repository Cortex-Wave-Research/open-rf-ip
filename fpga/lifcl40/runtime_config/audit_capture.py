"""Audit actual mapped resources, capture RAM, CPU ROM, board pads and timing."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
D = ROOT / "build/lifcl40/runtime_capture"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    sources = json.loads((D / "source_hashes.json").read_text())
    assert all(sha(ROOT / p) == h for p, h in sources.items())
    assert sources["third_party/vexriscv/VexRiscv.v"] == (
        "0929e8fa42b8f6641fbb4c09b2ca65132ae7cf63777f16010151fa372852463c")
    firmware = json.loads((D / "firmware-manifest.json").read_text())
    assert firmware["result"] == "PASS" and firmware["firmware_profile"] == "runtime-capture-v1"
    assert sha(D / "firmware-build/firmware.bin") == firmware["binary_sha256"]
    assert (D / "firmware.hex").read_bytes() == (D / "firmware-build/firmware.hex").read_bytes()
    cells = json.loads((D / "generic.json").read_text())["modules"]["runtime_capture_top"]["cells"]
    for name in ("core.system.cpu", "core.system.controlled.control.csr",
                 "core.system.controlled.engine.compact.chirp.nco"):
        assert name in cells
    rom = cells["core.system.memory_bus.rom"]
    ram = cells["core.capture.store.ram"]
    for mem in (rom, ram):
        assert mem["type"] == "$mem_v2"
        assert int(mem["parameters"]["WIDTH"], 2) == 32
        assert int(mem["parameters"]["SIZE"], 2) == 1024
    assert int(ram["parameters"]["WR_PORTS"], 2) == 1
    metadata = cells["core.capture.metadata"]
    assert metadata["type"] == "$mem_v2"
    assert int(metadata["parameters"]["WIDTH"], 2) == 32
    assert int(metadata["parameters"]["SIZE"], 2) == 32
    assert int(metadata["parameters"]["WR_PORTS"], 2) == 1
    words = (D / "firmware.hex").read_text().splitlines()
    assert len(words) == 1024
    assert rom["parameters"]["INIT"] == "".join(f"{int(w,16):032b}" for w in reversed(words))
    mapped = json.loads((D / "synth.json").read_text())["modules"]["runtime_capture_top"]
    assert set(mapped["ports"]) == {"clk_12mhz", "scl", "sda", "led0", "led1"}
    kinds = Counter(c["type"] for c in mapped["cells"].values())
    assert kinds["DP16K"] >= 1 and kinds["PDPSC16K"] >= 2
    # Runtime ROM is larger than the board-demo payload; report its actual mapping.
    # Generic INIT equality above checks every ROM word; do not assume one EBR.
    assert {n for n,c in mapped["cells"].items() if c["type"] == "PDPSC16K" and n.startswith("core.capture.store.ram")} == {
        "core.capture.store.ram.0.0", "core.capture.store.ram.0.1"}
    assert kinds["DPR16X4"] > 0
    routed = json.loads((D / "routed.json").read_text())["modules"]["top"]["cells"]
    pins = {n: c["attributes"]["LOC"] for n,c in routed.items() if c["type"] == "SEIO33_CORE"}
    assert set(pins.values()) == {"L13", "F20", "E20", "E17", "F13"} and len(pins) == 5
    for n in pins:
        assert routed[n]["attributes"]["IO_TYPE"] == "LVCMOS33"
    assert pins["sda_BB_B"] == "E20" and pins["led0_OB_O"] == "E17" and pins["led1_OB_O"] == "F13"
    assert next(pin for name,pin in pins.items() if "scl" in name) == "F20"
    pad = routed["sda_BB_B"]
    assert pad["connections"]["O"] and pad["connections"]["T"]
    low = pad["connections"]["I"]
    assert any(c["type"] == "OXIDE_COMB" and c["connections"].get("F") == low
               and int(c["parameters"]["INIT"], 2) == 0 for c in routed.values())
    fasm = (D / "unpacked.fasm").read_text()
    assert "CIB_R0C77__EFB_1_OSC.CONFIG_IP_CORE.MCPERSISTUI2C.DIS" in fasm
    for forbidden in ("PERSISTI2C.EN", "PERSISTI3C.EN", "PERSISTSQUAD.EN",
                      "SLAVE_I2C_PORT.ENABLE", "SLAVE_I3C_PORT.ENABLE", "SLAVE_SPI_PORT.QUAD"):
        assert forbidden not in fasm
    timing = json.loads((D / "timing.json").read_text())
    assert len(timing["fmax"]) == 1
    clock, fmax = next(iter(timing["fmax"].items()))
    assert fmax["constraint"] == 12 and fmax["achieved"] >= 12
    assert "constraining clock net 'clk_12mhz' to 12.00 MHz" in (D / "nextpnr.log").read_text()
    assert (D / "runtime.bit").read_bytes() == (D / "repacked.bit").read_bytes()
    result = dict(result="PASS_OFFLINE_BUILD", physical_validation="NOT_PERFORMED",
        device="LIFCL-40-9BG400C", pins=pins, clock=clock, target_mhz=12,
        fmax_mhz=fmax["achieved"], setup_slack_ns=1000/12-1000/fmax["achieved"],
        utilization={k:v["used"] for k,v in timing["utilization"].items() if v["used"]},
        mapped_cell_types=dict(kinds), firmware_rom_words=1024, capture_bits=32768,
        bitstream="build/lifcl40/runtime_capture/runtime.bit",
        bitstream_sha256=sha(D / "runtime.bit"), firmware=firmware,
        rom_hex_sha256=sha(D / "firmware.hex"), source_hashes=sources,
        tools={name:subprocess.check_output([name, flag], stderr=subprocess.STDOUT,
                                           text=True).strip()
               for name,flag in (("yosys","-V"),("verilator","--version"),
                                 ("nextpnr-nexus","--version"),("prjoxide","--version"))})
    (D / "audit.json").write_text(json.dumps(result, indent=2) + "\n")
    (D / "bitstream.sha256").write_text(result["bitstream_sha256"] + "  " + result["bitstream"] + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
