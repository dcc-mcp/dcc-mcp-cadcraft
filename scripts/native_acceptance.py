"""Opt-in isolated Linux qualification of the original CADCraft metric rectangle.

Ordinary unit tests never call main or start the audited vendor. No GUI, user
drawing, script, plug-in, model or another application's host is involved.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import socket
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

if __package__:
    from .cadcraft_case_client import McpClient
    from .case_outputs import digest, inspect_pdf, inspect_png, inspect_svg, require
    from .fetch_qualification_runtime import LICENSES, PROFILE
    from .rectangle_oracle import inspect_rectangle
else:
    from cadcraft_case_client import McpClient
    from case_outputs import digest, inspect_pdf, inspect_png, inspect_svg, require
    from fetch_qualification_runtime import LICENSES, PROFILE
    from rectangle_oracle import inspect_rectangle

ROOT = Path(__file__).resolve().parents[1]
CREATE = [
    ("execute", {"command": "new", "params": {"metric": True, "template": "."}}),
    ("execute", {"command": "rectang", "params": {"p1": [10, 20], "p2": [30, 30]}}),
]
READBACK = [("inspect_drawing", {"entities": True, "limit": 16}), ("query_entities", {"limit": 16, "offset": 0})]
EXPORT = [
    ("save", {"path": "rectangle.dxf"}),
    ("save", {"path": "rectangle.svg"}),
    ("save", {"path": "rectangle.pdf"}),
    ("render", {"path": "rectangle.png", "width": 640, "height": 480, "fit": True}),
]


def check(report, condition, message):
    report["checks"].append({"name": message, "ok": bool(condition)})
    require(condition, message)


def detail(value):
    return value["result"] if isinstance(value, dict) and "result" in value else value


def error_receipt(exc):
    value = {"type": type(exc).__name__, "message": str(exc)[:1500]}
    cause, seen, chain = exc.__cause__, {id(exc)}, []
    while cause is not None and id(cause) not in seen and len(chain) < 4:
        chain.append({"type": type(cause).__name__, "message": str(cause)[:1500]})
        seen.add(id(cause))
        cause = cause.__cause__
    if chain:
        value["causes"] = chain
    if getattr(exc, "response", None) is not None:
        value["mcp_response"] = exc.response
    elif exc.args and isinstance(exc.args[0], dict):
        value["mcp_response"] = exc.args[0]
    return value


def own_children():
    result = set()
    tasks = list(Path("/proc/self/task").iterdir())
    require(len(tasks) <= 256, "bounded own thread inventory")
    for task in tasks:
        try:
            result.update(int(v) for v in (task / "children").read_text().split())
        except FileNotFoundError:
            continue
    require(len(result) <= 64, "bounded own child inventory")
    return result


def new_child(before, binary):
    candidates = own_children() - before
    require(len(candidates) == 1, "exactly one newly owned native child")
    pid = candidates.pop()
    # Inspect only a PID first proved in our own child inventory. No SDK private
    # process fields, old Windows host or arbitrary process metadata is used.
    text = Path(f"/proc/{pid}/stat").read_text()
    values = text[text.rfind(")") + 2 :].split()
    parent, birth = int(values[1]), int(values[19])
    actual, expected = Path(f"/proc/{pid}/exe").stat(), binary.stat()
    require(parent == os.getpid(), "native child parent is the owning adapter process")
    require(
        (actual.st_dev, actual.st_ino) == (expected.st_dev, expected.st_ino),
        "new child executable matches exact audited CLI",
    )
    return {
        "pid": pid,
        "parent_pid": parent,
        "birth_ticks": birth,
        "executable_device": actual.st_dev,
        "executable_inode": actual.st_ino,
    }


def tool_name(rows, suffix):
    names = [row["name"] for row in rows if row["name"] == suffix or row["name"].endswith("__" + suffix)]
    require(len(names) == 1, "one unique live Core tool: " + suffix)
    return names[0]


def text_json(native):
    texts = [row["text"] for row in native.get("content", []) if row.get("type") == "text"]
    require(len(texts) == 1, "one native JSON text reply required")
    return json.loads(texts[0])


def validate_runtime(provenance, cli):
    require(provenance.get("repository") == "storytold/cadcraft", "fixed official product")
    for key, value in PROFILE.items():
        require(provenance.get(key) == value, "fixed runtime provenance: " + key)
    for field, name in [
        ("license_mit_sha256", "LICENSE-MIT"),
        ("license_apache_sha256", "LICENSE-APACHE"),
        ("notice_sha256", "NOTICE"),
    ]:
        require(provenance.get(field) == LICENSES[name], "fixed source license: " + name)
    require(cli.stat().st_size == PROFILE["cli_bytes"] and digest(cli) == PROFILE["cli_sha256"], "exact real CLI bytes")


def phase(args, label, inputs, steps, report):
    from dcc_mcp_cadcraft import CadCraftMcpServer

    workspace = args.output / label
    workspace.mkdir(mode=0o700)
    row = {"label": label, "passed": False, "attempts": []}
    report.setdefault("phases", []).append(row)
    before = own_children()
    server, client, port = None, None, None
    with tempfile.TemporaryDirectory(prefix="core-registry-", dir=workspace) as registry:
        try:
            server = CadCraftMcpServer(
                cli=str(args.cli), workspace=workspace, input_paths=inputs, port=0, registry_dir=registry
            )
            handle = server.start(install_atexit_hook=False)
            port = handle.port
            row.update(
                child=new_child(before, args.cli),
                native_identity=server.native.server_info,
                input_receipts=server.input_receipts,
            )
            client = McpClient(handle.mcp_url())
            identity = client.request(
                "initialize",
                {
                    "protocolVersion": "2025-06-18",
                    "capabilities": {},
                    "clientInfo": {"name": "cadcraft-metric-original-proof", "version": "1"},
                },
            )
            client.request("notifications/initialized", {}, notification=True)
            check(
                report,
                identity["serverInfo"]["name"] == "dcc-mcp-cadcraft",
                "actual independent Core identity: " + label,
            )
            loaded = client.call(tool_name(client.tools(), "load_skill"), {"skill_name": "cadcraft-core"})
            check(report, loaded.get("loaded") is True, "packaged typed Skill loaded: " + label)
            tools = client.tools()
            row["core_tools_list"] = tools
            call = tool_name(tools, "native_call")
            row["live_native_catalog"] = client.call(tool_name(tools, "native_tools"), {})
            for name, arguments in steps:
                attempt = {"name": name, "arguments": arguments}
                row["attempts"].append(attempt)
                try:
                    raw = client.call(call, {"name": name, "arguments": arguments})
                    attempt["mcp_result"] = raw
                    result = detail(raw)
                    attempt["result"] = result
                    check(
                        report,
                        result.get("ok") is True and result.get("outcome") == "completed",
                        "native completed " + label + ": " + name,
                    )
                    require(result["native"].get("isError") is False, "native error is not successful evidence")
                    if name in {"inspect_drawing", "query_entities"}:
                        readback = text_json(result["native"])
                        attempt["parsed"] = readback
                        check(
                            report,
                            isinstance(readback.get("entities"), list) and len(readback["entities"]) == 1,
                            "native reports exactly one original entity: " + label + "/" + name,
                        )
                        if name == "query_entities":
                            check(
                                report,
                                readback.get("count") == readback.get("returned") == 1,
                                "native query count and page agree: " + label,
                            )
                    if name in {"save", "render"}:
                        receipt = result["published"]
                        path = Path(receipt["path"])
                        check(
                            report,
                            path == workspace / arguments["path"] and not path.is_symlink(),
                            "published path is exact owned output: " + label + "/" + arguments["path"],
                        )
                        check(
                            report,
                            path.stat().st_size == receipt["bytes"] and digest(path) == receipt["sha256"],
                            "independent hash/size matches receipt: " + label + "/" + arguments["path"],
                        )
                except BaseException as exc:
                    attempt["error"] = error_receipt(exc)
                    raise
            row["geometry"] = inspect_rectangle((workspace / "rectangle.dxf").read_bytes())
            row["png"] = inspect_png(workspace / "rectangle.png")
            row["svg"] = inspect_svg(workspace / "rectangle.svg")
            row["pdf"] = inspect_pdf(workspace / "rectangle.pdf")
            check(report, True, "independent DXF/PNG/SVG/PDF oracles passed: " + label)
            row["passed"] = True
        except BaseException as exc:
            row["error"] = error_receipt(exc)
            raise
        finally:
            failed = sys.exc_info()[0] is not None
            if client is not None:
                row["core_mcp_requests"] = client.counter
            if server is not None:
                try:
                    server.stop()
                    check(report, server.native.state == "closed", "owned SDK session closed: " + label)
                    if "child" in row:
                        check(report, row["child"]["pid"] not in own_children(), "previous own child is gone: " + label)
                    if port is not None:
                        with socket.socket() as probe:
                            check(
                                report,
                                probe.connect_ex(("127.0.0.1", port)) != 0,
                                "owned Core listener closed: " + label,
                            )
                except BaseException as exc:
                    row["passed"] = False
                    row["cleanup_error"] = error_receipt(exc)
                    report.setdefault("cleanup_errors", []).append(row["cleanup_error"])
                    if not failed:
                        raise
    return workspace, row


def handoff(source, output, report):
    from dcc_mcp_core import AssetSyncConflictError, FileAssetSyncStore

    store = FileAssetSyncStore(output / "asset-sync-store")
    revision = store.publish(
        source,
        channel_id="cadcraft-dxf",
        asset_id="metric-rectangle",
        format="dxf",
        mime="image/vnd.dxf",
        expected_head_revision=0,
        metadata={"units": "mm", "width_mm": 20, "height_mm": 10},
    )
    manifest = revision.to_dict()
    check(
        report,
        revision.revision == 1 and revision.digest == "sha256:" + digest(source),
        "actual Core AssetSync DXF revision1",
    )
    check(
        report,
        str(source) not in json.dumps(manifest) and str(output) not in json.dumps(manifest),
        "Core asset manifest is path-free",
    )
    conflict = False
    try:
        store.publish(
            source,
            channel_id="cadcraft-dxf",
            asset_id="metric-rectangle",
            format="dxf",
            mime="image/vnd.dxf",
            expected_head_revision=0,
        )
    except AssetSyncConflictError:
        conflict = True
    check(
        report,
        conflict and store.read_head("cadcraft-dxf", "metric-rectangle").to_dict() == manifest,
        "stale revision conflicts without head change",
    )
    target = output / "consumer-inputs"
    target.mkdir(mode=0o700)
    materialized = store.materialize(revision, target)
    check(
        report,
        materialized.parent == target and digest(materialized) == digest(source),
        "materialized DXF is exact under owned consumer root",
    )
    geometry = inspect_rectangle(materialized.read_bytes())
    report["asset_sync"] = {
        "revision": manifest,
        "conflict_verified": conflict,
        "materialized_sha256": digest(materialized),
        "geometry": geometry,
    }
    (output / "asset-sync-revision.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return materialized


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, required=True)
    parser.add_argument("--runtime-provenance", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--adapter-source-commit", required=True)
    args = parser.parse_args(argv)
    require(
        platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"},
        "audited Linux x86_64 profile only",
    )
    require(re.fullmatch(r"[0-9a-f]{40}", args.adapter_source_commit), "exact source commit required")
    actual = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True, timeout=20).strip()
    require(actual == args.adapter_source_commit, "actual checkout is the declared exact source")
    args.cli = args.cli.resolve(strict=True)
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False, mode=0o700)
    report = {
        "passed": False,
        "checks": [],
        "phases": [],
        "source_commit": actual,
        "transport": "Core MCP -> packaged typed Skill -> official SDK -> fresh owned headless CLI",
        "original_contract": {
            "p1_mm": [10, 20],
            "p2_mm": [30, 30],
            "width_mm": 20,
            "height_mm": 10,
            "area_mm2": 200,
            "perimeter_mm": 60,
            "insunits": 4,
            "measurement": 1,
            "geometry_tolerance_mm": 1e-9,
        },
        "gui_verified": False,
        "step_stl_or_solid_support_claimed": False,
        "physical_plot_scale_verified": False,
        "other_application_consumer": {
            "completed": False,
            "reason": (
                "No Blender/Nuke/other-DCC host was allocated; Core materialization and fresh CADCraft readback only"
            ),
        },
    }
    try:
        provenance = json.loads(args.runtime_provenance.read_text())
        validate_runtime(provenance, args.cli)
        report["runtime_provenance"] = provenance
        report["versions"] = {
            name: version(name)
            for name in ("dcc-mcp-core", "dcc-mcp-server", "dcc-mcp-cadcraft", "mcp", "Pillow", "pypdf")
        }
        check(report, True, "exact source/release/license/real CLI bytes verified")
        first, original = phase(args, "create", {}, CREATE + READBACK + EXPORT, report)
        source = first / "rectangle.dxf"
        original_hash = digest(source)
        materialized = handoff(source, args.output, report)
        _, reopened = phase(
            args,
            "fresh-reopen",
            {"staged.dxf": materialized},
            [("open", {"path": "staged.dxf"})] + READBACK + EXPORT,
            report,
        )
        check(
            report,
            original["child"]["pid"] != reopened["child"]["pid"]
            or original["child"]["birth_ticks"] != reopened["child"]["birth_ticks"],
            "fresh owned native child birth",
        )
        check(
            report,
            original["geometry"]["vertices"] == reopened["geometry"]["vertices"],
            "native DXF reopen retains exact original vertices",
        )
        check(
            report,
            original["png"]["rgba_sha256"] == reopened["png"]["rgba_sha256"],
            "fresh-process PNG pixels preserve original geometry",
        )
        check(
            report,
            digest(source) == original_hash and digest(materialized) == original_hash,
            "published source and materialized DXF remain unchanged",
        )
        report["native_calls"] = sum(len(row["attempts"]) for row in report["phases"])
        report["passed"] = True
    except BaseException as exc:
        report["error"] = error_receipt(exc)
    finally:
        report["artifacts"] = [
            {"path": path.relative_to(args.output).as_posix(), "bytes": path.stat().st_size, "sha256": digest(path)}
            for path in sorted(args.output.rglob("*"))
            if path.is_file()
        ]
        (args.output / "native-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"passed": report["passed"], "checks": len(report["checks"])}))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
