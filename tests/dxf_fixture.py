"""Synthetic ASCII DXF boundary fixtures; not vendor-produced qualification."""


def dxf(*, insunits=4, measurement=1, flags=1, vertices=((10, 20), (30, 20), (30, 30), (10, 30)), extra=()):
    pairs = [
        (0, "SECTION"),
        (2, "HEADER"),
        (9, "$ACADVER"),
        (1, "AC1032"),
        (9, "$INSUNITS"),
        (70, insunits),
        (9, "$MEASUREMENT"),
        (70, measurement),
        (9, "$LUNITS"),
        (70, 2),
        (0, "ENDSEC"),
        (0, "SECTION"),
        (2, "ENTITIES"),
        (0, "LWPOLYLINE"),
        (8, "0"),
        (90, 4),
        (70, flags),
    ]
    for x, y in vertices:
        pairs.extend([(10, x), (20, y)])
    pairs.extend(extra)
    pairs.extend([(0, "ENDSEC"), (0, "EOF")])
    return "".join(f"{code}\n{value}\n" for code, value in pairs).encode()
