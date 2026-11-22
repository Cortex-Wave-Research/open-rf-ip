"""Real CPU firmware, passive bus/model checks and serial readback; no bus injection."""
import json
import os
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer
from models.python import control_registers as R
from models.python.control_plane import ControlPlane
from models.python.chirp import ChirpModel, ChirpConfig
from verification.cpu.dbus_observer import DBusObserver, request_payload
from verification.cpu.wishbone_observer import completion, csr_state
from analysis.verify_cpu_capture import CONFIG, expected_rows, compare
from fpga.lifcl40.cpu_capture.read_cpu_capture import decode_status, save_capture
from fpga.lifcl40.capture.capture_format import decode


async def boot(d, samples_required):
    """Observe each edge, including real CPU ownership of every CSR request."""
    core, system = d.core, d.core.system
    control = system.chirp.controlled.control
    model, engine, dbus = ControlPlane(False, 1), ChirpModel(), DBusObserver()
    queue, pending, transcript, samples = [], None, [], []
    previous = None
    busy = False
    events = {}
    d.clk.value = 0
    d.rst.value = 1
    d.scl.value = 1
    d.master_low.value = 0
    def value(h, n):
        return int(getattr(h, n).value)
    for cycle in range(40000):
        reset = cycle < 8
        d.clk.value = 0
        d.rst.value = reset
        await Timer(5, unit="ns")
        request = None
        if not reset:
            dbus.check(system, cycle)
            assert not value(system, "i_error")
            if value(system, "d_valid") and value(system, "d_ready"):
                address = value(system, "d_address")
                if address >> 16 == 0x4000:
                    req = request_payload(system, "d_address", "d_wr", "d_data", "d_mask")
                    queue.append((address & 65535, *req[1:]))
            bus_req = None
            if value(system, "wb_cyc") or value(system, "wb_stb"):
                bus_req = request_payload(system, "wb_addr", "wb_we", "wb_wdata", "wb_sel")
                owned = pending[0] if pending else (queue[0] if queue else None)
                assert owned == bus_req and owned is not None
                assert value(system, "wb_cyc") and value(system, "wb_stb")
            if value(system, "wb_ack") or value(system, "wb_err"):
                assert pending is not None
                req, answer = pending
                response = value(system, "wb_rdata") if not req[1] or answer[1] else None
                completion(req, bus_req, value(system,"wb_cyc"), value(system,"wb_stb"),
                           value(system,"wb_ack"), value(system,"wb_err"), response, answer)
                dbus.wishbone(req, answer)
                pending = None
            if value(control, "req"):
                request = request_payload(control, "addr", "we", "wdata", "sel")
                assert queue and queue.pop(0) == request
                transcript.append([cycle, *request])
        config = ChirpConfig(model.pair(R.ADDR_CHIRP_START_LO, True),
                             model.pair(R.ADDR_CHIRP_STEP_LO, True),
                             model.active[R.ADDR_CHIRP_LENGTH],
                             bool(model.active[R.ADDR_CHIRP_CONFIG] & 1))
        if model.start:
            assert config == CONFIG
            events["start_accept"] = cycle
        expected = engine.tick(config, start=model.start, enable=model.run and model.valid, rst=reset)
        done_event = previous and previous["valid"] and previous["chirp_end"]
        answer = model.tick(request, busy=busy, completion=bool(done_event), reset=reset)
        if reset:
            busy = False
        elif "start_accept" in events:
            busy = True
        if request:
            assert pending is None
            pending = (request, answer)
        d.clk.value = 1
        await Timer(5, unit="ns")
        csr_state(control.csr, model)
        actual = (core.i_out.value.to_signed(), core.q_out.value.to_signed(),
                  value(core,"valid"), value(core,"chirp_start"), value(core,"chirp_end"))
        assert actual == tuple(int(expected[k]) for k in ("i","q","valid","chirp_start","chirp_end")), (cycle,actual,expected)
        assert not value(core,"bus_fault") and not value(core,"width_error") and not value(core,"error")
        assert value(core,"mailbox_o") >> 16 != 0xdead
        if expected["valid"]:
            samples.append((len(samples), *actual))
            events.setdefault("first_sample", cycle)
        if value(core,"mailbox_o") == 0x600d600d:
            events.setdefault("firmware_ready", cycle)
        if value(core,"done"):
            events.setdefault("capture_done", cycle)
        previous = expected
        if len(samples) >= samples_required:
            break
    else:
        raise AssertionError("CPU boot/sample timeout")
    assert model.errors == 0 and model.sequence == 1 and config == CONFIG
    if samples_required >= 1025:
        assert not queue and pending is None and dbus.pending is None
        assert events["first_sample"] == events["start_accept"] + 1
        assert events["capture_done"] == events["first_sample"] + 1024
        assert events["first_sample"] < events["firmware_ready"] < events["capture_done"]
        assert samples[:1024] == expected_rows()
        assert int(d.led0.value) == 0 and int(d.led1.value) == 1
    return dict(events=events, csr_transcript=transcript, checked_samples=len(samples),
                mismatch_counts=dict(I=0,Q=0,valid=0,chirp_start=0,chirp_end=0))


class I2C:
    def __init__(self, d, half=200):
        self.d, self.half = d, half

    async def wait(self):
        await Timer(self.half, unit="ns")

    async def start(self):
        d = self.d
        d.scl.value=0; d.master_low.value=0; await self.wait()
        d.scl.value=1; await self.wait()
        d.master_low.value=1; await self.wait()
        d.scl.value=0; await self.wait()

    async def stop(self):
        d = self.d
        d.scl.value=0; d.master_low.value=1; await self.wait()
        d.scl.value=1; await self.wait()
        d.master_low.value=0; await self.wait()

    async def send(self, value, ack=True):
        d = self.d
        for bit in range(7,-1,-1):
            d.scl.value=0; d.master_low.value=not bool(value & (1<<bit)); await self.wait()
            d.scl.value=1; await self.wait()
        d.scl.value=0; d.master_low.value=0; await self.wait()
        d.scl.value=1; await self.wait()
        assert (int(d.sda.value)==0) == ack
        d.scl.value=0; await self.wait()

    async def receive(self, more):
        d, value = self.d, 0
        d.master_low.value=0
        for _ in range(8):
            d.scl.value=0; await self.wait()
            d.scl.value=1; await self.wait()
            value=(value<<1)|int(d.sda.value)
        d.scl.value=0; d.master_low.value=more; await self.wait()
        d.scl.value=1; await self.wait()
        d.scl.value=0; await self.wait()
        d.master_low.value=0
        return value

    async def read(self, offset, count):
        await self.start(); await self.send(0x54)
        await self.send(offset>>8); await self.send(offset&255)
        await self.start(); await self.send(0x55)
        data=bytes([await self.receive(i<count-1) for i in range(count)])
        await self.stop()
        return data


@cocotb.test()
async def real_cpu_capture_and_serial_readback(d):
    # Reset while partially captured: stale RAM must never appear as a done image.
    partial = await boot(d, 137)
    assert int(d.core.done.value) == 0 and int(d.core.store.active.value) == 1
    full = await boot(d, 20010)
    d.clk.value = 0
    clock = cocotb.start_soon(Clock(d.clk, 10, unit="ns").start())
    await Timer(31, unit="ns")
    bus = I2C(d)
    await bus.start(); await bus.send(0x52, ack=False); await bus.stop()
    # 240 system clocks per half-bit corresponds to 25 kHz at native 12 MHz.
    bus.half = 2400
    status = await bus.read(0x1100,16)
    decode_status(status)
    assert await bus.read(0,16) == b"RFC1\x01\x01\x00\x04\x04\x0e" + bytes(6)
    bus.half = 200  # full payload: 20 clocks/half-bit, stressed faster readback
    images = []
    for _ in range(2):
        image = bytearray()
        for offset in range(0,4112,64):
            image.extend(await bus.read(offset,min(64,4112-offset)))
        images.append(bytes(image))
    assert images[0] == images[1]
    assert decode(images[0]) == expected_rows()
    assert await bus.read(0x1100,16) == status
    assert await bus.read(4112,4) == bytes(4)
    assert await bus.read(16+1020,12) == images[0][1036:1048]
    assert int(d.led0.value) == 0 and int(d.led1.value) == 1
    clock.cancel()
    out = Path(os.environ["CPU_CAPTURE_OUT"])
    capture = out / "simulated_cpu_1024.csv"
    save_capture(capture, images[0], status, evidence_kind="simulation")
    result, _ = compare(capture)
    assert result["result"] == "PASS"
    (out / "result.json").write_text(json.dumps(dict(result="PASS", physical_validation="NOT_PERFORMED",
        partial_reset=partial, full=full, payload_bytes=len(images[0]), double_read=True,
        status_hex=status.hex(), raw_sha256=result["acquisition"]["raw_sha256"],
        comparison={k:result[k] for k in ("sample_count","mismatch_counts","alignment_offset")}),indent=2)+"\n")


@cocotb.test()
async def reset_aborts_i2c_and_restarts_cpu(d):
    # Reset during a pointer transaction, then prove a fresh first capture.
    await boot(d, 1025)
    d.clk.value = 0
    clock = cocotb.start_soon(Clock(d.clk,10,unit="ns").start())
    await Timer(31,unit="ns")
    bus = I2C(d)
    await bus.start(); await bus.send(0x54); await bus.send(0x11)
    d.rst.value = 1
    await Timer(100,unit="ns")
    assert int(d.core.done.value) == 0 and int(d.core.sda_low.value) == 0
    clock.cancel()
    await boot(d, 1025)
