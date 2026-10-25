# Retained original native regression fixture

`metric-rectangle-v012.dxf` is the unchanged 16,384-byte original rectangle
created by the audited official CADCraft 0.12.0 CLI in our first isolated Linux
CI. It is data, not a vendor binary. SHA256:
`56bb7d9e8c15609d36f2de5fe6f5b8f28ef38733f5961b3b91965904b97f5d06`.
The scoped Git `-text` attribute preserves its native CRLF bytes on all systems.
Do not normalize newlines or change the expected hash to accommodate a checkout.

Origin: private `dcc-mcp/dcc-mcp-cadcraft` Actions run 40227321410, exact adapter
commit `529603dc4234a6e3a9c55a66d00cbd5f042b1d2e`, artifact 12611666088.
The source is one original 20x10 mm closed rectangle, not a user drawing.

That first run acknowledged the native DXF save, then correctly revoked the
session when our overly strict admission omitted the writer's final group91
class instance counts. Raw first-run report/log/archive remain separate in
operator evidence. This fixture reproduces admission and independent geometry
readback without starting a CLI or claiming the failed run completed.

Pinned upstream `bad1073fdf10a521949f6b542837b564719d0023`,
`crates/io/src/dxf_write.rs:2633-2668`, calls `add_class_instance_counts` after
raw finish/data-store processing. Its group91 is the exact number of actual
code0 records for that class. The regression checks the original bytes and
rejects mismatched, duplicate and noncanonical counts. Geometry, units,
appearance and fresh-process pixel criteria remain unchanged.

The adapter's MIT terms cover this original qualification sample. Official
runtime, component, font and trademark terms remain separate; none is bundled.
