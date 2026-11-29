"""Offline capture ownership unit checks on either simulator."""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from cocotb_tools.runner import get_runner
p=argparse.ArgumentParser();p.add_argument('--sim',choices=['verilator','icarus'],required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False);o=a.output.resolve();r=get_runner(a.sim)
r.build(sources=[ROOT/'fpga/lifcl40/capture/capture_store.sv',ROOT/'fpga/lifcl40/runtime_config/capture_session.sv'],hdl_toplevel='capture_session',parameters={'LEASE_CYCLES':300,'CAPTURE_CYCLES':2000},build_dir=ROOT/'build/lifcl40/runtime_capture'/('unit-'+a.sim),build_args=['--Wall'] if a.sim=='verilator' else ['-g2012'],timescale=('1ns','1ps'),log_file=o/'build.log')
r.test(hdl_toplevel='capture_session',test_module='verification.runtime_capture.session_cocotb',test_dir=ROOT,results_xml=str(o/'results.xml'),log_file=o/'simulation.log')
import xml.etree.ElementTree as ET
cases=ET.parse(o/'results.xml').findall('.//testcase');assert len(cases)==1 and not any(c.find(t) is not None for c in cases for t in ('failure','error','skipped'))
