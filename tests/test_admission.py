import hashlib

import pytest
from dxf_fixture import dxf

from dcc_mcp_cadcraft.admission import MAX_BYTES, inspect_dxf, inspect_output
from scripts.rectangle_oracle import inspect_rectangle


def test_original_metric_rectangle_is_independently_read_without_rewriting():
    data = dxf()
    result, oracle = inspect_dxf(data), inspect_rectangle(data)
    assert result["units"] == oracle["units"] == "mm"
    assert result["width"] == 20 and result["height"] == 10
    assert result["area_mm2"] == oracle["area_mm2"] == 200
    assert result["perimeter_mm"] == oracle["perimeter_mm"] == 60
    assert data == dxf()


@pytest.mark.parametrize(
    "data",
    [
        dxf(insunits=0),
        dxf(insunits=1),
        dxf(measurement=0),
        dxf(flags=0),
        dxf(flags=3),
        dxf(vertices=((10, 20), (30, 30), (30, 20), (10, 30))),
        dxf(vertices=((10, 20), (1001, 20), (1001, 30), (10, 30))),
        dxf(vertices=((10, 20), (float("nan"), 20), (30, 30), (10, 30))),
        dxf(extra=[(42, 0.5)]),
        dxf(extra=[(38, 1)]),
        dxf(extra=[(30, 1)]),
        dxf(extra=[(43, 1)]),
        dxf(extra=[(230, -1)]),
        dxf(extra=[(67, 1)]),
        dxf(extra=[(60, 1)]),
        dxf(extra=[(60, 0), (60, 1)]),
        dxf(extra=[(6, "DASHED")]),
        dxf(extra=[(420, 0)]),
        dxf(extra=[(62, 1)]),
        dxf(extra=[(48, 2)]),
        dxf(extra=[(440, 33554432)]),
        dxf(extra=[(1001, "unreviewed")]),
        dxf(extra=[(330, "DEAD")]),
        dxf(extra=[(0, "INSERT"), (2, "external")]),
        dxf(extra=[(999, "file:///private/drawing.dxf")]),
        dxf().replace(b"9\n$INSUNITS\n70\n4\n", b""),
        dxf().replace(b"$INSUNITS\n70\n", b"$INSUNITS\n40\n"),
        dxf().replace(b"90\n4\n", b"90\n5\n"),
        dxf().replace(b"0\nEOF\n", b""),
        dxf() + b"0\nEOF\n",
        dxf() + b"\0",
        b"x" * (MAX_BYTES + 1),
    ],
    ids=lambda value: str(len(value)) + "b-" + hashlib.sha256(value).hexdigest()[:8],
)
def test_unreviewed_dxf_surface_fails_closed(data):
    with pytest.raises(ValueError, match="CADCraft admission"):
        inspect_dxf(data)


@pytest.mark.parametrize(
    "data",
    [
        b'<svg xmlns="http://www.w3.org/2000/svg"><image href="file:///outside"/></svg>',
        b"<svg><script>code</script></svg>",
        b'<!DOCTYPE svg [<!ENTITY x "expanded">]><svg>&x;</svg>',
        '<?xml version="1.0" encoding="utf-16"?><!DOCTYPE svg><svg/>'.encode("utf-16"),
        b'<svg><style>@import "outside";</style></svg>',
        b'<svg><path fill="url(file:outside)"/></svg>',
        b'<svg onload="unreviewed"/>',
        b'<svg xmlns:x="http://www.w3.org/2000/svg"><x:script>unreviewed</x:script></svg>',
        b'<svg><style>@im\\70ort "https://example.invalid/theme.css";</style></svg>',
        b'<svg><path style="fill:u\\72l(https://example.invalid/paint.svg)"/></svg>',
        b'<svg><path style="fill:u&#x72;l(https://example.invalid/paint.svg)"/></svg>',
        b"<svg><path style=\"background-image:image-set('https://example.invalid/paint.png')\"/></svg>",
    ],
)
def test_external_active_or_encoded_svg_is_not_published(data):
    with pytest.raises(ValueError, match="CADCraft admission"):
        inspect_output("result.svg", data)


def test_svg_and_pdf_validation_limits_are_explicit():
    assert (
        inspect_output("result.svg", b'<svg xmlns="http://www.w3.org/2000/svg"><path d="M0 0 L1 0"/></svg>')["elements"]
        == 2
    )
    assert "envelope only" in inspect_output("result.pdf", b"%PDF-1.7\n%%EOF")["validation"]
    with pytest.raises(ValueError, match="complete PDF"):
        inspect_output("result.pdf", b"not PDF")
