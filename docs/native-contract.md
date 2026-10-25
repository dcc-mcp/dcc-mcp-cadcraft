# Fixed native qualification contract

The original drawing is one axis-aligned closed 2D rectangle with corners
(10,20), (30,20), (30,30), (10,30), in millimetres. Width20mm, height10mm,
area200mm2 and perimeter60mm are fixed before native execution. Coordinates
use an absolute1e-9mm tolerance; the separate oracle also checks perimeter
within1e-8mm and area within1e-7mm2. The source/header contract requires
INSUNITS=4, MEASUREMENT=1 and LUNITS=2, each in DXF group70. The sole model
entity is LWPOLYLINE, group90=4 and closure group70 bit1; no extra geometry,
nonzero Z, elevation, thickness, width, bulge or nondefault extrusion qualifies.

The official v0.12.0 source writes millimetres for metric drawings. Creation
uses documented `execute new {metric:true,template:"."}`. The dot explicitly
selects no template. The exact source also skips the configured default
template when metric is supplied; no claim is made that metric:true itself
would load a user template. No command-line/script/LISP or generic command is
forwarded. Only `execute rectang {p1,p2}` follows creation.

The first fresh owned headless CLI creates and saves DXF, SVG and PDF, and
renders a fitted640x480PNG. The DXF goes through actual Core FileAssetSyncStore:
revision1, digest identity, path-free manifest, stale-revision conflict and
exact materialization under a new consumer root. Only that original published
rectangle DXF is staged into a second fresh owned CLI. The second process
opens it, queries/inspects and saves/renders the same formats. Original source
and materialized DXF bytes must remain unchanged; resaved DXF geometry/units
must still satisfy the independent fixed oracle.

Each native phase uses a new public Core service and official SDK context with
args exactly `["mcp"]`, a fresh private cwd and no GUI binding. Linux child
receipts first enumerate `/proc/self/task/*/children`, then inspect only the
new own child for parent PID, birth ticks and audited executable inode/device.
The first own child must be gone before the second is created. No private SDK
process fields, arbitrary PID or Windows/shared host is inspected.

PNG files must be640x480 RGB/RGBA, under2MiB, with at least two colors and ten
pixels outside the largest background color. Full decoded RGBA SHA must match
before/after fresh reopening. SVG must remain bounded/link-free/code-free with
a finite positive viewBox and1..32 vector marks. Independent pypdf readback
requires one unencrypted, unrotated, positive bounded PDF page with drawing
content and no active annotations. SVG/PDF physical plot scale is not claimed
to be1:1. PNG/SVG/PDF checks do not establish ICC/OCIO equivalence.

Every raw native/Core return or error is recorded before assertions. A failed
report remains false and retains independent primary and cleanup errors. Output
publication is create-new and hash checked. Native call counts, phase identities,
source/CLI/license provenance, installed versions and all evidence-member hashes
are retained. There is no Blender/Nuke/other-DCC consumer or GUI qualification.

This is a new unpublished independent candidate. Its actual native qualification
is pending the root-controlled exact-head Linux CI; ordinary synthetic tests,
source hashes and historical sibling results are not native success.
