---
name: cadcraft-core
description: Create and verify one bounded original metric CADCraft rectangle through the official headless MCP engine.
compatibility: Python 3.10+; public Core; official MCP SDK; approved shared DCC-MCP Runtime
metadata:
  dcc-mcp:
    dcc: cadcraft
    version: "0.1.0.dev0"
    tools: tools.yaml
    layer: application
    requires_in_process: true
---

# CADCraft bounded metric drawing workflow

Load this Skill in the selected standalone CADCraft service. Native product,
version and actual schemas must be ready before the Core service is advertised.
Use the unique names returned by current paginated tools/list; do not infer a
slug. The three actions are native_tools, native_describe and native_call.

Discovery is not permission for generic execute, scripts or command-line text.
The reviewed execute commands are only new with {metric:true,template:"."}
and rectang with two finite bounded points p1/p2. Exactly one rectangle is
allowed after explicit metric creation. No user template, LISP, arbitrary
command, plug-in, remote app or GUI is selected.

The native fixture is 20x10 millimetres: p1=[10,20], p2=[30,30]. Inspect and
query the one model-space polyline. Save to a new logical .dxf, .svg or .pdf;
render to a new logical .png with explicit bounded dimensions and fit:true.
Names are simple basenames and never overwrite an existing file. The operator
may stage only the workflow's self-contained metric rectangle DXF before a
fresh service starts; open accepts only that staged logical name. A genuine
persistence test closes the first SDK child and starts a fresh owned service.

DXF headers INSUNITS=4 and MEASUREMENT=1 and the closed LWPOLYLINE are independently
read back. PNG/SVG/PDF representations do not imply a 1:1 physical plot scale,
STEP/STL or solids, GUI fidelity, ICC/OCIO equivalence or downstream DCC import.
This exact upstream release has no automation-root flags. Private cwd, staged
admission and output publication are workflow controls, not an OS sandbox.
Windows mutation/staging fails closed when descriptor support is unavailable.

If the native result or publication is uncertain, preserve raw replies and
artifacts, stop, and inspect. The adapter revokes reuse without automatic replay.
