"""Read retained first-CI drawing bytes; never execute the vendor."""

import hashlib
from pathlib import Path

import pytest

from dcc_mcp_cadcraft.admission import inspect_dxf
from scripts.rectangle_oracle import inspect_rectangle

SOURCE = Path(__file__).parent / "fixtures/metric-rectangle-v012.dxf"
SHA256 = "56bb7d9e8c15609d36f2de5fe6f5b8f28ef38733f5961b3b91965904b97f5d06"


def test_retained_native_bytes_keep_exact_metric_geometry_and_valid_instance_counts():
    data = SOURCE.read_bytes()
    assert len(data) == 16384 and hashlib.sha256(data).hexdigest() == SHA256
    result, independent = inspect_dxf(data), inspect_rectangle(data)
    assert result["vertices"] == independent["vertices"] == [[10, 20], [30, 20], [30, 30], [10, 30]]
    assert result["units"] == independent["units"] == "mm"
    assert result["area_mm2"] == independent["area_mm2"] == 200
    assert result["perimeter_mm"] == independent["perimeter_mm"] == 60


@pytest.mark.parametrize("replacement", [b"0", b"2", b"01", b"+1", b"-1", b"1.0", b"1\r\n 91\r\n1"])
def test_native_class_instance_metadata_rejects_mismatch_duplicate_or_noncanonical_value(replacement):
    data = SOURCE.read_bytes()
    needle = b" 91\r\n1\r\n"
    assert needle in data
    modified = data.replace(needle, b" 91\r\n" + replacement + b"\r\n", 1)
    with pytest.raises(ValueError, match="CADCraft admission"):
        inspect_dxf(modified)


def test_scale_class_instance_count_uses_actual_record_count():
    data = SOURCE.read_bytes()
    needle = b" 91\r\n17\r\n"
    assert needle in data
    with pytest.raises(ValueError, match="instance count"):
        inspect_dxf(data.replace(needle, b" 91\r\n16\r\n", 1))


@pytest.mark.parametrize("field", [b"  2\r\nAcDbTableStyle\r\n", b" 90\r\n4095\r\n"])
def test_missing_instance_count_cannot_hide_duplicate_fixed_class_fields(field):
    data = SOURCE.read_bytes()
    assert field in data and b" 91\r\n1\r\n" in data
    modified = data.replace(b" 91\r\n1\r\n", b"", 1).replace(field, field + field, 1)
    with pytest.raises(ValueError, match="duplicate or missing"):
        inspect_dxf(modified)
