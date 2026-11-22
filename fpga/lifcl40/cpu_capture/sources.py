"""Reuse the CPU demo's ordered production sources without its board top."""
from fpga.lifcl40.cpu_demo.sources import SOURCES as CPU_SOURCES

SOURCES = CPU_SOURCES[:-1] + [
    "fpga/lifcl40/capture/capture_store.sv",
    "fpga/lifcl40/capture/capture_i2c.sv",
    "fpga/lifcl40/cpu_capture/cpu_capture_core.sv",
    "fpga/lifcl40/cpu_capture/cpu_capture_top.sv",
]
