"""Synthetic fixtures transcribed from pinned writer fields; not native evidence."""

import pytest
from dxf_fixture import dxf

from dcc_mcp_cadcraft.admission import inspect_dxf


def writer_shape():
    classes = [
        ("TABLESTYLE", "AcDbTableStyle", 4095),
        ("MLEADERSTYLE", "AcDbMLeaderStyle", 4095),
        ("ACDBDICTIONARYWDFLT", "AcDbDictionaryWithDefault", 0),
        ("ACDBPLACEHOLDER", "AcDbPlaceHolder", 0),
        ("SCALE", "AcDbScale", 0),
    ]
    pairs = [(0, "SECTION"), (2, "CLASSES")]
    for name, cpp, proxy in classes:
        pairs.extend([(0, "CLASS"), (1, name), (2, cpp), (3, "ObjectDBX Classes"), (90, proxy), (280, 0), (281, 0)])
    pairs.extend(
        [
            (0, "ENDSEC"),
            (0, "SECTION"),
            (2, "TABLES"),
            (0, "LAYER"),
            (2, "0"),
            (70, 0),
            (62, 7),
            (6, "Continuous"),
            (370, -3),
            (0, "BLOCK_RECORD"),
            (2, "*Model_Space"),
            (5, "1A"),
            (0, "BLOCK_RECORD"),
            (2, "*Paper_Space"),
            (5, "1B"),
            (0, "ENDSEC"),
        ]
    )
    section = "".join(f"{code}\n{value}\n" for code, value in pairs).encode()
    data = dxf().replace(b"0\nSECTION\n2\nENTITIES\n", section + b"0\nSECTION\n2\nENTITIES\n")
    return data.replace(b"0\nLWPOLYLINE\n", b"0\nLWPOLYLINE\n5\n100\n330\n1A\n100\nAcDbEntity\n100\nAcDbPolyline\n")


def test_source_required_class_layer_owner_and_subclass_fields_are_admitted():
    assert inspect_dxf(writer_shape())["bounds"] == [[10, 20], [30, 30]]


@pytest.mark.parametrize(
    "old,new",
    [
        (b"330\n1A\n", b"330\n1B\n"),
        (b"62\n7\n", b"62\n-7\n"),
        (b"2\n0\n70\n0\n", b"2\n0\n70\n1\n"),
        (b"370\n-3\n", b"370\n0\n"),
        (b"6\nContinuous\n", b"6\nDASHED\n"),
        (b"1\nSCALE\n", b"1\nUNREVIEWED_CLASS\n"),
        (b"281\n0\n", b"281\n1\n"),
        (b"*Paper_Space\n", b"*Paper_SpaceUnreviewed\n"),
        (b"*Paper_Space\n5\n1B\n", b"*Paper_Space\n5\n1A\n"),
        (b"*Paper_Space\n5\n1B\n", b"*Paper_Space\n5\n1a\n"),
        (b"*Paper_Space\n5\n1B\n", b"*Paper_Space\n5\n0\n"),
        (b"100\nAcDbPolyline\n", b"100\nUnreviewedSubclass\n"),
    ],
)
def test_modified_appearance_space_or_classes_are_not_the_original_slice(old, new):
    data = writer_shape()
    assert old in data
    with pytest.raises(ValueError, match="CADCraft admission"):
        inspect_dxf(data.replace(old, new, 1))
