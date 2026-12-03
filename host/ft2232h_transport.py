"""Explicit-open FT2232H RCAP transport. Importing this module never imports USB.

One Client and one event loop per adapter; no other process may own the bus.
A spawned process contains blocking USB calls. Timeout/cancellation invalidates
this adapter; termination cannot guarantee an I2C STOP or an idle electrical bus.
PHYSICAL TRANSPORT NOT YET TESTED. See the M6.4C.1 preparation report.
"""
import asyncio
import math
import multiprocessing
import os
import time
from functools import partial

# Explicit owner selection; never publish a workstation's USB serial or select
# the first device implicitly. Set before starting the process.
URL = os.environ.get('OPENRF_FTDI_URL', 'ftdi://ftdi:2232h:SERIAL_REQUIRED/2')
FREQUENCY = 25_000


class TransportError(IOError):
    """Transaction failed; command completion may be unknown."""


class NackError(TransportError):
    """Single attempt NACK; never automatically replayed."""


class TransportTimeout(TransportError, TimeoutError):
    """Worker deadline expired; adapter is no longer usable."""


class RecoveryRequired(TransportError):
    """Stop and reconcile device/bus state before a new connection."""


class _Bus:
    """Synchronous PyFtdi operations, also exercised with mock controllers."""
    def __init__(self, controller, read_optimization=None):
        self.controller = controller
        self.read_optimization = read_optimization
        self.ports = {}
        self.alias_ready = False

    def open(self):
        self.controller.set_retry_count(1)  # one attempt, zero replays
        options = dict(frequency=FREQUENCY, clockstretching=False)
        if self.read_optimization is not None:
            options['rdoptim'] = self.read_optimization
        self.controller.configure(URL, **options)
        self.ports = {a: self.controller.get_port(a) for a in (0x2a, 0x2b)}

    def close(self):
        self.controller.close()

    def write(self, address, pointer, data):
        self.ports[address].write(pointer.to_bytes(2, 'big') + data,
                                  start=True, relax=True)
        self.alias_ready = True

    def read(self, address, pointer, count):
        port = self.ports[address]
        if address == 0x2b and pointer == 0x1280:
            if not self.alias_ready:
                raise RecoveryRequired('status alias pointer unknown; no speculative pointer write')
            # Mailbox rejects address+W while pending. Address+R restarts alias.
            result = port.read(count, start=True, relax=True)
        else:
            if address == 0x2b:
                self.alias_ready = False
            result = port.exchange(pointer.to_bytes(2, 'big'), count,
                                   start=True, relax=True)
        if len(result) != count:
            raise TransportError(f'short read: requested {count}, received {len(result)}')
        return bytes(result)


def _worker(connection, read_optimization=None):
    # Only the explicit open() path starts this worker and imports PyFtdi.
    bus = None
    try:
        from pyftdi.i2c import I2cController, I2cNackError
        bus = _Bus(I2cController(), read_optimization)
        bus.open()
        connection.send(('ok', None))
        while True:
            operation, args = connection.recv()
            if operation == 'close':
                bus.close()
                bus = None
                connection.send(('ok', None))
                return
            try:
                result = getattr(bus, operation)(*args)
                connection.send(('ok', result))
            except I2cNackError as exc:
                connection.send(('nack', str(exc)))
            except Exception as exc:
                connection.send(('error', f'{type(exc).__name__}: {exc}'))
                return
    except (EOFError, BrokenPipeError):
        pass
    except Exception as exc:
        try:
            connection.send(('error', f'{type(exc).__name__}: {exc}'))
        except (BrokenPipeError, OSError):
            pass
    finally:
        if bus is not None:
            bus.close()
        connection.close()


class Ft2232hTransport:
    """Client-compatible transport; construction is inert, await open() explicitly.

    Production evidence kind is HARDWARE_READBACK, not proof of board provenance.
    Tests substitute the private worker, never the physical open implementation.
    A failure never triggers an automatic command retry, reopen or bus clear.
    """
    evidence_kind = 'HARDWARE_READBACK'
    _worker_target = staticmethod(_worker)

    def __init__(self, timeout=5.0, open_timeout=10.0, read_optimization=None):
        if read_optimization is not None and type(read_optimization) is not bool:
            raise ValueError('read_optimization must be None or Boolean')
        if read_optimization is not None:
            self._worker_target = partial(_worker, read_optimization=read_optimization)
        for value in (timeout, open_timeout):
            if not math.isfinite(value) or not 0 < value <= 15:
                raise ValueError('timeouts must be finite and in (0, 15] seconds')
        self.timeout, self.open_timeout = timeout, open_timeout
        self._lock = asyncio.Lock()
        self._process = self._connection = None
        self._state = 'new'

    @staticmethod
    def now():
        return time.monotonic()

    @staticmethod
    async def sleep(seconds):
        if not math.isfinite(seconds) or not 0 <= seconds <= 30:
            raise ValueError('invalid sleep interval')
        await asyncio.sleep(seconds)

    def _dispose(self):
        # Bounded process reap; no further transactions on this adapter.
        self._state = 'closed'
        if self._connection is not None:
            self._connection.close()
            self._connection = None
        process = self._process
        if process is not None and process.pid is not None:
            if process.is_alive():
                process.terminate()
            process.join(.2)
            if process.is_alive():
                process.kill()
                process.join(.2)
            if not process.is_alive():
                process.close()
                self._process = None
        elif process is not None:
            process.close()
            self._process = None

    async def _reply(self, timeout):
        deadline = self.now() + timeout
        try:
            while not self._connection.poll():
                if self.now() >= deadline:
                    raise TransportTimeout('USB worker deadline; completion unknown, adapter closed')
                if not self._process.is_alive():
                    raise TransportError('USB worker disconnected')
                await asyncio.sleep(.001)
            try:
                kind, value = self._connection.recv()
            except (OSError, EOFError) as exc:
                raise TransportError('USB worker connection interrupted') from exc
            if kind == 'nack':
                raise NackError(value)
            if kind != 'ok':
                raise TransportError(value)
            return value
        except NackError:
            raise  # PyFtdi attempted STOP; caller may reconcile through status.
        except BaseException:
            self._dispose()
            raise

    async def open(self):
        """Explicit hardware access: claims channel B, configures MPSSE I2C."""
        async with self._lock:
            if self._state != 'new':
                raise RecoveryRequired('adapter cannot be reopened; reconcile before creating another')
            self._state = 'opening'
            context = multiprocessing.get_context('spawn')
            parent, child = context.Pipe()
            self._connection = parent
            self._process = context.Process(target=self._worker_target, args=(child,), daemon=True)
            try:
                self._process.start()
                child.close()
                await self._reply(self.open_timeout)
                self._state = 'open'
            except BaseException:
                child.close()
                self._dispose()
                raise
        return self

    async def _transaction(self, operation, *args):
        try:
            await asyncio.wait_for(self._lock.acquire(), self.timeout)
        except TimeoutError as exc:
            raise TransportTimeout('bus queue deadline; transaction was not submitted') from exc
        try:
            if self._state != 'open':
                raise RecoveryRequired('explicit open required or adapter invalidated')
            try:
                self._connection.send((operation, args))
            except (OSError, EOFError) as exc:
                self._dispose()
                raise TransportError('USB worker unavailable') from exc
            return await self._reply(self.timeout)
        finally:
            self._lock.release()

    async def write(self, address, pointer, data):
        # Only complete protocol commands may be written; no raw GPIO/register API.
        if address != 0x2b or pointer != 0x1280 or not isinstance(data, bytes) or len(data) != 64:
            raise ValueError('write requires 0x2B:0x1280 and exactly 64 bytes')
        await self._transaction('write', address, pointer, data)

    async def read(self, address, pointer, count):
        ranges = {0x2a: ((0, 4112), (0x1100, 16), (0x1180, 16), (0x1200, 128)),
                  0x2b: ((0x1200, 128), (0x1280, 128), (0x1300, 128))}
        if type(pointer) is not int or type(count) is not int or (pointer, count) not in ranges.get(address, ()):
            raise ValueError('unsupported RCAP read region/length')
        return await self._transaction('read', address, pointer, count)

    async def close(self):
        try:
            if self._state == 'open':
                await self._transaction('close')
        finally:
            self._dispose()

    async def __aenter__(self):
        return await self.open()

    async def __aexit__(self, *_):
        await self.close()

    async def recover_bus(self):
        await self.close()
        raise RecoveryRequired('no qualified nine-clock bus clear; owner electrical recovery required')


def main():
    """Owner-operated identification only; no waveform commands or USB scan."""
    import argparse
    import json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--identify', action='store_true',
                        help='explicitly open channel B and read RCAP/firmware status')
    args = parser.parse_args()
    if not args.identify:
        parser.print_help()
        return

    async def identify():
        from host.runtime_capture_client import Client
        async with Ft2232hTransport() as transport:
            # Session value unused: identify() never sends OPEN or other commands.
            result = await Client(transport, session=1).identify()
            print(json.dumps(result, indent=2))
    asyncio.run(identify())


if __name__ == '__main__':
    main()
