"""Independent bounded representation oracles, not native rendering or CAD code."""

from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path
from xml.etree import ElementTree as ET


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inspect_png(path):
    from PIL import Image

    path = Path(path)
    require(0 < path.stat().st_size <= 2 * 1024 * 1024, "PNG byte limit")
    with Image.open(path) as image:
        require(
            image.format == "PNG" and image.size == (640, 480) and image.mode in {"RGB", "RGBA"},
            "fixed PNG format/geometry",
        )
        image.load()
        rgba = image.convert("RGBA")
        colors = rgba.getcolors(640 * 480)
        require(colors is not None and len(colors) >= 2, "PNG must contain visible original geometry")
        require(640 * 480 - max(count for count, _ in colors) >= 10, "at least ten nonbackground pixels required")
        return {
            "bytes": path.stat().st_size,
            "sha256": digest(path),
            "width": 640,
            "height": 480,
            "mode": image.mode,
            "rgba_sha256": hashlib.sha256(rgba.tobytes()).hexdigest(),
            "colors": len(colors),
            "alpha_extrema": list(rgba.getchannel("A").getextrema()),
        }


def inspect_svg(path):
    data = Path(path).read_bytes()
    require(0 < len(data) <= 2 * 1024 * 1024, "SVG byte limit")
    text = data.decode("utf-8")
    require("<!DOCTYPE" not in text.upper() and "<!ENTITY" not in text.upper(), "SVG DTD/entity forbidden")
    require(
        not re.search(r"href\s*=|url\s*\(|@import|<\s*(?:script|image|foreignObject)\b", text, re.I),
        "external/active SVG forbidden",
    )
    root = ET.fromstring(text)
    require(root.tag.rsplit("}", 1)[-1] == "svg", "SVG root")
    view = [float(v) for v in re.split(r"[\s,]+", root.attrib.get("viewBox", "").strip())]
    require(
        len(view) == 4 and all(math.isfinite(v) for v in view) and view[2] > 0 and view[3] > 0,
        "finite nondegenerate SVG viewBox",
    )
    count = sum(
        element.tag.rsplit("}", 1)[-1] in {"path", "polyline", "polygon", "rect", "line"} for element in root.iter()
    )
    require(1 <= count <= 32, "bounded vector geometry must remain in SVG")
    return {
        "sha256": digest(path),
        "bytes": len(data),
        "view_box": view,
        "vector_marks": count,
        "physical_1_to_1_scale_verified": False,
    }


def inspect_pdf(path):
    from pypdf import PdfReader

    require(0 < Path(path).stat().st_size <= 2 * 1024 * 1024, "PDF byte limit")
    reader = PdfReader(path)
    require(not reader.is_encrypted and len(reader.pages) == 1, "one unencrypted PDF page")
    page = reader.pages[0]
    box = [float(value) for value in page.mediabox]
    require(len(box) == 4 and all(math.isfinite(v) for v in box), "finite PDF page")
    require(1 < box[2] - box[0] <= 2000 and 1 < box[3] - box[1] <= 2000, "bounded PDF MediaBox")
    require(int(page.get("/Rotate", 0)) % 360 == 0, "unrotated PDF page")
    require(not page.get("/Annots"), "no active PDF annotations in original rectangle")
    contents = page.get_contents()
    require(contents is not None and len(contents.get_data()) > 0, "PDF drawing content required")
    return {
        "sha256": digest(path),
        "bytes": Path(path).stat().st_size,
        "pages": 1,
        "media_box_points": box,
        "physical_1_to_1_scale_verified": False,
        "print_color_equivalence_verified": False,
    }
