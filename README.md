# Independent CADCraft MCP adapter candidate

This unpublished 0.1.0.dev0 candidate exposes one owned headless CADCraft 2D
session through public DCC-MCP Core APIs and the official MCP SDK. It has its
own CLI, adapter entry point and typed Skill, without Craft or sibling runtime
dependencies. Reuse the approved shared DCC-MCP Runtime for Python dependencies.

The bounded qualification slice is an original 20x10 mm closed rectangle:
explicit metric/no-template creation, native DXF save, a fresh owned CLI reopen
of that saved output, and supported SVG/PNG/PDF representations. Source and
export geometry, INSUNITS/MEASUREMENT and file/AssetSync receipts are checked
independently. Native vendor qualification is pending root-controlled Linux CI.

The exact official v0.12.0 CLI accepts `cadcraft-cli mcp`. It has no automation
read/write-root flags. A fresh private cwd, staged DXF admission and logical
new output names bound this adapter's workflow; they are not an OS sandbox.
No generic scripts, LISP, command-line strings, plug-ins, remote/UI connection,
arbitrary filesystem paths, user drawing or existing application is selected.
Mutation/staging require POSIX descriptor support and fail closed on Windows.

The release's IO export dispatch supports DXF/DWG/SVG/PNG/PDF; STEP/STL and solid
model construction are not implemented by this slice or invented here. PNG/PDF
representations do not establish a 1:1 plotted physical scale, GUI fidelity,
ICC/OCIO equivalence or successful import in Blender, Nuke or another DCC.

The new independent package must earn its own exact-source CI result. Code is
MIT; official runtime component/font/mark terms remain separate. No vendor is
bundled, installed or run locally, and there is no release/publisher workflow.
