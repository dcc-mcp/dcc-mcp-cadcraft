"""Independent admission of one bounded, self-contained metric rectangle DXF.

This is a restricted reader/validator, not a CAD engine or general DXF importer.
It neither rewrites native bytes nor loads referenced resources.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from xml.etree import ElementTree as ET

from .png import inspect_png

MAX_BYTES = 2 * 1024 * 1024
MAX_TAGS = 50000
_SECTIONS = {"HEADER", "CLASSES", "TABLES", "BLOCKS", "ENTITIES", "OBJECTS"}
_TABLE_RECORDS = {
    "TABLE",
    "ENDTAB",
    "VPORT",
    "LTYPE",
    "LAYER",
    "STYLE",
    "VIEW",
    "UCS",
    "APPID",
    "DIMSTYLE",
    "BLOCK_RECORD",
}
_OBJECT_RECORDS = {
    "DICTIONARY",
    "ACDBDICTIONARYWDFLT",
    "ACDBPLACEHOLDER",
    "XRECORD",
    "LAYOUT",
    "SCALE",
    "MLINESTYLE",
    "MLEADERSTYLE",
    "TABLESTYLE",
    "SORTENTSTABLE",
}
_CLASSES = {
    "TABLESTYLE": ("AcDbTableStyle", "4095"),
    "MLEADERSTYLE": ("AcDbMLeaderStyle", "4095"),
    "ACDBDICTIONARYWDFLT": ("AcDbDictionaryWithDefault", "0"),
    "ACDBPLACEHOLDER": ("AcDbPlaceHolder", "0"),
    "SCALE": ("AcDbScale", "0"),
}


def require(condition, message):
    if not condition:
        raise ValueError("CADCraft admission: " + message)


def _one(tags, code, default=None):
    values = [value for key, value in tags if key == code]
    require(len(values) <= 1, "duplicate scalar DXF group")
    return values[0] if values else default


def _number(text):
    try:
        value = float(text)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError("CADCraft admission: finite DXF number required") from exc
    require(math.isfinite(value), "non-finite DXF number")
    return value


def tags(data: bytes):
    require(isinstance(data, bytes) and 0 < len(data) <= MAX_BYTES, "DXF exceeds its 2 MiB bound")
    require(b"\0" not in data, "only plain ASCII/UTF-8 DXF is reviewed")
    try:
        lines = data.decode("utf-8").splitlines()
    except UnicodeDecodeError as exc:
        raise ValueError("CADCraft admission: plain UTF-8 DXF required") from exc
    require(len(lines) % 2 == 0 and len(lines) <= MAX_TAGS * 2, "DXF group count or pairing is invalid")
    require(all(len(line) <= 2048 for line in lines), "DXF line exceeds its bound")
    result = []
    for index in range(0, len(lines), 2):
        try:
            code = int(lines[index].strip())
        except ValueError as exc:
            raise ValueError("CADCraft admission: invalid group code") from exc
        require(0 <= code <= 1071, "DXF group code outside reviewed range")
        value = lines[index + 1].strip()
        require(not re.search(r"[\\/]|(?:file|https?|ftp):", value, re.I), "external/resource paths are not admitted")
        result.append((code, value))
    require(result and result[-1] == (0, "EOF"), "complete DXF EOF required")
    return result


def _sections(pairs):
    sections, current, index = {}, None, 0
    while index < len(pairs):
        pair = pairs[index]
        if pair == (0, "SECTION"):
            require(current is None and index + 1 < len(pairs) and pairs[index + 1][0] == 2, "invalid SECTION")
            current = pairs[index + 1][1]
            require(current in _SECTIONS and current not in sections, "unreviewed or repeated SECTION")
            sections[current] = []
            index += 2
            continue
        if pair == (0, "ENDSEC"):
            require(current is not None, "unmatched ENDSEC")
            current = None
        elif pair == (0, "EOF"):
            require(current is None and index == len(pairs) - 1, "premature EOF")
        else:
            require(current is not None, "groups outside a SECTION")
            sections[current].append(pair)
        index += 1
    require(current is None and {"HEADER", "ENTITIES"} <= set(sections), "incomplete DXF sections")
    return sections


def _records(pairs):
    records, record = [], None
    for code, value in pairs:
        if code == 0:
            record = (value, [])
            records.append(record)
        else:
            require(record is not None, "record data without a record type")
            record[1].append((code, value))
    return records


def _header(pairs):
    variables, active = {}, None
    for code, value in pairs:
        if code == 9:
            require(value not in variables, "duplicate HEADER variable")
            active = value
            variables[active] = []
        else:
            require(active is not None, "invalid HEADER structure")
            variables[active].append((code, value))
    require(variables.get("$INSUNITS") == [(70, "4")], "INSUNITS=4 millimetres required")
    require(variables.get("$MEASUREMENT") == [(70, "1")], "MEASUREMENT=1 metric required")
    require(variables.get("$LUNITS") == [(70, "2")], "LUNITS=2 decimal drawing format required")
    require(
        variables.get("$ACADVER")
        in [[(1, value)] for value in ("AC1015", "AC1018", "AC1021", "AC1024", "AC1027", "AC1032")],
        "unsupported DXF version",
    )
    if "$QNEWTEMPLATE" in variables:
        require(
            all(value in {"", "."} for _, value in variables["$QNEWTEMPLATE"]), "template reference is not admitted"
        )
    return _one(variables["$ACADVER"], 1)


def _classes(pairs, instance_counts):
    seen = set()
    for kind, values in _records(pairs):
        require(kind == "CLASS" and len(values) in {6, 7}, "only the fixed native class declarations are admitted")
        name = _one(values, 1)
        require(name in _CLASSES and name not in seen, "unreviewed or duplicate DXF class")
        cpp, proxy = _CLASSES[name]
        # Pinned dxf_write.rs add_class_instance_counts runs after the initial
        # six-field declarations and inserts group91 from actual record counts.
        # Validate that metadata against these same bounded bytes, rather than
        # accepting arbitrary counts or changing any geometry/appearance rule.
        count = _one(values, 91)
        require(len(values) == 6 + int(count is not None), "duplicate or missing native class field")
        if count is not None:
            require(
                count == str(instance_counts.get(name, 0)),
                "native class instance count must match actual records",
            )
        require(
            {code: value for code, value in values if code != 91}
            == {1: name, 2: cpp, 3: "ObjectDBX Classes", 90: proxy, 280: "0", 281: "0"},
            "nondefault native class declaration",
        )
        seen.add(name)
    require(seen == set(_CLASSES), "the original five native class definitions are required")


def _builtin_block(name):
    return isinstance(name, str) and re.fullmatch(r"\*(?:model_space|paper_space\d*)", name, re.I) is not None


def _handle(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9A-Fa-f]{1,16}", value) is not None and int(value, 16) > 0


def inspect_dxf(data: bytes) -> dict:
    sections = _sections(tags(data))
    version = _header(sections["HEADER"])
    if "CLASSES" in sections:
        instance_counts = Counter(
            value.upper() for pairs in sections.values() for code, value in pairs if code == 0 and value != "CLASS"
        )
        _classes(sections["CLASSES"], instance_counts)
    model_owner, layer_names, block_names, block_handles = None, set(), set(), set()
    for kind, values in _records(sections.get("TABLES", [])):
        require(kind in _TABLE_RECORDS, "unreviewed symbol-table record")
        if kind == "BLOCK_RECORD":
            name = _one(values, 2, "")
            require(_builtin_block(name), "user/external block records are not admitted")
            handle = _one(values, 5)
            require(_handle(handle), "built-in block record handle required")
            require(
                name.casefold() not in block_names and handle.casefold() not in block_handles,
                "duplicate/aliased block record name or handle",
            )
            block_names.add(name.casefold())
            block_handles.add(handle.casefold())
            if name.casefold() == "*model_space":
                require(model_owner is None, "duplicate model-space block record")
                model_owner = handle
        if kind == "LAYER":
            layer_name = _one(values, 2)
            require(
                layer_name in {"0", "Defpoints"} and layer_name not in layer_names,
                "only unique original default layers are admitted",
            )
            layer_names.add(layer_name)
        if kind == "LAYER" and layer_name == "0":
            require(_one(values, 70, "0") == "0", "default layer must not be frozen or modified")
            require(_one(values, 62) == "7" and _one(values, 420) is None, "default layer original ACI7 color required")
            require(_one(values, 6, "Continuous").casefold() == "continuous", "default layer continuous line required")
            require(_one(values, 290, "1") == "1", "default layer must remain plottable")
            require(_one(values, 370, "-3") == "-3", "default layer original lineweight required")
            require(
                not any(code in {1000, 1001, 1071} for code, _ in values),
                "default layer external/transparent metadata is not admitted",
            )
    for kind, values in _records(sections.get("BLOCKS", [])):
        require(kind in {"BLOCK", "ENDBLK"}, "only empty built-in block definitions are admitted")
        if kind == "BLOCK":
            require(_builtin_block(_one(values, 2, "")), "user/external block is not admitted")
            require(_one(values, 1, "") == "", "external block file is not admitted")
            require(int(_one(values, 70, "0")) & 12 == 0, "xref block flags are not admitted")
    for kind, _ in _records(sections.get("OBJECTS", [])):
        require(kind in _OBJECT_RECORDS, "unreviewed linked/application object")
    records = _records(sections["ENTITIES"])
    require(len(records) == 1 and records[0][0] == "LWPOLYLINE", "exactly one model-space LWPOLYLINE is required")
    values = records[0][1]
    # The original rectang writer emits only these structural/default geometry
    # fields. Appearance controls, reactors, application data and unknown common
    # fields cannot silently turn the claimed original rectangle invisible.
    allowed = {5, 330, 100, 8, 90, 70, 10, 20, 30, 38, 39, 40, 41, 42, 43, 67, 410, 210, 220, 230}
    require(all(code in allowed for code, _ in values), "nondefault/unknown rectangle common fields are not admitted")
    for code in {5, 330, 8, 90, 70, 38, 39, 43, 67, 410, 210, 220, 230}:
        _one(values, code)
    for code in (5, 330):
        value = _one(values, code)
        require(value is None or _handle(value), "structural entity handle is invalid")
    owner = _one(values, 330)
    require(
        owner is None or model_owner is not None and owner.casefold() == model_owner.casefold(),
        "entity owner must name the model-space block",
    )
    subclasses = [value for code, value in values if code == 100]
    require(
        not subclasses or subclasses == ["AcDbEntity", "AcDbPolyline"], "only original entity subclasses are admitted"
    )
    require(_one(values, 90) == "4" and _one(values, 70) == "1", "four vertices and closed code70 bit1 required")
    require(
        _one(values, 67, "0") == "0" and _one(values, 410, "Model") == "Model", "only model-space geometry is admitted"
    )
    require(_one(values, 8, "0") == "0", "only the original default layer is admitted")
    for code in (30, 38, 39, 40, 41, 42, 43, 210, 220):
        require(
            all(_number(value) == 0 for key, value in values if key == code),
            "curved/width/3D geometry is outside this slice",
        )
    require(
        all(_number(value) == 1 for key, value in values if key == 230), "nondefault extrusion is outside this slice"
    )
    vertices, pending = [], None
    for code, value in values:
        if code == 10:
            require(pending is None, "unpaired vertex coordinate")
            pending = _number(value)
        elif code == 20:
            require(pending is not None, "unpaired vertex coordinate")
            vertices.append([pending, _number(value)])
            pending = None
    require(pending is None and len(vertices) == 4, "four paired vertices required")
    require(all(abs(component) <= 1000 for point in vertices for component in point), "coordinate exceeds 1000 mm")
    xs, ys = sorted({p[0] for p in vertices}), sorted({p[1] for p in vertices})
    require(len(xs) == len(ys) == 2 and len({tuple(p) for p in vertices}) == 4, "axis-aligned rectangle required")
    require(
        all((a[0] == b[0]) != (a[1] == b[1]) for a, b in zip(vertices, vertices[1:] + vertices[:1], strict=True)),
        "crossing or diagonal rectangle edges",
    )
    width, height = xs[1] - xs[0], ys[1] - ys[0]
    require(0.01 <= width <= 1000 and 0.01 <= height <= 1000, "rectangle dimensions outside reviewed millimetre range")
    return {
        "version": version,
        "insunits": 4,
        "measurement": 1,
        "units": "mm",
        "closed": True,
        "vertices": vertices,
        "bounds": [[xs[0], ys[0]], [xs[1], ys[1]]],
        "width": width,
        "height": height,
        "area_mm2": width * height,
        "perimeter_mm": 2 * (width + height),
    }


def inspect_output(name: str, data: bytes):
    require(isinstance(data, bytes) and 0 < len(data) <= MAX_BYTES, "output exceeds its 2 MiB bound")
    suffix = name.rsplit(".", 1)[-1].lower()
    if suffix == "dxf":
        return inspect_dxf(data)
    if suffix == "png":
        result = inspect_png(data, source=False)
        require(result["width"] <= 1024 and result["height"] <= 1024, "PNG geometry exceeds 1024 pixels")
        return result
    if suffix == "svg":
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("CADCraft admission: only UTF-8 SVG is reviewed") from exc
        require("\0" not in text, "UTF-16/32 SVG is not admitted")
        require("<!DOCTYPE" not in text.upper() and "<!ENTITY" not in text.upper(), "DTD/entity SVG is not admitted")
        require(
            not re.search(rb"(?:href\s*=|url\s*\(|@import|<\s*(?:script|image|foreignObject)\b)", data, re.I),
            "external/active SVG is not admitted",
        )
        try:
            root = ET.fromstring(text)
        except (ET.ParseError, RecursionError) as exc:
            raise ValueError("CADCraft admission: malformed bounded SVG") from exc
        require(root.tag.rsplit("}", 1)[-1] == "svg", "SVG root required")
        elements = list(root.iter())
        require(len(elements) <= 4096, "SVG element count exceeds its bound")
        # Exact pinned exporter surface: presentation attributes, never a CSS
        # stylesheet or style attribute. This closes escaped and alternative
        # CSS URL functions without creating a general CSS sanitizer.
        allowed = {
            "svg": {"viewBox", "width", "height"},
            "rect": {"width", "height", "fill"},
            "polyline": {"fill", "stroke", "opacity", "stroke-width", "stroke-linecap", "stroke-linejoin", "points"},
            "path": {"fill", "opacity", "d"},
            "circle": {"cx", "cy", "r", "fill", "opacity"},
            "line": {"x1", "y1", "x2", "y2", "stroke", "opacity", "stroke-width"},
        }
        for element in elements:
            local = element.tag.rsplit("}", 1)[-1]
            require(
                not element.tag.startswith("{") or element.tag.startswith("{http://www.w3.org/2000/svg}"),
                "non-SVG namespace is not admitted",
            )
            require(local in allowed, "unreviewed/active SVG element")
            require(set(element.attrib) <= allowed[local], "unreviewed SVG attribute/style is not admitted")
            for key, value in element.attrib.items():
                if key in {"fill", "stroke"}:
                    require(
                        value in {"white", "black", "none"} or re.fullmatch(r"#[0-9a-fA-F]{6}", value),
                        "only literal static SVG colors are admitted",
                    )
                elif key in {"stroke-linecap", "stroke-linejoin"}:
                    require(value == "round", "only the pinned round stroke style is admitted")
                elif key in {"points", "viewBox", "d"}:
                    pattern = r"[0-9eE+.,\s-]+" if key != "d" else r"[MmLlZz0-9eE+.,\s-]+"
                    require(re.fullmatch(pattern, value), "only static numeric SVG geometry is admitted")
                    numbers = re.findall(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?", value)
                    require(
                        0 < len(numbers) <= 256 and all(abs(_number(v)) <= 10000 for v in numbers),
                        "SVG coordinate bounds exceeded",
                    )
                    if key == "viewBox":
                        require(
                            len(numbers) == 4 and _number(numbers[2]) > 0 and _number(numbers[3]) > 0,
                            "nondegenerate SVG viewBox required",
                        )
                elif value == "100%" and local == "rect" and key in {"width", "height"}:
                    continue
                else:
                    numeric = _number(value)
                    require(
                        0 <= numeric <= (65536 if key in {"width", "height"} else 10000),
                        "SVG numeric attribute exceeds its bound",
                    )
                    if key == "opacity":
                        require(numeric <= 1, "bounded SVG opacity required")
        return {"format": "svg", "elements": len(elements)}
    if suffix == "pdf":
        require(data.startswith(b"%PDF-") and data.rstrip().endswith(b"%%EOF"), "complete PDF envelope required")
        return {
            "format": "pdf",
            "validation": "bounded envelope only; native case requires independent semantic readback",
        }
    raise ValueError("CADCraft admission: unsupported output format")
