"""Offline evidence validation and fault injection for M6.3B; no hardware calls."""
import csv
import json
from pathlib import Path
import subprocess
import sys

import pytest
from analysis.verify_cpu_capture import CONFIG, compare, expected_rows
from fpga.lifcl40.cpu_capture.read_cpu_capture import (
    acquire, decode_status, digest, save_capture,
)
from models.python.nco_lut import lut_phase_to_iq

STATUS = b"CP63\x01\x21\x0e\x00" + bytes.fromhex("0d600d60") + bytes(4)


def image(rows=None):
    rows = expected_rows() if rows is None else rows
    return b"RFC1\x01\x01\x00\x04\x04\x0e" + bytes(6) + b"".join(
        ((i & 16383) | ((q & 16383)<<14) | (valid<<28) | (start<<29) | (end<<30)).to_bytes(4,"little")
        for _,i,q,valid,start,end in rows)


def evidence(tmp_path, rows=None):
    path = tmp_path / "simulated.csv"
    save_capture(path,image(rows),STATUS,evidence_kind="simulation")
    return path


def test_exact_independent_closed_form_and_comparison(tmp_path):
    rows = expected_rows()
    for k,i,q,*_ in rows:
        phase = (k*CONFIG.start_word + CONFIG.step*k*(k-1)//2) % (1<<32)
        assert (i,q) == lut_phase_to_iq(phase)
    result, table = compare(evidence(tmp_path))
    assert result["result"] == "PASS" and result["sample_count"] == 1024
    assert result["physical_validation"] == "NOT_PERFORMED"
    assert not any(result["mismatch_counts"].values()) and result["alignment_offset"] == 0
    assert result["max_abs_error"] == {"I":0,"Q":0} and len(table) == 1024


@pytest.mark.parametrize("field", [1,2,5])
def test_single_code_error_fails_exactly(tmp_path,field):
    rows = [list(r) for r in expected_rows()]
    rows[511][field] += 1
    result, _ = compare(evidence(tmp_path,rows))
    assert result["result"] == "FAIL" and result["mismatched_records"] == 1
    assert sum(result["mismatch_counts"].values()) == 1
    assert 511 in result["first_mismatch"].values()


@pytest.mark.parametrize("field", [3,4])
def test_invalid_flags_rejected(tmp_path,field):
    rows = [list(r) for r in expected_rows()]
    rows[511][field] ^= 1
    with pytest.raises(ValueError):
        evidence(tmp_path,rows)


def test_no_phase_alignment_search(tmp_path):
    rows = [list(r) for r in expected_rows()]
    for k in range(1023):
        rows[k][1:3] = rows[k+1][1:3]
    result, _ = compare(evidence(tmp_path,rows))
    assert result["result"] == "FAIL" and result["first_mismatch"]["I"] == 0
    assert result["alignment_offset"] == 0


@pytest.mark.parametrize("index", [0,4,5,6,7,8,12,15])
def test_status_corruption_rejected(index):
    status = bytearray(STATUS); status[index] ^= 1
    with pytest.raises(ValueError):
        decode_status(status)


@pytest.mark.parametrize("flag", [0,1,0x20,0x23,0x25,0x29,0x31,0x61,0xa1])
def test_status_failure_or_reserved_bits_rejected(flag):
    status = bytearray(STATUS); status[5] = flag
    with pytest.raises(ValueError):
        decode_status(status)


@pytest.mark.parametrize("suffix", [".csv",".bin",".status.bin"])
def test_evidence_tampering_rejected(tmp_path,suffix):
    path = evidence(tmp_path)
    target = path.with_suffix(suffix)
    target.write_bytes(target.read_bytes()+b"\x00")
    with pytest.raises(ValueError,match="hash mismatch"):
        compare(path)


@pytest.mark.parametrize("mutation", ["missing","duplicate","order","header","value"])
def test_csv_structure_and_raw_consistency(tmp_path,mutation):
    path = evidence(tmp_path)
    with path.open(newline="") as stream:
        rows = list(csv.reader(stream))
    if mutation == "missing": rows.pop()
    elif mutation == "duplicate": rows[50] = rows[49]
    elif mutation == "order": rows[50],rows[51] = rows[51],rows[50]
    elif mutation == "header": rows[0][1] = "i"
    else: rows[50][1] = "1"
    with path.open("w",newline="") as stream:
        csv.writer(stream).writerows(rows)
    manifest_path = path.with_suffix(".acquisition.json")
    manifest = json.loads(manifest_path.read_text())
    manifest["csv_sha256"] = digest(path.read_bytes())
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        compare(path)


def test_reader_double_read_and_no_overwrite(tmp_path):
    raw = image(); calls=[]
    def block(offset,count):
        calls.append((offset,count))
        return STATUS if offset==0x1100 else raw[offset:offset+count]
    actual,status = acquire(block)
    assert actual == raw and status == STATUS
    assert len(calls) == 133 and calls[0] == calls[-1] == (0x1100,16)
    path = evidence(tmp_path)
    before = path.read_bytes()
    with pytest.raises(FileExistsError):
        save_capture(path,raw,status,evidence_kind="simulation")
    assert path.read_bytes() == before


def test_reader_rejects_unstable_payload():
    raw = image(); counter=0
    def block(offset,count):
        nonlocal counter
        counter += 1
        if offset==0x1100: return STATUS
        result = raw[offset:offset+count]
        return bytes([result[0]^1])+result[1:] if counter==69 else result
    with pytest.raises(ValueError,match="changed"):
        acquire(block)


def test_reader_rejects_standalone_capture():
    raw = image()
    with pytest.raises(ValueError,match="identity"):
        acquire(lambda offset,count: bytes(count) if offset==0x1100 else raw[offset:offset+count])


def test_old_physical_chirp_cannot_pass_cpu_comparison(tmp_path):
    # Deliberately mislabel the older non-CPU capture with a good CPU status;
    # its different step still fails the independent sample comparison.
    raw = Path("examples/physical_capture/capture_1024.bin").read_bytes()
    path = tmp_path / "old.csv"
    save_capture(path,raw,STATUS,evidence_kind="simulation")
    result,_ = compare(path)
    assert result["result"] == "FAIL"


@pytest.mark.parametrize("bad", ["mismatch","missing_raw"])
def test_cli_failure_exit_and_report(tmp_path,bad):
    rows = [list(r) for r in expected_rows()]
    if bad == "mismatch": rows[7][2] += 1
    capture = evidence(tmp_path,rows)
    if bad == "missing_raw": capture.with_suffix(".bin").unlink()
    out = tmp_path / "comparison"
    process = subprocess.run([sys.executable,"analysis/verify_cpu_capture.py",
                              "--capture",str(capture),"--output-dir",str(out)],capture_output=True)
    assert process.returncode == 1
    result = json.loads((out/"comparison.json").read_text())
    assert result["result"] == ("FAIL" if bad == "mismatch" else "REJECTED")
