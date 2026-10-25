import json
import socket
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from dcc_mcp_cadcraft import native
from dcc_mcp_cadcraft.server import CadCraftMcpServer
from scripts.cadcraft_case_client import McpClient


def choose(rows, suffix):
    found = [row["name"] for row in rows if row["name"] == suffix or row["name"].endswith("__" + suffix)]
    assert len(found) == 1, found
    return found[0]


def test_actual_core_http_packaged_skill_metadata_and_owned_synthetic_peer(monkeypatch, tmp_path):
    configurations = []
    real = native.ManagedMcpSession

    def fixture(config):
        configurations.append(config)
        return real(replace(config, args=[str(Path(__file__).with_name("cadcraft_fake_native.py")), *config.args]))

    monkeypatch.setattr(native, "ManagedMcpSession", fixture)
    service = CadCraftMcpServer(cli=sys.executable, workspace=tmp_path, registry_dir=str(tmp_path / "registry"), port=0)
    try:
        handle = service.start(install_atexit_hook=False)
        client = McpClient(handle.mcp_url())
        identity = client.request(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "cadcraft-core-fixture", "version": "1"},
            },
        )
        client.request("notifications/initialized", {}, notification=True)
        assert identity["serverInfo"]["name"] == "dcc-mcp-cadcraft"
        loaded = client.call(choose(client.tools(), "load_skill"), {"skill_name": "cadcraft-core"})
        assert loaded["loaded"] and loaded["tool_count"] == 3
        rows = client.tools()
        names = {suffix: choose(rows, suffix) for suffix in ("native_tools", "native_describe", "native_call")}
        for suffix, name in names.items():
            tool = next(row for row in rows if row["name"] == name)
            assert [
                tool["annotations"][key]
                for key in ("readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint")
            ] == ([False, True, False, False] if suffix == "native_call" else [True, False, True, False])
        discovered = client.call(names["native_tools"], {})
        assert discovered["server_info"]["name"] == "cadcraft"
        assert discovered["server_info"]["version"] == "0.12.0"
        assert any(tool["name"] == "script" and not tool["adapter_callable"] for tool in discovered["tools"])
        for expected in (1, 2):
            result = client.call(names["native_call"], {"name": "inspect_drawing"})
            assert json.loads(result["native"]["content"][0]["text"])["calls"] == expected
        with pytest.raises(RuntimeError):
            client.call(names["native_call"], {"name": "script", "arguments": {"text": "unreviewed"}})
        assert len(configurations) == 1
        assert configurations[0].product == "cadcraft" and list(configurations[0].args) == ["mcp"]
    finally:
        service.stop()
    assert service.native.state == "closed"
    with socket.socket() as probe:
        assert probe.connect_ex(("127.0.0.1", handle.port)) != 0


@pytest.mark.parametrize("names", [[{"name": "native_call"}, {"name": "other__native_call"}], []])
def test_live_tool_resolution_rejects_ambiguity_or_missing_names(names):
    with pytest.raises(AssertionError):
        choose(names, "native_call")
