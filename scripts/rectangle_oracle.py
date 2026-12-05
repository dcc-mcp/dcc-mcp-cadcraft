"""Pure independent oracle for one fixed 2D millimetre DXF acceptance case.

Not a general DXF parser, input-security boundary, writer or vendor emulation.
The caller owns source/asset provenance and separately qualifies native reopen.
"""

import hashlib
import math
from itertools import pairwise

EXPECTED = ((10.0, 20.0), (30.0, 20.0), (30.0, 30.0), (10.0, 30.0))
COORD_TOLERANCE_MM = 1e-9
LENGTH_TOLERANCE_MM = 1e-8
AREA_TOLERANCE_MM2 = 1e-7


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _tags(data):
    require(
        type(data) is bytes and 0 < len(data) <= 4 * 1024 * 1024,
        "bounded DXF bytes required",
    )
    require(b"\0" not in data, "binary/NUL DXF is outside this oracle")
    try:
        lines = data.decode("ascii").splitlines()
    except UnicodeDecodeError as error:
        raise ValueError("fixed original case expects ASCII DXF") from error
    while lines and not lines[-1].strip():
        lines.pop()
    require(
        len(lines) % 2 == 0 and len(lines) <= 100000,
        "bounded code/value pairs required",
    )
    result = []
    for index in range(0, len(lines), 2):
        require(
            len(lines[index]) <= 16 and len(lines[index + 1]) <= 2048,
            "DXF line exceeds case bounds",
        )
        try:
            code = int(lines[index].strip())
        except ValueError as error:
            raise ValueError("DXF group code must be integer") from error
        require(0 <= code <= 1071, "group code outside fixed ASCII DXF surface")
        result.append((code, lines[index + 1].strip()))
    require(result and result[-1] == (0, "EOF"), "one final EOF required")
    require(sum(tag == (0, "EOF") for tag in result) == 1, "duplicate EOF")
    return result


def _sections(tags):
    sections, cursor = {}, 0
    while cursor < len(tags) - 1:
        if tags[cursor][0] == 999:
            cursor += 1
            continue
        require(tags[cursor] == (0, "SECTION"), "unexpected data outside DXF section")
        cursor += 1
        require(cursor < len(tags) and tags[cursor][0] == 2, "section name required")
        name = tags[cursor][1]
        require(name not in sections and len(sections) < 16, "duplicate/excessive sections")
        cursor += 1
        start = cursor
        while cursor < len(tags) and tags[cursor] != (0, "ENDSEC"):
            require(tags[cursor] not in {(0, "SECTION"), (0, "EOF")}, "unclosed DXF section")
            cursor += 1
        require(cursor < len(tags), "missing ENDSEC")
        sections[name] = tags[start:cursor]
        cursor += 1
    require("HEADER" in sections and "ENTITIES" in sections, "HEADER and ENTITIES required")
    return sections


def _headers(tags):
    found = {}
    for index, tag in enumerate(tags):
        if tag[0] == 9 and tag[1] in {"$INSUNITS", "$MEASUREMENT", "$LUNITS"}:
            name = tag[1]
            require(name not in found, "duplicate unit header")
            end = index + 1
            while end < len(tags) and tags[end][0] != 9:
                end += 1
            require(
                end == index + 2 and tags[index + 1][0] == 70,
                "unit header must be one group70",
            )
            try:
                found[name] = int(tags[index + 1][1])
            except ValueError as error:
                raise ValueError("unit header value must be integer") from error
    require(
        found == {"$INSUNITS": 4, "$MEASUREMENT": 1, "$LUNITS": 2},
        "explicit mm/metric/decimal headers required",
    )
    return found


def _finite(text):
    try:
        value = float(text)
    except ValueError as error:
        raise ValueError("finite geometry required") from error
    require(math.isfinite(value), "nonfinite geometry")
    return value


def _one(tags, code, default=None):
    selected = [value for group, value in tags if group == code]
    require(len(selected) <= 1, "duplicate scalar geometry group")
    return selected[0] if selected else default


def inspect_rectangle(data):
    sections = _sections(_tags(data))
    units = _headers(sections["HEADER"])
    records = []
    for code, value in sections["ENTITIES"]:
        if code == 0:
            records.append((value, []))
        else:
            require(records, "entity metadata without entity")
            records[-1][1].append((code, value))
    require(
        len(records) == 1 and records[0][0] == "LWPOLYLINE",
        "exactly one LWPOLYLINE and no extraneous entities",
    )
    tags = records[0][1]
    require(_one(tags, 67, "0") == "0", "model-space rectangle required")
    require(_one(tags, 410, "Model").casefold() == "model", "model-space layout required")
    require(_one(tags, 90) == "4", "exactly four declared vertices")
    flag_text = _one(tags, 70)
    try:
        flags = int(flag_text)
    except (ValueError, TypeError) as error:
        raise ValueError("explicit closure flags required") from error
    require(
        flags in {1, 129},
        "closed bit1 required; only optional plinegen bit128 admitted",
    )
    for code in (30, 38, 39, 40, 41, 42, 43):
        require(
            all(_finite(value) == 0 for group, value in tags if group == code),
            "nonzero Z/elevation/thickness/width/bulge",
        )
    for code, expected in ((210, 0), (220, 0), (230, 1)):
        require(
            _finite(_one(tags, code, str(expected))) == expected,
            "non-default extrusion",
        )
    vertices = []
    for code, text in tags:
        if code == 10:
            require(not vertices or len(vertices[-1]) == 2, "vertex missing Y")
            vertices.append([_finite(text)])
        elif code == 20:
            require(vertices and len(vertices[-1]) == 1, "orphan/duplicate vertex Y")
            vertices[-1].append(_finite(text))
    require(
        len(vertices) == 4 and all(len(vertex) == 2 for vertex in vertices),
        "exactly four complete vertices",
    )

    def same(a, b):
        return all(abs(left - right) <= COORD_TOLERANCE_MM for left, right in zip(a, b, strict=True))

    orders = [EXPECTED[index:] + EXPECTED[:index] for index in range(4)]
    reverse = tuple(reversed(EXPECTED))
    orders += [reverse[index:] + reverse[:index] for index in range(4)]
    require(
        any(all(same(a, b) for a, b in zip(vertices, order, strict=True)) for order in orders),
        "fixed rectangle corner/order mismatch",
    )
    ring = vertices + vertices[:1]
    area = abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in pairwise(ring))) / 2
    perimeter = sum(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in pairwise(ring))
    require(abs(area - 200) <= AREA_TOLERANCE_MM2, "fixed area200mm2 required")
    require(abs(perimeter - 60) <= LENGTH_TOLERANCE_MM, "fixed perimeter60mm required")
    return {
        "entity_type": "LWPOLYLINE",
        "entity_count": 1,
        "vertices": vertices,
        "closed": True,
        "flags": flags,
        "units": "mm",
        "header": units,
        "width_mm": 20,
        "height_mm": 10,
        "area_mm2": area,
        "perimeter_mm": perimeter,
        "sha256": hashlib.sha256(data).hexdigest(),
    }
