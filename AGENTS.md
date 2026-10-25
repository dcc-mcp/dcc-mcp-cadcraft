# Independent CADCraft bounded 2D candidate

This package owns CADCraft only, with public Core and the official MCP SDK.
Keep Craft and all sibling sources untouched. Product-private SDK/workspace
helper reuse retains MIT attribution; it is not a new shared framework.
Root owns Git, private draft/CI and publication decisions. No Git writes,
publisher/release workflow, namespace registration or package upload here.

Only original bounded axis-aligned 2D geometry is reviewed. The exact upstream
v0.12.0 CLI supports `mcp` without automation-root flags. Do not invent sibling
flags, STEP/STL or a solid CAD engine. No command-line text, scripts/LISP,
plug-ins, remote/UI attach, external paths, existing user drawing or app state.
New metric drawings use the documented no-template `.` sentinel. A strict
staged DXF subset is used only for the workflow's own published native output.

Use a fresh private cwd and create-new descriptor-based publication; Windows
mutations fail closed. These controls are not an OS sandbox. No local vendor
execution/install/download-to-executable or GUI; ordinary tests may start only
their explicitly created Python fixtures. Exact audited vendor CLI execution
is restricted to root-controlled isolated Linux CI. Source/archive streaming
for hashes is allowed, with no extracted vendor file kept locally.

Preserve the original 20x10 mm rectangle contract and independent geometry,
unit and persistence checks. Record raw/uncertain outcomes, revoke reuse and
never replay submitted operations automatically. Preserve separate root-code,
DWG/MPL, optional-font and trademark license boundaries. Technical docs/code
are English. Do not claim GUI, STEP/STL, solids or downstream DCC consumption.
