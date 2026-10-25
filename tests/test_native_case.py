import copy
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import native_acceptance as case
from scripts.cadcraft_case_client import McpClient


def test_actual_public_asset_store_conflict_and_materialization_without_vendor(tmp_path):
    source = tmp_path / "original.dxf"
    source.write_bytes((Path(__file__).parent / "fixtures/metric-rectangle-v012.dxf").read_bytes())
    output = tmp_path / "case"
    output.mkdir()
    report = {"checks": []}
    materialized = case.handoff(source, output, report)
    assert materialized.read_bytes() == source.read_bytes()
    assert report["asset_sync"]["conflict_verified"] is True
    assert report["asset_sync"]["revision"]["revision"] == 1
    assert report["asset_sync"]["geometry"]["units"] == "mm"
    assert len(report["checks"]) == 4 and all(row["ok"] for row in report["checks"])


def provenance():
    result = {"repository": "storytold/cadcraft", **case.PROFILE}
    result.update(
        license_mit_sha256=case.LICENSES["LICENSE-MIT"],
        license_apache_sha256=case.LICENSES["LICENSE-APACHE"],
        notice_sha256=case.LICENSES["NOTICE"],
    )
    return result


@pytest.mark.parametrize(
    "key", ["repository", "tag", "source_commit", "archive_sha256", "cli_sha256", "license_mit_sha256", "notice_sha256"]
)
def test_qualification_rejects_changed_source_archive_binary_or_license(monkeypatch, key):
    data = provenance()
    data[key] = "unreviewed"
    monkeypatch.setattr(case, "digest", lambda _: case.PROFILE["cli_sha256"])
    cli = SimpleNamespace(stat=lambda: SimpleNamespace(st_size=case.PROFILE["cli_bytes"]))
    with pytest.raises(ValueError):
        case.validate_runtime(data, cli)


def test_runtime_profile_acceptance_unit_is_not_actual_binary_execution(monkeypatch):
    monkeypatch.setattr(case, "digest", lambda _: case.PROFILE["cli_sha256"])
    case.validate_runtime(
        provenance(), SimpleNamespace(stat=lambda: SimpleNamespace(st_size=case.PROFILE["cli_bytes"]))
    )


def test_core_client_collects_pages_before_unique_tool_resolution(monkeypatch):
    client, calls = McpClient("unused"), []

    def request(method, params):
        calls.append((method, params))
        return (
            {"tools": [{"name": "native_call"}]} if params else {"tools": [{"name": "builtin"}], "nextCursor": "next"}
        )

    monkeypatch.setattr(client, "request", request)
    assert case.tool_name(client.tools(), "native_call") == "native_call"
    assert calls == [("tools/list", {}), ("tools/list", {"cursor": "next"})]
    with pytest.raises(ValueError, match="unique"):
        case.tool_name([{"name": "native_call"}, {"name": "other__native_call"}], "native_call")


def test_native_phase_keeps_primary_and_cleanup_failure_without_vendor(monkeypatch, tmp_path):
    import dcc_mcp_cadcraft

    class FakeServer:
        native = SimpleNamespace(state="ready", server_info={"name": "cadcraft", "version": "0.12.0"})
        input_receipts = []

        def __init__(self, **_):
            pass

        def start(self, **_):
            return SimpleNamespace(port=1, mcp_url=lambda: "unused")

        def stop(self):
            raise RuntimeError("cleanup fixture failure")

    class FakeClient:
        counter = 0

        def __init__(self, _):
            pass

        def request(self, *_, **__):
            return {"serverInfo": {"name": "dcc-mcp-cadcraft"}}

        def tools(self):
            return [{"name": value} for value in ("load_skill", "native_call", "native_tools")]

        def call(self, name, _):
            if name == "load_skill":
                return {"loaded": True}
            if name == "native_tools":
                return {"tools": []}
            raise RuntimeError({"message": "primary fixture failure", "raw": {"native": "preserved"}})

    monkeypatch.setattr(dcc_mcp_cadcraft, "CadCraftMcpServer", FakeServer)
    monkeypatch.setattr(case, "McpClient", FakeClient)
    monkeypatch.setattr(case, "own_children", lambda: set())
    monkeypatch.setattr(case, "new_child", lambda *_: {"pid": 123, "birth_ticks": 1})
    report = {"checks": [], "phases": []}
    with pytest.raises(RuntimeError, match="primary fixture failure"):
        case.phase(
            SimpleNamespace(output=tmp_path, cli="unused"), "failure-case", {}, copy.deepcopy(case.CREATE[:1]), report
        )
    row = report["phases"][0]
    assert not row["passed"] and row["error"]["mcp_response"]["raw"] == {"native": "preserved"}
    assert row["attempts"][0]["error"]["mcp_response"]["message"] == "primary fixture failure"
    assert row["cleanup_error"]["message"] == "cleanup fixture failure"
