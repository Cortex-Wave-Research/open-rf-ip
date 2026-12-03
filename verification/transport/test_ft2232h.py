"""Offline mocks only. No production worker is ever started by these tests."""
import asyncio
import functools
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from host.ft2232h_transport import (
    _Bus, _worker, Ft2232hTransport, NackError, RecoveryRequired,
    TransportError, TransportTimeout, URL, FREQUENCY,
)
from host.runtime_capture_client import Client
from host.runtime_capture_protocol import Config, Op, encode
from verification.runtime_capture.test_evidence import evidence
from verification.runtime_capture.test_client import Transport


class FakeNack(Exception):
    pass


@pytest.mark.parametrize('url', [None, 'ftdi://ftdi:2232h:OFFLINE_TEST/2'])
def test_public_device_selection_is_inert(url):
    import os
    env = dict(os.environ)
    env.pop('OPENRF_FTDI_URL', None)
    if url is not None:
        env['OPENRF_FTDI_URL'] = url
    code = ('import sys; from host.ft2232h_transport import URL; '
            'assert "pyftdi.i2c" not in sys.modules; print(URL)')
    result = subprocess.run([sys.executable, '-c', code], env=env,
                            capture_output=True, text=True, check=True)
    assert result.stdout.strip() == (url or 'ftdi://ftdi:2232h:SERIAL_REQUIRED/2')


def mock_worker(connection, path=None, mode='normal'):
    """Run the production worker with a mocked PyFtdi module, never USB."""
    from pathlib import Path
    backing = Transport(Path(path)) if path else None

    class Port:
        def __init__(self, address):
            self.address = address
            self.pointer = 0

        def write(self, data, **kwargs):
            if mode == 'nack':
                raise FakeNack('single attempt')
            if mode == 'disconnect':
                raise OSError('USB disconnected')
            self.pointer = int.from_bytes(data[:2], 'big')
            if backing:
                asyncio.run(backing.write(self.address, self.pointer, data[2:]))

        def read(self, count, **kwargs):
            if mode == 'hang':
                time.sleep(60)
            if backing:
                result = asyncio.run(backing.read(self.address, self.pointer, count))
                if mode == 'download_disconnect' and count == 4112:
                    raise OSError('download interrupted')
                if mode == 'expired_lock' and self.address == 0x2b and self.pointer == 0x1300 and int.from_bytes(backing.frames[-1][20:22], 'little') == Op.RELEASE:
                    import struct
                    from verification.runtime_capture.test_capture_protocol import pack
                    words = list(struct.unpack('<32I', result))
                    words[6:8] = [6, 16]  # ERROR / LOCK_EXPIRED, with valid CRC
                    result = pack(words)
                return result
            return bytes(count - (mode == 'short'))

        def exchange(self, pointer, count, **kwargs):
            self.pointer = int.from_bytes(pointer, 'big')
            return self.read(count, **kwargs)

    class Controller:
        def set_retry_count(self, value):
            assert value == 1

        def configure(self, url, **kwargs):
            assert url == URL and kwargs == dict(frequency=FREQUENCY, clockstretching=False)
            if mode == 'open_fail':
                raise OSError('configure failure')
            if mode == 'open_hang':
                time.sleep(60)

        def get_port(self, address):
            assert address in (0x2a, 0x2b)
            return Port(address)

        def close(self):
            if mode == 'close_hang':
                time.sleep(60)

    sys.modules['pyftdi.i2c'] = SimpleNamespace(I2cController=Controller, I2cNackError=FakeNack)
    _worker(connection)


def adapter(path=None, mode='normal', timeout=.5, open_timeout=3):
    t = Ft2232hTransport(timeout, open_timeout)
    t.evidence_kind = 'SIMULATED'
    t._worker_target = functools.partial(mock_worker, path=str(path) if path else None, mode=mode)
    return t


@pytest.fixture
def bus():
    controller = Mock()
    controller.get_port.side_effect = lambda a: ports[a]
    ports = {a: Mock() for a in (0x2a, 0x2b)}
    b = _Bus(controller)
    b.open()
    return b, controller, ports


def test_configuration_and_cleanup(bus):
    b, c, _ = bus
    c.set_retry_count.assert_called_once_with(1)
    c.configure.assert_called_once_with(URL, frequency=25000, clockstretching=False)
    assert [x.args[0] for x in c.get_port.call_args_list] == [0x2a, 0x2b]
    b.close()
    c.close.assert_called_once()


@pytest.mark.parametrize('op', [Op.CAPTURE, Op.LOCK, Op.RELEASE, Op.STOP])
def test_command_framing(bus, op):
    b, _, p = bus
    kw = dict(config=Config(178956971, 0)) if op == Op.CAPTURE else {}
    if op in (Op.LOCK, Op.RELEASE):
        kw = dict(generation=1, config_id=2)
    if op == Op.RELEASE:
        kw['ticket'] = 3
    frame = encode(op, 4, 123, **kw)
    b.write(0x2b, 0x1280, frame)
    p[0x2b].write.assert_called_once_with(b'\x12\x80' + frame, start=True, relax=True)
    p[0x2a].write.assert_not_called()


@pytest.mark.parametrize('address,pointer,count', [
    (0x2a, 0, 4112), (0x2a, 0x1100, 16), (0x2a, 0x1180, 16),
    (0x2a, 0x1200, 128), (0x2b, 0x1200, 128), (0x2b, 0x1300, 128),
])
def test_repeated_start_pointer(bus, address, pointer, count):
    b, _, ports = bus
    ports[address].exchange.return_value = bytes(count)
    assert b.read(address, pointer, count) == bytes(count)
    ports[address].exchange.assert_called_once_with(pointer.to_bytes(2, 'big'), count, start=True, relax=True)
    ports[address].write.assert_not_called()


def test_busy_alias_has_no_pointer_write(bus):
    b, _, p = bus
    with pytest.raises(RecoveryRequired):
        b.read(0x2b, 0x1280, 128)
    b.write(0x2b, 0x1280, bytes(64))
    p[0x2b].read.return_value = bytes(128)
    b.read(0x2b, 0x1280, 128)
    b.read(0x2b, 0x1280, 128)
    assert p[0x2b].read.call_count == 2
    p[0x2b].exchange.assert_not_called()


def test_short_read(bus):
    b, _, p = bus
    p[0x2a].exchange.return_value = b''
    with pytest.raises(TransportError, match='short read'):
        b.read(0x2a, 0x1180, 16)


def test_import_and_construction_never_import_usb():
    code = "import sys; from host.ft2232h_transport import Ft2232hTransport; Ft2232hTransport(); assert not any(n.startswith(('pyftdi','usb')) for n in sys.modules)"
    subprocess.run([sys.executable, '-c', code], check=True)


@pytest.mark.parametrize('timeout', [0, -1, float('nan'), float('inf'), 16])
def test_invalid_timeout(timeout):
    with pytest.raises(ValueError):
        Ft2232hTransport(timeout)


def test_explicit_open_required():
    async def run():
        with pytest.raises(RecoveryRequired):
            await Ft2232hTransport().read(0x2a, 0x1180, 16)
    asyncio.run(run())


@pytest.mark.parametrize('mode,error', [('short', TransportError), ('hang', TransportTimeout)])
def test_read_failure_invalidates_worker(mode, error):
    async def run():
        t = adapter(mode=mode)
        await t.open()
        with pytest.raises(error):
            await t.read(0x2a, 0x1180, 16)
        assert t._state == 'closed' and t._process is None
        with pytest.raises(RecoveryRequired):
            await t.read(0x2a, 0x1180, 16)
        await t.close()
    asyncio.run(run())


@pytest.mark.parametrize('mode,error', [('open_fail', TransportError), ('open_hang', TransportTimeout)])
def test_open_failure_cleanup(mode, error):
    async def run():
        t = adapter(mode=mode, open_timeout=.5)
        with pytest.raises(error):
            await t.open()
        assert t._process is None
    asyncio.run(run())


@pytest.mark.parametrize('mode,error', [('nack', NackError), ('disconnect', TransportError)])
def test_no_write_retries(mode, error):
    async def run():
        t = adapter(mode=mode)
        await t.open()
        c = Client(t, 123)
        with pytest.raises(error):
            await c.command(Op.STOP)
        assert c.pending == encode(Op.STOP, 1, 123)
        assert c.next_sequence == 2
        assert t._state == ('open' if mode == 'nack' else 'closed')
        await t.close()
    asyncio.run(run())


def test_cancellation_and_no_overlap():
    async def run():
        t = adapter(mode='hang')
        await t.open()
        first = asyncio.create_task(t.read(0x2a, 0x1180, 16))
        await asyncio.sleep(.03)
        second = asyncio.create_task(t.read(0x2a, 0x1180, 16))
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
        with pytest.raises(RecoveryRequired):
            await second
        assert t._process is None
    asyncio.run(run())


def test_close_timeout():
    async def run():
        t = adapter(mode='close_hang')
        await t.open()
        with pytest.raises(TransportTimeout):
            await t.close()
        assert t._process is None
    asyncio.run(run())


def test_bus_clear_is_not_faked():
    async def run():
        t = adapter()
        await t.open()
        with pytest.raises(RecoveryRequired, match='nine-clock'):
            await t.recover_bus()
        assert t._process is None
    asyncio.run(run())


def test_real_client_lock_download_release(evidence, tmp_path):
    async def run():
        t = adapter(evidence)
        async with t:
            c = Client(t, 123, 2)
            assert (await c.identify())['feature']['samples'] == 1024
            out = await c.acquire(Config(178956971, -12), tmp_path / 'capture')
            from analysis.verify_runtime_capture import verify
            report, _ = verify(out)
            assert report['result'] == 'PASS'
            import json
            assert json.loads((out/'manifest.json').read_text())['origin'] == 'SIMULATED'
            assert c.next_sequence == 5
        assert t._process is None
    asyncio.run(run())


def test_context_exception_closes():
    async def run():
        t = adapter()
        with pytest.raises(ValueError, match='caller'):
            async with t:
                raise ValueError('caller')
        assert t._process is None
    asyncio.run(run())


def test_status_read_does_not_establish_alias(bus):
    b, _, p = bus
    p[0x2b].exchange.return_value = bytes(128)
    b.read(0x2b, 0x1200, 128)
    with pytest.raises(RecoveryRequired):
        b.read(0x2b, 0x1280, 128)


def test_nack_not_replayed_and_explicit_recovery_order(bus):
    b, _, p = bus
    frame = encode(Op.STOP, 1, 123)
    b.write(0x2b, 0x1280, frame)
    p[0x2b].write.side_effect = FakeNack('busy')
    with pytest.raises(FakeNack):
        b.write(0x2b, 0x1280, frame)
    assert p[0x2b].write.call_count == 2  # two explicit calls, no hidden attempt
    p[0x2b].read.return_value = bytes(128)
    b.read(0x2b, 0x1280, 128)  # established alias: no pointer-write during recovery
    p[0x2b].exchange.assert_not_called()
    p[0x2b].write.side_effect = None
    b.write(0x2b, 0x1280, frame)  # only caller's explicit identical replay
    assert p[0x2b].write.call_args.args[0] == b'\x12\x80' + frame


def test_bus_queue_timeout_does_not_submit():
    async def run():
        t = adapter(timeout=.02)
        await t.open()
        await t._lock.acquire()
        try:
            with pytest.raises(TransportTimeout, match='not submitted'):
                await t.read(0x2a, 0x1180, 16)
        finally:
            t._lock.release()
        assert await t.read(0x2a, 0x1180, 16) == bytes(16)
        await t.close()
    asyncio.run(run())


@pytest.mark.parametrize('operation,args', [
    ('write', (0x2a, 0x1280, bytes(64))),
    ('write', (0x2b, 0x1200, bytes(64))),
    ('write', (0x2b, 0x1280, bytes(63))),
    ('read', (0x2c, 0x1200, 128)),
    ('read', (0x2a, 0, 4113)),
    ('read', (0x2b, 0x1280, 127)),
])
def test_reject_invalid_transfer_without_open(operation, args):
    async def run():
        with pytest.raises(ValueError):
            await getattr(Ft2232hTransport(), operation)(*args)
    asyncio.run(run())


@pytest.mark.parametrize('mode', ['download_disconnect', 'expired_lock'])
def test_failed_download_never_becomes_evidence(evidence, tmp_path, mode):
    async def run():
        from host.runtime_capture_client import CommandRejected
        from host.runtime_capture_protocol import Error
        t = adapter(evidence, mode=mode)
        await t.open()
        c = Client(t, 123, 2)
        out = tmp_path / 'must-not-exist'
        try:
            with pytest.raises((TransportError, CommandRejected)) as caught:
                await c.acquire(Config(178956971, -12), out)
            assert not out.exists()
            if mode == 'expired_lock':
                assert caught.value.result['error'] == Error.LOCK_EXPIRED
                assert c.pending is None
                assert (await c.identify())['feature']['samples'] == 1024
            else:
                assert t._state == 'closed'
                # LOCK succeeded; no automatic RELEASE or replacement CAPTURE.
                assert c.next_sequence == 4
        finally:
            await t.close()
    asyncio.run(run())
