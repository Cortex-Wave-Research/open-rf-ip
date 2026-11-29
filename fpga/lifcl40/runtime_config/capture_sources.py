"""Additive B.2 profile; no production or B.1 sources changed."""
from fpga.lifcl40.cpu_demo.sources import SOURCES as BASE
SOURCES=BASE[:-1]+['fpga/lifcl40/capture/capture_store.sv','fpga/lifcl40/capture/capture_i2c.sv']+[
 'fpga/lifcl40/runtime_config/'+p+'.sv' for p in
 ('capture_command_i2c','capture_command_mailbox','runtime_system','capture_session',
  'runtime_capture_core','runtime_capture_top')]
