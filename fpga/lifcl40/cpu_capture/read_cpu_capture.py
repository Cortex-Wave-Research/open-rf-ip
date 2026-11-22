"""Owner-invoked channel-B reader; imports and --input mode never access hardware.

RFC1 bytes and CSV use the existing decoders. An additional CP63 status window
rejects standalone capture images and failed CPU setup. No rearm/control writes.
I2C pointer writes and FTDI setup ARE hardware operations and require --url.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from fpga.lifcl40.capture.capture_format import decode, image_size

FIELDS = ["index", "I", "Q", "valid", "chirp_start", "chirp_end"]
STATUS_ADDRESS = 0x1100


def digest(data):
    return hashlib.sha256(data).hexdigest()


def decode_status(data):
    if len(data) != 16 or data[:5] != b"CP63\x01" or data[6:8] != b"\x0e\x00" or any(data[12:]):
        raise ValueError("unknown CPU capture identity/status format")
    if data[5] != 0x21 or int.from_bytes(data[8:12], "little") != 0x600D600D:
        raise ValueError("CPU setup/capture not complete or a capture/CPU/width error is set")
    return dict(magic="CP63", version=1, flags=data[5], mailbox="0x600d600d", component_bits=14)


def acquire(block):
    """Pure transaction orchestration: block(offset, count) can be simulated."""
    before = block(STATUS_ADDRESS, 16)
    decode_status(before)
    header = block(0, 16)
    if image_size(header) != 4112 or header[:4] != b"RFC1":
        raise ValueError("CPU compact capture requires RFC1")
    def snapshot():
        return b"".join(block(offset, min(64, 4112-offset)) for offset in range(0, 4112, 64))
    first, second = snapshot(), snapshot()
    after = block(STATUS_ADDRESS, 16)
    decode_status(after)
    if first != second or before != after:
        raise ValueError("capture or CPU status changed across double read")
    decode(first)
    return first, before


def read_hardware(url):
    from pyftdi.i2c import I2cController
    controller = I2cController()
    try:
        controller.configure(url, frequency=25000)
        target = controller.get_port(0x2a)
        return acquire(lambda offset, count: bytes(target.exchange(offset.to_bytes(2, "big"), count)))
    finally:
        controller.terminate()


def output_paths(output):
    return [output, output.with_suffix(".bin"), output.with_suffix(".status.bin"),
            output.with_suffix(".acquisition.json")]


def save_capture(output, data, status, *, evidence_kind, provenance=None):
    rows = decode(data)
    identity = decode_status(status)
    if data[:4] != b"RFC1":
        raise ValueError("CPU compact capture requires RFC1")
    paths = output_paths(output)
    if any(p.exists() for p in paths):
        raise FileExistsError("choose a new output name; existing evidence is preserved")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(FIELDS)
        writer.writerows(rows)
    for path, contents in zip(paths[1:3], (data, status)):
        with path.open("xb") as stream:
            stream.write(contents)
    record = dict(evidence_kind=evidence_kind, acquired_utc=datetime.now(timezone.utc).isoformat(),
        identity=identity, sample_count=1024, csv_sha256=digest(output.read_bytes()),
        raw_sha256=digest(data), status_sha256=digest(status), provenance=provenance or {},
        numerical_comparison="NOT_PERFORMED",
        loaded_bitstream_identity="owner attestation required; CP63 is not a bitstream hash")
    with paths[3].open("x") as stream:
        json.dump(record, stream, indent=2)
        stream.write("\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument("--url")
    source.add_argument("--input", type=Path)
    p.add_argument("--status", type=Path, help="offline CP63 status bytes")
    p.add_argument("--build-audit", type=Path, help="required with --url: audited local build")
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if any(path.exists() for path in output_paths(a.output)):
        p.error("output exists; choose a fresh evidence name")
    if a.url:
        if a.url != "ftdi://ftdi:2232h:FT9G6XG5/2":
            p.error("this procedure requires board FT9G6XG5, channel B /2")
        if not a.build_audit or a.status:
            p.error("--url requires --build-audit and does not accept --status")
        audit = json.loads(a.build_audit.read_text())
        if audit["result"] != "PASS_OFFLINE_BUILD":
            p.error("build audit has not passed")
        if digest((ROOT / audit["bitstream"]).read_bytes()) != audit["bitstream_sha256"]:
            p.error("local bitstream hash differs from audit")
        for path, expected in audit["source_hashes"].items():
            if digest((ROOT / path).read_bytes()) != expected:
                p.error(f"source differs from audited build: {path}")
        provenance = dict(url=a.url, i2c_hz=25000, address="0x2a", double_read=True,
                          build_audit=audit, build_audit_sha256=digest(a.build_audit.read_bytes()))
        data, status = read_hardware(a.url)
        kind = "hardware_readback"
    else:
        if not a.status or a.build_audit:
            p.error("--input requires --status and does not accept --build-audit")
        data, status = a.input.read_bytes(), a.status.read_bytes()
        provenance, kind = {}, "offline_import"
    save_capture(a.output, data, status, evidence_kind=kind, provenance=provenance)
    print(f"Saved 1024 RFC1 samples and CPU status ({kind}); numerical comparison still required")


if __name__ == "__main__":
    main()
