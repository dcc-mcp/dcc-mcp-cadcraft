"""A typed rectangle workflow over official schemas; not generic execute permission."""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path

from .admission import inspect_dxf
from .workspace import logical_name, require_publication_support

REVIEWED_TOOLS = frozenset({"execute", "inspect_drawing", "query_entities", "list_commands", "open", "save", "render"})
READ_ONLY_TOOLS = frozenset({"inspect_drawing", "query_entities", "list_commands"})


def rectangle(params):
    if not isinstance(params, dict) or set(params) != {"p1", "p2"}:
        raise ValueError("rectang accepts only p1/p2; curves, widths, thickness and scripts are disabled")
    points = []
    for key in ("p1", "p2"):
        value = params[key]
        if not isinstance(value, list) or len(value) != 2:
            raise ValueError("rectangle requires two finite 2D points")
        if any(
            type(component) not in (int, float) or not math.isfinite(component) or abs(component) > 1000
            for component in value
        ):
            raise ValueError("rectangle coordinates must be finite and within 1000 mm")
        points.append([float(component) for component in value])
    lower = [min(points[0][i], points[1][i]) for i in range(2)]
    upper = [max(points[0][i], points[1][i]) for i in range(2)]
    if any(not 0.01 <= upper[i] - lower[i] <= 1000 for i in range(2)):
        raise ValueError("rectangle sides must be from 0.01 through 1000 mm")
    return [lower, upper]


def prepare_call(name, arguments, workspace):
    if name not in REVIEWED_TOOLS:
        raise ValueError("tool is outside the bounded CADCraft rectangle workflow")
    if not isinstance(arguments, dict) or len(json.dumps(arguments, allow_nan=False).encode()) > 8192:
        raise ValueError("arguments must be a JSON object of at most 8 KiB")
    args, output = copy.deepcopy(arguments), None
    if name not in READ_ONLY_TOOLS:
        require_publication_support()
    if name == "execute":
        if set(args) != {"command", "params"}:
            raise ValueError("execute requires exactly command and params")
        if args["command"] == "new":
            if args["params"] != {"metric": True, "template": "."} or type(args["params"].get("metric")) is not bool:
                raise ValueError("new requires explicit metric:true and no-template sentinel '.'")
        elif args["command"] == "rectang":
            rectangle(args["params"])
        else:
            raise ValueError("execute permits only explicit new and bounded rectang, never generic code/commands")
    elif name == "inspect_drawing":
        if set(args) - {"entities", "limit"} or args.get("entities", True) is not True:
            raise ValueError("inspect_drawing requires bounded entity readback")
        if type(args.get("limit", 16)) is not int or not 1 <= args.get("limit", 16) <= 16:
            raise ValueError("inspection limit is from 1 through 16")
        args.setdefault("entities", True)
        args.setdefault("limit", 16)
    elif name == "query_entities":
        if (
            set(args) - {"limit", "offset"}
            or type(args.get("limit", 16)) is not int
            or not 1 <= args.get("limit", 16) <= 16
        ):
            raise ValueError("query_entities permits only a bounded first page")
        if type(args.get("offset", 0)) is not int or args.get("offset", 0) != 0:
            raise ValueError("this one-entity slice queries only offset 0")
        args.setdefault("limit", 16)
        args.setdefault("offset", 0)
    elif name == "list_commands":
        if set(args) != {"filter"} or args["filter"] not in {"new", "rectang"}:
            raise ValueError("command discovery is limited to new and rectang")
    elif name in {"open", "save", "render"}:
        filename = logical_name(args.get("path"))
        path = workspace.path(filename)
        if name == "open":
            if set(args) != {"path"} or Path(filename).suffix.lower() != ".dxf":
                raise ValueError("open accepts one explicitly staged rectangle DXF")
            inspect_dxf(workspace.read_private(filename))
        else:
            if (
                path.exists()
                or path.is_symlink()
                or (workspace.root / filename).exists()
                or (workspace.root / filename).is_symlink()
            ):
                raise FileExistsError("CADCraft outputs never overwrite an existing artifact")
            if name == "save":
                if set(args) != {"path"} or Path(filename).suffix.lower() not in {".dxf", ".svg", ".pdf"}:
                    raise ValueError("save accepts only a new DXF/SVG/PDF path")
            else:
                if set(args) - {"path", "width", "height", "fit"} or Path(filename).suffix.lower() != ".png":
                    raise ValueError("render accepts only bounded PNG dimensions and fit:true")
                for key in ("width", "height"):
                    if (
                        type(args.get(key, 640 if key == "width" else 480)) is not int
                        or not 16 <= args.get(key, 640 if key == "width" else 480) <= 1024
                    ):
                        raise ValueError("render dimensions must be integers from 16 through 1024")
                if args.get("fit", True) is not True:
                    raise ValueError("this slice renders only fitted original geometry")
                args.setdefault("width", 640)
                args.setdefault("height", 480)
                args.setdefault("fit", True)
            output = filename
        args["path"] = str(path)
    return args, output
