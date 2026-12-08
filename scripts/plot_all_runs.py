"""Roll moment at zero incidence against Mach number: every CFD run of the sector family
(k-omega SST on two meshes, Euler) with the JPL and MDAC fin-only experiments and Paek's Euler.

Usage: plot_all_runs.py <repo root> <out.png> [ru]
Sign: our Mx (Paek's sign; the report's C_l is -Mx). Steady runs: mean of the last 100 its;
runs that did not settle (hollow markers): mean of the last 500.
"""
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker

root = Path(sys.argv[1]); out = Path(sys.argv[2]); ru = "ru" in sys.argv[3:]
SST = [(1.2, "s26_M1p2"), (1.6, "s13_sector"), (1.9, "s24_M1p9"), (2.2, "s25_M2p2"), (2.5, "s22_M2p5"), (3.0, "s23_M3p0")]
SST_FINE = [(1.3, "s55_M1p3_mdac"), (1.4, "s56_M1p4_mdac"), (1.6, "s34_mdac"), (2.5, "s35_M2p5_mdac"), (3.0, "s36_M3p0_mdac")]
EULER = [(0.8, "s45_euler_M0p8"), (0.9, "s46_euler_M0p9"), (1.1, "s49_euler_M1p1"), (1.2, "s40_euler_M1p2"), (1.3, "s47_euler_M1p3"),
         (1.4, "s48_euler_M1p4"), (1.6, "s37_euler"), (1.9, "s41_euler_M1p9"), (2.2, "s42_euler_M2p2"), (2.5, "s43_euler_M2p5"),
         (3.0, "s44_euler_M3p0")]
EULER_VARIANTS = [(1.3, "s53_euler_M1p3_coarse"), (1.3, "s52_euler_M1p3_rz200")]     # 2.8 M and 12.9 M cells
UNSTEADY = {0.8, 0.9, 1.1, 1.2, 1.3, 1.4}
T = {"jpl": "эксперимент JPL", "mdac": "эксперимент MDAC, только оперение", "band": r"то же, разброс по $\varphi$",
     "paek": "Paek и др., Эйлер", "sst": "расчет, k-ω SST, базовая сетка", "fine": "расчет, k-ω SST, подробная сетка, условия MDAC",
     "eul": "расчет, Эйлер", "eulu": "расчет, Эйлер, не установился", "var": "расчет, Эйлер, M = 1,3: 2,8 и 12,9 млн ячеек",
     "x": r"$M_\infty$", "y": r"$m_x$, $\alpha = 0$"} if ru else {
     "jpl": "JPL experiment", "mdac": "MDAC experiment, fins only", "band": r"same, scatter over $\varphi$",
     "paek": "Paek et al., Euler", "sst": "CFD, k-ω SST, base mesh", "fine": "CFD, k-ω SST, finer mesh, MDAC conditions",
     "eul": "CFD, Euler", "eulu": "CFD, Euler, not settled", "var": "CFD, Euler, M = 1.3: 2.8 and 12.9 M cells",
     "x": "Mach number", "y": r"roll moment coefficient, $\alpha = 0$"}


def mean(case, n=100):
    path = root / "results" / f"gm_arc_M1.6_{case}" / "coefficients.csv"
    if not path.exists():
        return None
    with open(path) as fh:
        rows = list(csv.DictReader(fh))[-n:]
    return sum(float(r["Mx"]) for r in rows) / len(rows)


def series(cases, n=lambda m: 100):
    pts = [(m, mean(c, n(m))) for m, c in cases]
    return [m for m, v in pts if v is not None], [v for _, v in pts if v is not None]


def paek(name):
    with open(root / "literature" / "Koreans_Fig5.csv") as fh:
        rows = list(csv.reader(fh))
    i = [n for n in rows[0] if n].index(name)
    return sorted((float(r[2 * i]), float(r[2 * i + 1])) for r in rows[2:] if len(r) > 2 * i + 1 and r[2 * i] and r[2 * i + 1])


with open(root / "literature" / "B1_B1F1_digitized.csv") as fh:
    lit = [r for r in csv.DictReader(fh) if r["valid"] == "1"]
by = {}
for ds in ("CX5C04", "CX5C05", "CX5C06"):          # fin-only at phi = 0, 22.5, 45; Mx = -C_l
    for r in lit:
        if r["dataset"] == ds and r["quantity"] == "Cl_a0_fin":
            by.setdefault(round(float(r["Mach"]), 3), {})[ds] = -float(r["value"])
bm = sorted(by)

BLUE, ORANGE, GREEN, GREY, BLACK = "#2a78d6", "#eb6834", "#1baf7a", "#6f6e69", "#1b1b1a"
plt.rcParams.update({"font.size": 10.5, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
                     "grid.color": "#e4e3de", "axes.edgecolor": "#c8c7c0"})
fig, ax = plt.subplots(figsize=(9.2, 6.2))
ax.axhline(0, color="#8a8984", lw=0.8, ls=(0, (3, 4)))
ax.fill_between(bm, [min(by[m].values()) for m in bm], [max(by[m].values()) for m in bm], color=ORANGE, alpha=0.16, lw=0, label=T["band"])
m0 = [m for m in bm if "CX5C04" in by[m]]
ax.plot(m0, [by[m]["CX5C04"] for m in m0], "-s", color=ORANGE, lw=1.4, ms=4.5, label=T["mdac"])
ax.plot(*zip(*paek("Present")), "--", color=GREY, lw=1.3, label=T["paek"])
ax.plot(*zip(*paek("JPL Experiment")), "s", color=BLACK, ms=6.5, label=T["jpl"])
ax.plot(*series(SST), "-o", color=BLUE, lw=2.0, ms=5.5, label=T["sst"])
ax.plot(*series(SST_FINE), "D", color=BLUE, ms=7, mfc="white", mew=1.8, label=T["fine"])
ex, ey = series(EULER, lambda m: 500 if m in UNSTEADY else 100)
ax.plot(ex, ey, "-*", color=GREEN, lw=1.8, ms=11, mec="white", mew=0.8, label=T["eul"])
ax.plot([m for m in ex if m in UNSTEADY], [v for m, v in zip(ex, ey) if m in UNSTEADY], "*", color=GREEN, ms=11, mfc="white", mew=1.3, label=T["eulu"])
ax.plot(*series(EULER_VARIANTS, lambda m: 500), "x", color=GREEN, ms=7, mew=1.6, label=T["var"])
ax.set_xlabel(T["x"]); ax.set_ylabel(T["y"]); ax.set_xlim(0.4, 3.15)
ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2)
if ru:
    comma = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−"))
    ax.xaxis.set_major_formatter(comma); ax.yaxis.set_major_formatter(comma)
fig.tight_layout(); fig.savefig(out, dpi=200); print("wrote", out)
