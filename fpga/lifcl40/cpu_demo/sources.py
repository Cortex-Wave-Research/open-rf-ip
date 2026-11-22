"""Explicit, ordered source manifest for the LIFCL-40-EVN compact CPU demo."""
SOURCES = [
    "rtl/control/openrf_control_pkg.sv", "rtl/control/openrf_wb_slave.sv",
    "rtl/control/openrf_csr_core.sv", "rtl/control/openrf_control.sv",
    "rtl/nco/rf_nco.sv", "rtl/chirp/chirp_controller.sv",
    "rtl/chirp/rf_chirp_nco.sv", "rtl/chirp/rf_chirp_nco_mode.sv",
    "rtl/control/openrf_controlled_chirp.sv",
    "rtl/cpu/openrf_dbus_wishbone.sv", "rtl/cpu/openrf_cpu_memory.sv",
    "rtl/cpu/openrf_vexriscv_system.sv", "third_party/vexriscv/VexRiscv.v",
    "fpga/lifcl40/cpu_demo/cpu_demo_top.sv",
]
