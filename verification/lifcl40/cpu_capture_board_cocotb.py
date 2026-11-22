"""Actual board top: configuration initialization, startup reset and capture LEDs."""
import json
import os
from pathlib import Path
import cocotb
from cocotb.triggers import Timer
from models.python.chirp import ChirpModel
from analysis.verify_cpu_capture import CONFIG


@cocotb.test()
async def configured_board_startup(d):
    d.clk_12mhz.value = 0
    d.scl.value = 1
    d.sda.value = 1
    model, reset_edges, samples = ChirpModel(), 0, 0
    core = d.core
    controlled = core.system.chirp.controlled
    for cycle in range(30000):
        d.clk_12mhz.value = 0
        await Timer(41.667,unit="ns")
        reset = bool(d.system_reset.value)
        reset_edges += int(reset)
        expected = model.tick(CONFIG, start=False if reset else bool(controlled.start_pulse.value),
                              enable=False if reset else bool(controlled.run_enable.value), rst=reset)
        d.clk_12mhz.value = 1
        await Timer(41.667,unit="ns")
        actual = (core.i_out.value.to_signed(),core.q_out.value.to_signed(),int(core.valid.value),
                  int(core.chirp_start.value),int(core.chirp_end.value))
        assert actual == tuple(int(expected[k]) for k in ("i","q","valid","chirp_start","chirp_end"))
        assert not int(core.bus_fault.value) and not int(core.error.value) and not int(core.width_error.value)
        if expected["valid"]: samples += 1
        if samples >= 20010: break
    assert samples == 20010 and reset_edges == 5
    assert int(core.mailbox_o.value) == 0x600d600d and int(core.done.value) == 1
    assert int(d.led0.value) == 0 and int(d.led1.value) == 1
    Path(os.environ["CPU_CAPTURE_OUT"],"result.json").write_text(json.dumps(dict(
        result="PASS",samples=samples,reset_edges=reset_edges,physical_validation="NOT_PERFORMED"),indent=2)+"\n")
