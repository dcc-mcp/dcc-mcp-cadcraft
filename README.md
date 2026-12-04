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

## Install and enable the official CLI

`dccmcp` is the standard installation and enablement path for shell-capable
agents. The installer also provides `dcc-mcp-cli` as a compatibility alias.
Review the installer before running it. On Linux or macOS:

```bash
curl -fL https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-cli/main/scripts/install-cli.sh -o install-cli.sh
cat install-cli.sh
sh ./install-cli.sh
```

On Windows PowerShell:

```powershell
Invoke-WebRequest https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-cli/main/scripts/install-cli.ps1 -OutFile .\install-cli.ps1
Get-Content -Raw .\install-cli.ps1
& .\install-cli.ps1
```

Keep the CLI current with `dccmcp update check` and `dccmcp update apply`.
Use the CLI to discover hosts and tools, review the returned JSON plan, and
then execute an approved installation:

```bash
dccmcp dcc-types
dccmcp list
dccmcp search --query "cadcraft metric rectangle" --dcc-type cadcraft
dccmcp describe <tool-slug>
dccmcp install --dcc-type cadcraft --json
dccmcp install --dcc-type cadcraft --execute --json
```

This adapter needs `dcc-mcp-core` 0.22.2 or newer and the approved shared
DCC-MCP Runtime for Python dependencies. The Core project keeps its existing
Python 3.7 compatibility declaration; this bounded CADCraft candidate itself
uses Python 3.10 or newer because the audited native qualification code needs
that language level. See the
[adapter install runbook](https://dcc-mcp.github.io/dcc-mcp-core/guide/adapter-install-sop)
for verification, upgrade and removal steps.
