# Fixed-release solid/STEP/STL gap

Official CADCraft v0.12.0 resolves to source
`bad1073fdf10a521949f6b542837b564719d0023`. Its README presents a 2D/3D product
direction, but the exact implemented IO dispatch in `crates/io/src/lib.rs`,
`write_framed` (lines124..129), selects DXF/DWG, SVG, PNG or PDF and returns
`IoError::Unsupported` for other extensions. `crates/mcp/src/tools.rs`
describes save as DXF/DWG or SVG/PNG/PDF. No STEP/STL exporter or solid-box
modeling API is inferred from the product description.

The workspace Cargo.toml/Cargo.lock and recursive source tree contain no OCCT
dependency. The upstream AGENTS.md explicitly excludes OpenCASCADE in its
clean-room/library policy. Consequently OCCT license/runtime terms from another
product must not be attributed to this release. Root code is MIT OR Apache-2.0;
the actual release NOTICE separately identifies acadrust/DWG MPL-2.0, optional
OFL fonts and trademark terms. The adapter distributes no vendor binaries.

The useful implemented slice is explicit metric 2D geometry, native DXF and
supported representations. A future solid/STEP/STL feature needs an actual
official API/format implementation and a separate geometry/unit/volume/mesh
contract. This adapter neither writes a CAD engine nor synthesizes STEP/STL
while labeling it a native export. Another CAD/DCC consumer remains its own
owner-controlled acceptance task.
