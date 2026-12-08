"""Roll moment at zero incidence against Mach number: every CFD run of the sector family
(k-omega SST on two meshes, Euler) with the JPL, MDAC and AEDC fin-only experiments, the AEDC + LaRC total roll and Paek's Euler.

Usage: plot_all_runs.py <repo root> <out.png> [ru]
Sign: our Mx (Paek's sign; the report's C_l is -Mx). Steady runs: mean of the last 100 its;
Euler runs that did not settle (Ma 0.8-1.4): mean of the last 500.
"""
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from matplotlib.legend_handler import HandlerTuple

root = Path(sys.argv[1]); out = Path(sys.argv[2]); ru = "ru" in sys.argv[3:]
SST = [(1.2, "s26_M1p2"), (1.6, "s13_sector"), (1.9, "s24_M1p9"), (2.2, "s25_M2p2"), (2.5, "s22_M2p5"), (3.0, "s23_M3p0")]
SST_FINE = [(1.3, "s55_M1p3_mdac"), (1.4, "s56_M1p4_mdac"), (1.6, "s34_mdac"), (2.5, "s35_M2p5_mdac"), (3.0, "s36_M3p0_mdac")]
EULER = [(0.8, "s45_euler_M0p8"), (0.9, "s46_euler_M0p9"), (1.1, "s49_euler_M1p1"), (1.2, "s40_euler_M1p2"), (1.3, "s47_euler_M1p3"),
         (1.4, "s48_euler_M1p4"), (1.6, "s37_euler"), (1.9, "s41_euler_M1p9"), (2.2, "s42_euler_M2p2"), (2.5, "s43_euler_M2p5"),
         (3.0, "s44_euler_M3p0")]
UNSTEADY = {0.8, 0.9, 1.1, 1.2, 1.3, 1.4}
T = {"mdac": r"MDAC (литература, эксп.) (fin only), различные $\varphi$", "aedc": r"AEDC (литература, эксп.) (fin only), различные $\varphi$",
     "total": r"AEDC + LaRC (литература, эксп.) (total), различные $\varphi$",
     "paek": "Paek (литература, числ.), Euler",
     "jpl": "JPL (литература, эксп.)", "sst": "k-Omega-SST", "fine": "k-Omega-SST (уточненная сетка)", "eul": "Euler",
     "x": r"$M_\infty$", "y": r"$m_x$, $\alpha = 0$"} if ru else {
     "mdac": r"MDAC (literature, exp.) (fin only), various $\varphi$", "aedc": r"AEDC (literature, exp.) (fin only), various $\varphi$",
     "total": r"AEDC + LaRC (literature, exp.) (total), various $\varphi$",
     "paek": "Paek (literature, num.), Euler",
     "jpl": "JPL (literature, exp.)", "sst": "k-Omega-SST", "fine": "k-Omega-SST (refined mesh)", "eul": "Euler",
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


def fin_only(datasets, quantity="Cl_a0_fin"):
    """{Mach: {dataset: Mx}} for roll series of one quantity; Mx = -C_l, repeated points of a series averaged."""
    acc = {}
    for r in lit:
        if r["dataset"] in datasets and r["quantity"] == quantity:
            acc.setdefault(round(float(r["Mach"]), 3), {}).setdefault(r["dataset"], []).append(-float(r["value"]))
    return {m: {ds: sum(v) / len(v) for ds, v in d.items()} for m, d in acc.items()}


by = fin_only(("CX5C04", "CX5C05", "CX5C06"))      # MDAC, phi = 0, 22.5, 45
bm = sorted(by)
ae = fin_only(("DT9C08", "DT9C09"))                # AEDC, phi = 0, 45
am = sorted(ae)
tot = fin_only(("CT9S08", "CT9S09"), "Cl_a0")    # AEDC + LaRC main balance (whole model), phi = 0, 45
tm = sorted(tot)

fig, ax = plt.subplots(figsize=(8, 5.5))
ax.grid(True, alpha=0.4); ax.axhline(0, color="k", lw=0.8)
band = ax.fill_between(bm, [min(by[m].values()) for m in bm], [max(by[m].values()) for m in bm], color="C1", alpha=0.2, lw=0)
m0 = [m for m in bm if "CX5C04" in by[m]]
mdac, = ax.plot(m0, [by[m]["CX5C04"] for m in m0], "-s", color="C1")
aband = ax.fill_between(am, [min(ae[m].values()) for m in am], [max(ae[m].values()) for m in am], color="C3", alpha=0.15, lw=0)
a0 = [m for m in am if "DT9C08" in ae[m]]
aedc, = ax.plot(a0, [ae[m]["DT9C08"] for m in a0], "-^", color="C3")
tband = ax.fill_between(tm, [min(tot[m].values()) for m in tm], [max(tot[m].values()) for m in tm], color="C4", alpha=0.15, lw=0)
t0 = [m for m in tm if "CT9S08" in tot[m]]
total, = ax.plot(t0, [tot[m]["CT9S08"] for m in t0], "-.v", color="C4")
pk, = ax.plot(*zip(*paek("Present")), "--", color="C7")
jpl, = ax.plot(*zip(*paek("JPL Experiment")), "s", color="k")
sst, = ax.plot(*series(SST), "-o", color="C0")
fine, = ax.plot(*series(SST_FINE), "D", color="C0", mfc="white", mew=1.5)
ex, ey = series(EULER, lambda m: 500 if m in UNSTEADY else 100)
eul, = ax.plot(ex, ey, "-*", color="C2", ms=10)
ax.set_xlabel(T["x"]); ax.set_ylabel(T["y"])
ax.legend([(band, mdac), (aband, aedc), (tband, total), pk, jpl, sst, fine, eul], [T[k] for k in ("mdac", "aedc", "total", "paek", "jpl", "sst", "fine", "eul")],
          handler_map={tuple: HandlerTuple(ndivide=None)}, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2)
if ru:
    comma = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",").replace("-", "−"))
    ax.xaxis.set_major_formatter(comma); ax.yaxis.set_major_formatter(comma)
fig.tight_layout(); fig.savefig(out, dpi=200); print("wrote", out)
