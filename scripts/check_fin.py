#!/usr/bin/env python3
"""Measure fin 0 on an ASCII STL and compare it with the report's drawing.

Usage:
    python3 scripts/check_fin.py <fins.stl> [--scale 1000]

The STL may be the scad's stabilizers.stl (mm) or the wall of a finished
mesh (m, --scale 1000), extracted in the case with
    surfaceMeshExtract -constant -patches '(stabilizers)' fins.stl
The targets are the report's own dimensions (fin F1: RD-TM-72-1 Vol 1 Fig. 2,
PDF p.29; TD-77-5 Fig. 2, PDF p.50; Table 4) at 1 in = 20 mm, not our scad.
"""

from __future__ import annotations

import argparse
import math
import re
import sys

IN = 20.0      # mm per report inch
ROOT = 1.900   # A: anchor radius, in


def section(tris, x0):
    """Points (horizontal, up) where the triangles cross x = x0, seen from behind looking upstream."""
    pts = []
    for t in tris:
        for a, b in ((0, 1), (1, 2), (2, 0)):
            (xa, ya, za), (xb, yb, zb) = t[a], t[b]
            if (xa - x0) * (xb - x0) < 0:
                s = (x0 - xa) / (xb - xa)
                pts.append((-(za + s * (zb - za)), ya + s * (yb - ya)))
    return pts


def circle(pts):
    """Least-squares circle (centre h, centre v, radius) through pts."""
    m = [[0.0] * 4 for _ in range(3)]
    for h, v in pts:
        row = (h, v, 1.0, h * h + v * v)
        for i in range(3):
            for j in range(4):
                m[i][j] += row[i] * row[j]
    for i in range(3):
        p = max(range(i, 3), key=lambda k: abs(m[k][i]))
        m[i], m[p] = m[p], m[i]
        for k in range(3):
            if k != i:
                f = m[k][i] / m[i][i]
                m[k] = [a - f * b for a, b in zip(m[k], m[i])]
    a, b, c = (m[i][3] / m[i][i] for i in range(3))
    return a / 2, b / 2, math.sqrt(c + a * a / 4 + b * b / 4)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stl")
    ap.add_argument("--scale", type=float, default=1.0, help="multiply coordinates to get mm")
    args = ap.parse_args()
    with open(args.stl) as fh:
        v = [tuple(float(c) * args.scale for c in m)
             for m in re.findall(r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", fh.read())]
    tris = [v[i:i + 3] for i in range(0, len(v), 3)]
    tris = [t for t in tris if all(p[1] > abs(p[2]) for p in t)]          # fin 0, on +Y
    if not tris:
        print("error: no fin on +Y (ASCII STL expected)", file=sys.stderr)
        return 1
    xs = [p[0] for t in tris for p in t]
    x_le, x_te = min(xs), max(xs)
    pts = section(tris, 0.5 * (x_le + x_te))

    # The outline is two concentric arcs joined by the tip (and root) faces.
    # The convex side is the one away from the arc centre: split by radius
    # about a first centre estimate, then fit each arc on its own.
    up = [p for p in pts if p[1] > 45.0]
    h, u, _ = circle(up)
    for _ in range(20):
        d = [math.hypot(p[0] - h, p[1] - u) for p in up]
        lo, hi = min(d), max(d)
        inner = [p for p, r in zip(up, d) if r < lo + 0.1 * (hi - lo)]
        outer = [p for p, r in zip(up, d) if r > hi - 0.1 * (hi - lo)]
        (h1, u1, r_in), (h2, u2, r_out) = circle(inner), circle(outer)
        h, u = 0.5 * (h1 + h2), 0.5 * (u1 + u2)
    r_mid = 0.5 * (r_in + r_out)
    root = (0.0, ROOT * IN)
    tip = max(outer, key=lambda p: p[1]), max(inner, key=lambda p: p[1])
    mid_tip = tuple(0.5 * (a + b) for a, b in zip(*tip))
    ang = lambda p: math.atan2(p[1] - u, p[0] - h)
    arc = math.degrees(ang(root) - ang(mid_tip)) % 360
    arc = min(arc, 360 - arc)

    rows = [
        ("R1, mid-thickness radius (in)", r_mid / IN, 1.900, 0.005),
        ("R2, outer radius (in)", r_out / IN, 2.000, 0.005),
        ("R3, inner radius (in)", r_in / IN, 1.800, 0.005),
        ("t, thickness (in)", (r_out - r_in) / IN, 0.200, 0.005),
        ("arc centre above the root (in)", (u - root[1]) / IN, 1.343, 0.005),
        ("arc centre beside the root (in)", abs(h) / IN, 1.343, 0.005),
        ("angle at the root, Fig. 2 (deg)", math.degrees(math.atan2(u - root[1], abs(h))), 45.0, 0.3),
        ("arc from root to tip (deg)", arc, 90.0, 0.5),
        ("tip off the root's radial line (in)", mid_tip[0] / IN, 0.0, 0.005),
        ("b/2 with the 0.02 in gap taken off (in)", (max(p[1] for p in pts) - 40.0) / IN - 0.02, 2.64, 0.005),
        ("C_R, chord (in)", (x_te - x_le) / IN, 7.0, 0.01),
        ("trailing edge at the base, x (in)", x_te / IN, 40.0, 0.005),
    ]
    ok = True
    print(f"{'quantity':42s} {'measured':>9s} {'report':>8s}")
    for name, got, want, tol in rows:
        good = abs(got - want) <= tol
        ok &= good
        print(f"{name:42s} {got:9.4f} {want:8.3f}  {'ok' if good else 'FAIL'}")
    side = "left" if min(p[0] for p in pts) < -5 else "right"
    ok &= side == "left"
    print(f"{'top fin bulges to the (looking upstream)':42s} {side:>9s} {'left':>8s}  {'ok' if side == 'left' else 'FAIL'}")
    print("FIN MATCHES THE REPORT" if ok else "FIN DOES NOT MATCH THE REPORT")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
