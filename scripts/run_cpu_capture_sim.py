"""Offline CPU/capture simulation, using identical tests in Verilator and Icarus."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cocotb_tools.runner import get_runner
from fpga.lifcl40.cpu_capture.sources import SOURCES


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sim", choices=("verilator","icarus"), default="verilator")
    p.add_argument("--seed", type=int, default=6302)
    p.add_argument("--board", action="store_true", help="exercise actual board startup/pad top")
    p.add_argument("--output", type=Path, required=True, help="new evidence directory")
    a = p.parse_args()
    evidence = a.output.resolve()
    evidence.mkdir(parents=True,exist_ok=False)
    out = ROOT / "build/lifcl40/cpu_capture" / ("sim-" + a.sim + ("-board" if a.board else ""))
    src = SOURCES if a.board else SOURCES[:-1] + ["fpga/lifcl40/cpu_capture/cpu_capture_sim.sv"]
    top = "cpu_capture_top" if a.board else "cpu_capture_sim"
    args = ["--Wall", "--x-initial", "unique", "--x-assign", "unique",
            str(ROOT / "verification/cpu/vexriscv_waivers.vlt")]
    if a.sim == "icarus":
        src = ["verification/cpu/simulation_time.sv"] + [s for s in src if not s.endswith("VexRiscv.v")] + ["third_party/vexriscv/VexRiscv.v"]
        args = ["-g2012", "-Wall"]
    runner = get_runner(a.sim)
    runner.build(sources=[ROOT/s for s in src],includes=[ROOT/"rtl/nco"],
        hdl_toplevel=top,build_dir=out,build_args=args,
        timescale=("1ns","1ps"),log_file=evidence/"build.log")
    if re.search(r"(?i)\bwarning", (evidence/"build.log").read_text()):
        raise RuntimeError("Simulation build warnings require review")
    test_args = [f"+verilator+seed+{a.seed}", "+verilator+rand+reset+2"] if a.sim == "verilator" else []
    module = "verification.lifcl40.cpu_capture_board_cocotb" if a.board else "verification.lifcl40.cpu_capture_cocotb"
    runner.test(hdl_toplevel=top,test_module=module,
        test_dir=ROOT,results_xml=str(evidence/"results.xml"),log_file=evidence/"simulation.log",
        extra_env={"CPU_CAPTURE_OUT":str(evidence)},test_args=test_args,seed=a.seed)
    cases = ET.parse(evidence/"results.xml").findall(".//testcase")
    if len(cases) != (1 if a.board else 2) or any(c.find(tag) is not None for c in cases for tag in ("failure","error","skipped")):
        raise RuntimeError("CPU capture simulation failed; see results.xml and simulation.log")
    result = json.loads((evidence/"result.json").read_text())
    assert result["result"] == "PASS"
    (evidence/"run.json").write_text(json.dumps(dict(simulator=a.sim,seed=a.seed,tests=len(cases),result="PASS"),indent=2)+"\n")
    print(f"{a.sim}: {len(cases)} CPU capture tests PASS, seed {a.seed}")


if __name__ == "__main__":
    main()
