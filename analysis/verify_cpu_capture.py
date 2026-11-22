"""Exact offline M6.3B comparison. Never opens a USB/I2C device or searches alignment."""
import argparse
import csv
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from models.python.chirp import ChirpConfig, ChirpModel
from fpga.lifcl40.capture.capture_format import decode
from fpga.lifcl40.cpu_capture.read_cpu_capture import FIELDS, decode_status, digest

CONFIG = ChirpConfig(0x0AAAAAAB, 0x0000D1B7, 10000, True)


def expected_rows():
    model = ChirpModel()
    model.tick(rst=True)
    accepted = model.tick(CONFIG, start=True)
    assert not accepted["valid"]
    return [(k, *(int(row[field]) for field in ("i", "q", "valid", "chirp_start", "chirp_end")))
            for k in range(1024) for row in [model.tick()]]


def compare(capture):
    raw = capture.with_suffix(".bin").read_bytes()
    status = capture.with_suffix(".status.bin").read_bytes()
    manifest = json.loads(capture.with_suffix(".acquisition.json").read_text())
    for field, data in (("csv", capture.read_bytes()), ("raw", raw), ("status", status)):
        if digest(data) != manifest[field + "_sha256"]:
            raise ValueError(field + " evidence hash mismatch")
    identity = decode_status(status)
    if raw[:4] != b"RFC1":
        raise ValueError("expected compact RFC1 image")
    rows = decode(raw)
    with capture.open(newline="") as stream:
        reader = csv.reader(stream)
        if next(reader) != FIELDS:
            raise ValueError("unexpected CSV columns")
        csv_rows = [tuple(map(int, row)) for row in reader]
    if csv_rows != rows:
        raise ValueError("CSV differs from raw decoded records (count/order/values)")
    expected = expected_rows()
    counts = {name: sum(a[j] != b[j] for a,b in zip(rows,expected)) for j,name in enumerate(FIELDS[1:],1)}
    first = {name: next((a[0] for a,b in zip(rows,expected) if a[j] != b[j]), None)
             for j,name in enumerate(FIELDS[1:],1)}
    errors = [[a[j]-b[j] for a,b in zip(rows,expected)] for j in (1,2)]
    result = dict(result="PASS" if not any(counts.values()) else "FAIL",
        evidence_kind=manifest["evidence_kind"], physical_validation=(
            "owner provenance required" if manifest["evidence_kind"] == "hardware_readback" else "NOT_PERFORMED"),
        sample_count=len(rows), mismatch_counts=counts, first_mismatch=first,
        mismatched_records=sum(a != b for a,b in zip(rows,expected)), alignment_offset=0,
        max_abs_error={name:max(map(abs,e)) for name,e in zip(("I","Q"),errors)},
        rms_error={name:math.sqrt(sum(x*x for x in e)/len(e)) for name,e in zip(("I","Q"),errors)},
        config=dict(start_word=CONFIG.start_word, step=CONFIG.step, length=CONFIG.length,
                    repeat=CONFIG.repeat, phase_bits=32, component_bits=14, lut_address_bits=10,
                    nominal_sample_rate_hz=12000000, initial_phase=0),
        identity=identity, first_record=rows[0], last_record=rows[-1],
        raw_csv_exact=True, acquisition=manifest,
        reference_hashes={p:digest((ROOT/p).read_bytes()) for p in
                          ("models/python/chirp.py", "models/python/nco_lut.py", "models/python/nco.py")})
    comparison = [(*a, *b[1:], a[1]-b[1], a[2]-b[2]) for a,b in zip(rows,expected)]
    return result, comparison


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--capture", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    a = p.parse_args()
    a.output_dir.mkdir(parents=True, exist_ok=False)
    try:
        result, rows = compare(a.capture)
    except (ValueError, OSError, KeyError, StopIteration) as error:
        result = dict(result="REJECTED", reason=str(error), physical_validation="NOT_ESTABLISHED")
        rows = []
    (a.output_dir / "comparison.json").write_text(json.dumps(result, indent=2) + "\n")
    if rows:
        with (a.output_dir / "comparison.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(FIELDS + ["expected_" + f for f in FIELDS[1:]] + ["I_error", "Q_error"])
            writer.writerows(rows)
    print(json.dumps({k:v for k,v in result.items() if k != "acquisition"}, indent=2))
    if result["result"] != "PASS":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
