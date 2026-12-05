"""Bounded native CADCraft 2D session; official SDK owns its headless process."""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from threading import RLock

from .admission import inspect_dxf, inspect_output
from .host import resolve_cli
from .policy import READ_ONLY_TOOLS, REVIEWED_TOOLS, prepare_call, rectangle
from .sdk import ManagedMcpSession, NativeOutcomeUnknown, StdioMcpConfig
from .workspace import Workspace


@dataclass(frozen=True)
class SessionConfig:
    cli: Path | str | None
    workspace: Path | str
    timeout: float = 30


class NativeSession:
    def __init__(self, config: SessionConfig):
        if (
            type(config.timeout) not in (int, float)
            or not math.isfinite(config.timeout)
            or not 0.1 <= config.timeout <= 30
        ):
            raise ValueError("native operation timeout must be finite and from 0.1 through 30 seconds")
        self.config = config
        self._operation_lock = RLock()
        self.binary, self.binary_source = resolve_cli(config.cli)
        if self.binary is None:
            raise FileNotFoundError("CADCraft CLI not found; configure CADCRAFT_CLI or explicit cli")
        self.workspace = Workspace(Path(config.workspace))
        # This release has no automation-root flags. No --connect/--lazy/--launch,
        # user template, script or profile is selected. The private cwd is not an OS sandbox.
        self.session = ManagedMcpSession(
            StdioMcpConfig(
                product="cadcraft", binary=self.binary, args=["mcp"], cwd=self.workspace.private, timeout=config.timeout
            )
        )
        self._mode = None
        self._bounds = None
        self._inputs = {}

    @property
    def state(self):
        return self.session.state

    @property
    def server_info(self):
        return self.session.server_info

    def _tools(self):
        tools = self.session.list_tools()
        if self.server_info.get("version") != "0.12.0":
            self.session.invalidate("native version is outside this reviewed CADCraft profile")
            raise RuntimeError("only the audited CADCraft 0.12.0 profile is reviewed")
        return tools

    def list_tools(self):
        with self._operation_lock:
            return [dict(tool, adapter_callable=tool["name"] in REVIEWED_TOOLS) for tool in self._tools()]

    def describe_tool(self, name):
        with self._operation_lock:
            self._tools()
            return dict(self.session.describe_tool(name), adapter_callable=name in REVIEWED_TOOLS)

    def stage_input(self, source, name=None):
        with self._operation_lock:
            if self.state != "new" or self._mode is not None:
                raise RuntimeError("reopen input is staged only before the fresh native session starts")
            selected = name if name is not None else Path(source).name
            if Path(selected).suffix.lower() != ".dxf":
                raise ValueError("only this workflow's owned metric rectangle DXF is staged")
            receipt = self.workspace.stage(Path(source), selected)
            geometry = inspect_dxf(self.workspace.read_private(selected))
            self._inputs[selected] = geometry
            return dict(receipt, geometry=geometry)

    def call(self, name, arguments=None):
        with self._operation_lock:
            supplied = {} if arguments is None else arguments
            args, output = prepare_call(name, supplied, self.workspace)
            next_mode, next_bounds = self._mode, self._bounds
            if name == "execute":
                if supplied["command"] == "new":
                    if self._mode is not None:
                        raise ValueError("one fresh metric drawing is allowed per owned session")
                    next_mode = "metric"
                else:
                    if self._mode != "metric" or self._bounds is not None:
                        raise ValueError("one rectangle is allowed after explicit metric/no-template creation")
                    next_bounds = rectangle(supplied["params"])
            elif name == "open":
                if self._mode is not None or supplied["path"] not in self._inputs:
                    raise ValueError("fresh reopen requires one explicitly staged owned rectangle DXF")
                next_mode, next_bounds = "reopened", self._inputs[supplied["path"]]["bounds"]
            elif name in {"save", "render"} and self._bounds is None:
                raise ValueError("create or freshly reopen the reviewed rectangle before exporting")
            self._tools()
            native = self.session.call(name, args)
            if native.get("isError", False):
                if name not in READ_ONLY_TOOLS:
                    self.session.invalidate("native mutation error may leave partial in-memory state")
                return {"ok": False, "outcome": "native_error", "native": native}
            result = {"ok": True, "outcome": "completed", "native": native}
            if output is not None:
                try:
                    snapshot = self.workspace.read_private(output)
                    info = inspect_output(output, snapshot)
                    if output.lower().endswith(".dxf"):
                        if any(
                            not math.isclose(a, b, rel_tol=0, abs_tol=1e-9)
                            for p, q in zip(info["bounds"], next_bounds, strict=True)
                            for a, b in zip(p, q, strict=True)
                        ):
                            raise ValueError("saved DXF geometry differs from the original rectangle")
                    result["validation"] = info
                    result["published"] = self.workspace.publish_snapshot(output, snapshot)
                except BaseException as exc:
                    self.session.invalidate("native write acknowledged but exact output publication failed")
                    error = NativeOutcomeUnknown(
                        "native write acknowledged but publication is unverified; preserve artifacts, never replay"
                    )
                    error.native_result = native
                    raise error from exc
            self._mode, self._bounds = next_mode, next_bounds
            return result

    def close(self):
        with self._operation_lock:
            self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
