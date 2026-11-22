"""Run a focused Verilator simulation of the board top and autonomous demo ROM."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fpga.lifcl40.cpu_demo.sources import SOURCES

from cocotb_tools.runner import get_runner

out = ROOT / "build/lifcl40/cpu_demo/simulation"
out.mkdir(parents=True, exist_ok=True)
runner = get_runner("verilator")
sources = SOURCES[:-1] + ["fpga/lifcl40/cpu_demo/cpu_demo_top.sv"]
runner.build(sources=[ROOT / path for path in sources], includes=[ROOT / "rtl/nco"],
             hdl_toplevel="cpu_demo_top", build_dir=out, always=True,
             build_args=["--Wall", "--x-initial", "unique", "--x-assign", "unique",
                         str(ROOT / "verification/cpu/vexriscv_waivers.vlt")],
             timescale=("1ns", "1ps"), log_file=out / "build.log")
runner.test(hdl_toplevel="cpu_demo_top", test_module="verification.lifcl40.cpu_demo_cocotb",
            test_dir=ROOT, results_xml=str(out / "results.xml"),
            log_file=out / "simulation.log")
cases = ET.parse(out / "results.xml").findall(".//testcase")
if not cases or any(case.find("failure") is not None or case.find("error") is not None
                    or case.find("skipped") is not None for case in cases):
    raise SystemExit("CPU board demo simulation failed; inspect simulation/simulation.log")
print("CPU board demo simulation PASS")
