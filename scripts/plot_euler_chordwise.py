"""Chordwise fin roll of the Euler runs by Mach number: against chord, against chord / beta
(beta = sqrt(M^2 - 1), the supersonic similarity stretch) and accumulated from the leading edge.

Usage: plot_euler_chordwise.py <repo root> <out.png>
Sign: our Mx. Snapshots at the last iteration (wall_breakdown.csv); Paek's Fig. 12 for reference.
"""
import csv
import itertools
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(sys.argv[1]); out = Path(sys.argv[2])
CHORD, BIN = 140.0, 10.0
CASES = [(1.2, "s40_euler_M1p2"), (1.3, "s47_euler_M1p3"), (1.4, "s48_euler_M1p4"), (1.6, "s37_euler"), (1.9, "s41_euler_M1p9")]
COLOURS = ["#7a3fb8", "#2a78d6", "#1baf7a", "#e0a020", "#d6402a"]


def bins(case):
    b = {}
    with open(root / "results" / f"gm_arc_M1.6_{case}" / "wall_breakdown.csv") as fh:
        for r in csv.DictReader(line for line in fh if not line.startswith("#")):
            if r["group"] == "fin_chord":
                b[float(r["key"])] = b.get(float(r["key"]), 0.0) + float(r["Mx_p"]) + float(r["Mx_v"])
    return [b[k] for k in sorted(b)]


def paek(name):
    with open(root / "literature" / "Koreans_Fig12.csv") as fh:
        rows = list(csv.reader(fh))
    i = [n for n in rows[0] if n].index(name)
    return sorted((float(r[2 * i]), float(r[2 * i + 1])) for r in rows[2:] if len(r) > 2 * i + 1 and r[2 * i] and r[2 * i + 1])


plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e4e3de", "axes.edgecolor": "#c8c7c0"})
fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(15, 4.6))
x = [k * BIN + BIN / 2 for k in range(int(CHORD / BIN))]
for (mach, case), col in zip(CASES, COLOURS):
    b = bins(case); sec = [v / (BIN / CHORD) for v in b]; beta = math.sqrt(mach * mach - 1)
    a1.plot(x, sec, "-o", color=col, ms=3.5, lw=1.5, label=f"M = {mach}")
    a2.plot([v / beta for v in x], sec, "-o", color=col, ms=3.5, lw=1.5, label=f"M = {mach}")
    cum = [sum(b[: i + 1]) for i in range(len(b))]
    a3.plot([0] + [v + BIN / 2 for v in x], [0] + cum, "-o", color=col, ms=3.5, lw=1.5, label=f"M = {mach}")
p = paek("M1.5"); beta = math.sqrt(1.5 ** 2 - 1)
a1.plot([v * CHORD for v, _ in p], [v for _, v in p], "--", color="#1b1b1a", lw=1.2, label="Paek, M = 1.5")
a2.plot([v * CHORD / beta for v, _ in p], [v for _, v in p], "--", color="#1b1b1a", lw=1.2, label="Paek, M = 1.5")
cum, acc = [0.0], 0.0
for (x0, y0), (x1, y1) in itertools.pairwise(p):
    acc += 0.5 * (y0 + y1) * (x1 - x0); cum.append(acc)
a3.plot([v * CHORD for v, _ in p], cum, "--", color="#1b1b1a", lw=1.2, label="Paek, M = 1.5")
for a in (a1, a2, a3):
    a.axhline(0, color="#8a8984", lw=0.8, ls=(0, (3, 4)))
a1.set_xlabel("distance from the fin leading edge, mm"); a1.set_ylabel("sectional roll coefficient"); a1.set_ylim(-0.25, 0.35)
a2.set_xlabel(r"distance from the leading edge / $\sqrt{M^2-1}$, mm"); a2.set_ylim(-0.25, 0.35); a2.set_xlim(0, 215)
a3.set_xlabel("distance from the fin leading edge, mm"); a3.set_ylabel("roll accumulated from the leading edge")
a1.legend(frameon=False, fontsize=8.5, ncol=2); fig.tight_layout(); fig.savefig(out, dpi=170); print("wrote", out)
