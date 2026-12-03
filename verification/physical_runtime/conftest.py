"""Mock workflows need no proprietary/local generated bitstream artifact."""
import hashlib
import pytest
from scripts import run_physical_runtime as workflow


@pytest.fixture(autouse=True)
def mock_image_identity(tmp_path, monkeypatch):
    # No hardware path is called by this suite. Keep the real workflow's file
    # integrity gate exercised with a distinctly synthetic test artifact.
    image = tmp_path / 'SIMULATED-image.bin'
    image.write_bytes(b'OFFLINE TEST ONLY -- NOT AN FPGA BITSTREAM')
    monkeypatch.setattr(workflow, 'IMAGE', image)
    monkeypatch.setattr(workflow, 'IMAGE_SHA', hashlib.sha256(image.read_bytes()).hexdigest())
