from threading import RLock
from types import SimpleNamespace

import pytest
from dxf_fixture import dxf

from dcc_mcp_cadcraft import native, policy
from dcc_mcp_cadcraft.sdk import NativeOutcomeUnknown


@pytest.fixture
def unit_session(monkeypatch, tmp_path):
    monkeypatch.setattr(policy, "require_publication_support", lambda: None)
    instance = native.NativeSession.__new__(native.NativeSession)
    instance._operation_lock = RLock()
    instance._mode = instance._bounds = None
    instance._inputs = {}
    calls, invalidated, published = [], [], []
    raw = {"isError": False, "content": [{"type": "text", "text": '{"saved":true}'}]}
    instance.session = SimpleNamespace(
        state="ready",
        server_info={"name": "cadcraft", "version": "0.12.0"},
        list_tools=lambda: [],
        call=lambda *args: (calls.append(args), raw)[1],
        invalidate=invalidated.append,
    )
    instance.workspace = SimpleNamespace(
        root=tmp_path,
        path=lambda name: tmp_path / name,
        read_private=lambda _: dxf(),
        publish_snapshot=lambda name, data: (
            published.append(data),
            {"path": str(tmp_path / name), "bytes": len(data)},
        )[1],
    )
    return instance, raw, calls, invalidated, published


def create_rectangle(instance):
    instance.call("execute", {"command": "new", "params": {"metric": True, "template": "."}})
    instance.call("execute", {"command": "rectang", "params": {"p1": [10, 20], "p2": [30, 30]}})


def test_one_rectangle_and_exact_admitted_snapshot_is_published(unit_session):
    instance, raw, calls, invalidated, published = unit_session
    create_rectangle(instance)
    result = instance.call("save", {"path": "original.dxf"})
    assert result["native"] is raw and published == [dxf()] and not invalidated
    assert result["validation"]["bounds"] == [[10, 20], [30, 30]]
    assert len(calls) == 3
    with pytest.raises(ValueError, match="one rectangle"):
        instance.call("execute", {"command": "rectang", "params": {"p1": [0, 0], "p2": [1, 1]}})
    with pytest.raises(ValueError, match="one fresh"):
        instance.call("execute", {"command": "new", "params": {"metric": True, "template": "."}})
    assert len(calls) == 3


def test_saved_wrong_geometry_preserves_native_and_revokes_reuse(unit_session):
    instance, raw, calls, invalidated, published = unit_session
    create_rectangle(instance)
    instance.workspace.read_private = lambda _: dxf(vertices=((10, 20), (40, 20), (40, 30), (10, 30)))
    with pytest.raises(NativeOutcomeUnknown) as caught:
        instance.call("save", {"path": "wrong.dxf"})
    assert caught.value.native_result is raw and invalidated and not published and len(calls) == 3


def test_native_mutation_error_is_explicit_and_does_not_advance_workflow(unit_session):
    instance, _, calls, invalidated, published = unit_session
    instance.session.call = lambda *args: (
        calls.append(args),
        {"isError": True, "content": [{"type": "text", "text": "refused"}]},
    )[1]
    result = instance.call("execute", {"command": "new", "params": {"metric": True, "template": "."}})
    assert not result["ok"] and result["outcome"] == "native_error" and invalidated and not published
    assert instance._mode is None and len(calls) == 1


def test_unreviewed_runtime_version_is_not_ready_or_callable(unit_session):
    instance, _, calls, invalidated, _ = unit_session
    instance.session.server_info["version"] = "0.13.0"
    with pytest.raises(RuntimeError, match="0.12.0"):
        instance.call("inspect_drawing")
    assert invalidated and not calls


def test_open_must_be_staged_and_on_a_fresh_workflow(unit_session):
    instance, _, calls, _, _ = unit_session
    with pytest.raises(ValueError, match="explicitly staged"):
        instance.call("open", {"path": "original.dxf"})
    instance._inputs["original.dxf"] = {"bounds": [[10, 20], [30, 30]]}
    instance.call("open", {"path": "original.dxf"})
    assert instance._mode == "reopened" and len(calls) == 1
    with pytest.raises(ValueError, match="fresh reopen"):
        instance.call("open", {"path": "original.dxf"})
