"""Functional board-wrapper smoke test with the autonomous board firmware image."""
import cocotb
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def boots_configures_and_repeats_compact_chirp(dut):
    dut.clk_12mhz.value = 0

    async def clock():
        dut.clk_12mhz.value = 0
        await Timer(5, unit="ns")
        dut.clk_12mhz.value = 1
        await Timer(5, unit="ns")

    samples = starts = ends = 0
    ready_seen = False
    for _ in range(50000):
        await clock()
        mailbox = int(dut.mailbox_o.value)
        if mailbox == 0x600D600D:
            ready_seen = True
        assert int(dut.bus_fault.value) == 0, f"CPU integration bus fault, mailbox={mailbox:08x}"
        if mailbox & 0xFFFF0000 == 0xDEAD0000:
            raise AssertionError(f"board firmware reported failure {mailbox:08x}")
        if ready_seen and int(dut.sample_valid.value):
            samples += 1
            starts += int(dut.chirp_start.value)
            ends += int(dut.chirp_end.value)
        if ready_seen and ends >= 2 and samples >= 20000:
            break
    assert ready_seen, "CPU did not reach the firmware success mailbox"
    assert samples >= 20000, f"repeat waveform did not sustain samples: {samples}"
    assert starts >= 2 and ends >= 2, f"repeat markers missing: starts={starts}, ends={ends}"
    assert int(dut.cpu_ready_n.value) == 0, "D3 ready indicator is not asserted"
    assert int(dut.waveform_active_n.value) == 0, "D4 waveform-data indicator is not asserted"
