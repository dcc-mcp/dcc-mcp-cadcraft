import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from dxf_fixture import dxf

from dcc_mcp_cadcraft import host, native, policy


def test_own_identity_wins_with_all_sibling_environments_present(monkeypatch, tmp_path):
    own, sibling = tmp_path / "cad-marker", tmp_path / "sibling-marker"
    own.touch()
    sibling.touch()
    own.chmod(0o700)
    sibling.chmod(0o700)
    for product in (
        "PHOTOCRAFT",
        "FILMCRAFT",
        "PDFCRAFT",
        "VECTORCRAFT",
        "EFFECTCRAFT",
        "DECKCRAFT",
        "LIGHTCRAFT",
        "WORDCRAFT",
        "GRIDCRAFT",
    ):
        monkeypatch.setenv(product + "_CLI", str(sibling))
    monkeypatch.setenv("CADCRAFT_CLI", str(own))
    monkeypatch.setattr(host.shutil, "which", lambda *_: pytest.fail("CAD explicit setting must win"))
    assert host.resolve_cli() == (own.resolve(), "environment")
    monkeypatch.setenv("CADCRAFT_CLI", "")
    with pytest.raises(ValueError, match="CADCRAFT_CLI"):
        host.resolve_cli()
    monkeypatch.setenv("CADCRAFT_CLI", str(tmp_path / "missing-cad"))
    with pytest.raises(FileNotFoundError):
        host.resolve_cli()
    monkeypatch.delenv("CADCRAFT_CLI")
    monkeypatch.setattr(host.shutil, "which", lambda name: str(own) if name == "cadcraft-cli" else pytest.fail(name))
    assert host.resolve_cli() == (own.resolve(), "PATH")


def test_native_identity_and_launch_flags_are_product_specific(tmp_path):
    session = native.NativeSession(native.SessionConfig(cli=sys.executable, workspace=tmp_path))
    try:
        assert session.session.config.product == "cadcraft"
        assert list(session.session.config.args) == ["mcp"]
        assert session.session.config.cwd == session.workspace.private
        assert session.state == "new"
    finally:
        session.close()


@pytest.mark.parametrize("timeout", [True, float("inf"), float("nan"), 0, 31])
def test_product_timeout_fits_the_declared_core_budget(tmp_path, timeout):
    with pytest.raises(ValueError, match="timeout"):
        native.NativeSession(native.SessionConfig(cli=sys.executable, workspace=tmp_path, timeout=timeout))


@pytest.fixture
def workspace(monkeypatch, tmp_path):
    monkeypatch.setattr(policy, "require_publication_support", lambda: None)
    return SimpleNamespace(root=tmp_path, path=lambda name: tmp_path / "private" / name, read_private=lambda _: dxf())


def test_only_documented_no_template_metric_creation_is_forwarded(workspace):
    args, output = policy.prepare_call(
        "execute", {"command": "new", "params": {"metric": True, "template": "."}}, workspace
    )
    assert args == {"command": "new", "params": {"metric": True, "template": "."}} and output is None


@pytest.mark.parametrize(
    "name,args",
    [
        ("script", {"text": "code"}),
        ("command_line", {"text": "rectang"}),
        ("execute", {"command": "lisp", "params": {}}),
        ("execute", {"command": "open", "params": {"path": "/user/file"}}),
        ("execute", {"command": "new", "params": {"metric": True, "template": "/outside"}}),
        ("execute", {"command": "new", "params": {"metric": 1, "template": "."}}),
        ("execute", {"command": "rectang", "params": {"p1": [0, 0], "p2": [10, 10], "thickness": 1}}),
        ("execute", {"command": "rectang", "params": {"p1": [0, 0], "p2": [float("inf"), 10]}}),
        ("execute", {"command": "rectang", "params": {"p1": [0, 0], "p2": [0, 10]}}),
        ("save", {"path": "../outside.dxf"}),
        ("save", {"path": "result.step"}),
        ("save", {"path": "result.dxf", "binary": True}),
        ("render", {"path": "result.png", "width": 8192}),
        ("render", {"path": "result.png", "fit": False}),
        ("open", {"path": "user.dwg"}),
        ("list_commands", {}),
        ("query_entities", {"offset": 1}),
    ],
)
def test_unreviewed_commands_paths_and_export_options_are_rejected(workspace, name, args):
    with pytest.raises((ValueError, TypeError)):
        policy.prepare_call(name, args, workspace)


def test_skill_cli_entrypoint_and_launcher_manifest_identity_are_cadcraft():
    root = Path(__file__).parents[1]
    assert 'cadcraft = "dcc_mcp_cadcraft:CadCraftMcpServer"' in (root / "pyproject.toml").read_text()
    assert 'dcc-mcp-cadcraft = "dcc_mcp_cadcraft.cli:main"' in (root / "pyproject.toml").read_text()
    skill = root / "src/dcc_mcp_cadcraft/skills/cadcraft-core"
    assert "name: cadcraft-core" in (skill / "SKILL.md").read_text()
    assert "dcc: cadcraft" in (skill / "SKILL.md").read_text()
    assert "tools: tools.yaml" in (skill / "SKILL.md").read_text()
    assert '["apps"]["cadcraft"]' in (root / "src/dcc_mcp_cadcraft/host.py").read_text()
