"""Separate runtime composition with unchanged production sources."""
from fpga.lifcl40.cpu_demo.sources import SOURCES as BASE
SOURCES=BASE[:-1]+['fpga/lifcl40/capture/capture_store.sv','fpga/lifcl40/capture/capture_i2c.sv']+[
 'fpga/lifcl40/runtime_config/'+p+'.sv' for p in
 ('runtime_i2c','runtime_mailbox','runtime_system','runtime_core','runtime_top')]
