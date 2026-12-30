# Experiment log: Ma 1.6 validation

This log tracks the validation against the wrap-around-fin report (B1F1, Ma 1.6,
α = 0). Targets are listed in `CLAUDE.md` → "Validation target". Metrics are
given as the mean over the last 100 iterations of `results/<case>/coefficients.csv`,
plus `results/<case>/wall_breakdown.csv` for the base/forebody split.

| Metric | Target | Acceptance |
|---|---|---|
| `Mx` (= −C_ℓ), fin-only roll (MDAC CX5C04) | +0.0094 | +0.006 … +0.013 (φ scatter) |
| C_Af (forebody), MDAC DX5B04 | 0.490 | report only (LaRC CT9S08: 0.400) |
| C_Ab (base, full base area), MDAC DX5B04 | 0.150 | report only (LaRC CT9S08: 0.097) |

## Policy

1. **One change per step.** Each step changes exactly one thing relative to the
   current baseline case. If a result is neutral or better, that case becomes
   the new baseline; if not, the baseline stays.
2. **Cases go through the normal pipeline.** First clone the baseline with
   `python3 scripts/create_case.py --template openfoam/<baseline> --case openfoam/<new> --N 4 --xi 90 --L 140 --Mach 1.6`.
   Then edit dictionaries, run `./rebuild-mesh.sh openfoam/<new>` and
   `./run-simulation.sh openfoam/<new>`. No hand-copied case directories and no
   hand-edited meshes.
3. **Everything is committed locally and pushed to `origin`**, in two commits
   per step. The CFD server never commits. It only syncs with
   `git fetch && git reset --hard origin/master`. That is safe because the
   server holds no edits to tracked files, and result files copied back to it
   are identical. It also keeps untracked cases, meshes and runs. New case
   dictionaries are created locally with `create_case.py` and reach the
   server by that sync. `results/<case>/` is copied back from the server before
   the result commit. The two commits are:
   - *Setup:* `test(sNN): <what changes>`, containing the new case's
     dictionaries (tracked by `.gitignore`: `0/`, `system/`,
     `constant/*Properties`, `case.foam`) and this log's entry with the
     hypothesis. Commit this before meshing.
   - *Result:* `test(sNN): results — <one-line outcome>`, containing
     `results/<case>/` and the filled-in log entry.
4. **Naming:** `openfoam/arc_M1.6_sNN_<slug>`, where `NN` is the step number.
5. Solves run one at a time. A ~13 M-cell case fills the server's memory.

## Reference cases (before this log)

These cases existed before the policy. Their dictionaries were committed as
found, and only their results are logged.

| Case | Change | Mcells | Mx | % | Cx | Notes |
|---|---|---|---|---|---|---|
| `arc_M1.6_buf0` | wall-layer fix, `nBufferCellsNoExtrude 0` | 11.04 | +0.00292 | 18 | 0.670 | first clean Ma 1.6 run |
| `arc_M1.6_finvol` | + per-fin boxes (tight level 5 at 4 mm, wide level 4 at 12 mm) | 12.66 | +0.00784 | 49 | 0.668 | gain at the fin TE / base |
| `arc_M1.6_finwake` | + boxes to x = 0.83/0.89, base-wake cylinder level 4 | 13.30 | +0.00852 | 53 | 0.654 | **baseline**. C_Af 0.454, C_Ab 0.202 |
| `arc_M1.6_fin6` | finwake with fins (6 7), fuselage (4 5), fin layers 10 @ 1.6 | 12.87 | ≈ 0 | 0 | 0.648 | three changes at once; unexplained, stopped at it. 968 |
| `gm_arc_M1.6` | wall-conformal zoned Gmsh mesh (no snappy), stopped at it. 1754 | 10.86 | −0.00211 | −13 | 0.630 | **Gmsh baseline**. C_Af 0.432, C_Ab 0.198; TE bevels +0.0019 vs finwake +0.0106 |

## Steps

### s00: diagnostics on `finwake` (no solve)
Hypothesis: none. This step locates the roll deficit and the high base drag
using `scripts/wall_breakdown.py`, checks the outer boundary for reflected
waves, and compares fin pressure between `fin6` and `finwake`.

**Result (2026-09-29).** Data: `results/arc_M1.6_{finwake,fin6}/wall_breakdown.csv`.
`fin6` was sampled at it. 900.

Fin roll (`Mx`) split into three pieces, each a small net of large opposing
concave and convex terms:

| | finwake | fin6 |
|---|---|---|
| LE bevels (concave + convex) | +0.1275 − 0.1135 = **+0.0140** | +0.0135 |
| flat surfaces | −0.0806 + 0.0647 = **−0.0159** | −0.0155 |
| TE bevels | −0.0409 + 0.0515 = **+0.0106** | **+0.0022** |
| fins total | +0.0086 | +0.0001 |

- **`fin6` is explained by the trailing edge.** Its LE and flat-surface roll
  are within 4 % of `finwake`. The whole collapse is in the TE bevels, which
  sit exactly in the base plane inside the base expansion. Earlier, the
  `finvol` gain also came from the TE. The TE bevel term is the one that swings
  with the mesh, and not monotonically.
- **Base:** C_Ab = 0.202 in both cases; the fin-surface mesh doesn't move it.
  Base Cp goes from −0.156 on the axis to −0.21 at the rim. The target is
  C_Ab 0.10, i.e. mean Cp −0.10.
- **Forebody:** C_Af = 0.454 (nose 0.181, cylinder friction 0.060,
  fins 0.213) against a target of 0.40.
- **Farfield (p on lines at r = 0.1 to 0.59 m, x up to 3 m):** the nose wave
  leaves through the farfield at x ≈ 0.62 with +6 % amplitude. An inward
  reflection would reach r = 0.1 only at x ≈ 1.25. That is downstream of the
  wake recompression (x ≈ 1.0–1.05), so it cannot reach the fins or the base
  recirculation. A larger domain is not expected to change Mx or C_Ab.

### s01: larger domain (supervisor's suggestion), deferred to the end
Planned: farfield radius 0.6 → 1.2 m and outlet 5.6 → 3.2 m, with near-body
cells kept identical. s00 predicts no effect (reflections reach the axis only
downstream of the wake recompression), so it runs last as a confirmation.

### s02: coarser fuselage surface upstream of x = 0.6 m (enabler)
Case `arc_M1.6_s02_fuscoarse`, baseline `arc_M1.6_finwake`. One change in
`snappyHexMeshDict`: `fuselage` surface level (5 6) → (4 5), plus an
`aftBodySleeve` cylinder (x 0.60–0.81, r ≤ 50 mm) at level 5, so the fin
region, base rim and base disk keep their old surface level.

Hypothesis: neutral. `Mx` and C_Ab stay within 2 % while about 3 M fuselage
layer cells are freed, making room for the base refinement (s03). This is
supported by s00: `fin6` coarsened the whole fuselage and its LE and
flat-surface roll did not move.
Pass: |ΔMx| ≤ 2 %, |ΔC_Ab| ≤ 2 %; then s02 becomes the baseline.

**Result (2026-09-29): FAIL, not neutral. Baseline stays `finwake`.**
10.24 M cells, 3.06 M fewer than finwake. Fuselage faces went from 446 k to
198 k, and fin layer coverage is 98 %. `checkMesh` reported **Mesh OK**, the
first time for this mesh family. The solve ran 1000 its.

| | finwake | s02 | Δ |
|---|---|---|---|
| Mx (last 100) | +0.00852 | +0.00588 | −31 % |
| fin LE / flat / TE | +0.0140 / −0.0159 / +0.0106 | +0.0128 / −0.0149 / +0.0078 | TE −26 % |
| C_Ab | 0.202 | 0.199 | −1.6 % |
| C_Af | 0.454 | 0.438 | −3.5 % |
| friction nose / cylinder | 0.0129 / 0.0602 | 0.0074 / 0.0475 | −43 % / −21 % |
| Cz, My (should be 0) | 0.0000, 0.0000 | −0.0014, +0.014 | asymmetric |

- **Not converged:** Cx is still drifting (0.614 at it. 500, 0.637 at it. 1000),
  and My peaked at 0.018 around it. 700. The arm My/Cz ≈ 10 D places the
  spurious lateral force at the base, so the base wake went asymmetric.
- **Friction is surface-level sensitive.** Level 4 on the forebody cuts skin
  friction by 20–40 %, and `fin6` shows the same drop (nose 0.0074, cylinder
  0.044). The forebody boundary layer is not resolved at level 4, and may not
  be converged at level 5 either. With a 0.58 mm layer stack, most of it sits
  in the volume cells.
- **Confound (my setup error):** `aftBodySleeve` runs to x = 0.81, so it also
  refined the first 10 mm behind the base from level 4 (`baseWake`) to level 5.
  That puts a 5 → 4 level jump inside the base recirculation. The asymmetry and
  the TE change cannot be attributed to the forebody change alone.

### s03: less dissipative reconstruction limiter
Case `arc_M1.6_s03_wmuscl`, baseline `arc_M1.6_finwake`. One change in
`fvSchemes`: `reconstruct(rho|U|T)` goes from `wVanLeer gradTVD` to
`wMUSCL gradTVD`. That is HiSA's weighted monotonized-central limiter,
`max(min(r/cd, (1+r)/2, 1/cd), 0)`, which clips less than van Leer. Same mesh
dictionaries, so the mesh must reproduce finwake's 13,304,176 cells. It runs
from scratch for 1000 its, like the baseline. It is not a restart, because
finwake's Cx is still drifting at it. 1000 and a restart would mix the limiter
with extra convergence.

Hypothesis: the roll lives in ±0.1 concave/convex terms at the 45° LE/TE
bevels (s00), where the flow turns 22.5° through a detached LE shock and a TE
expansion into the base. van Leer's clipping at those extrema smears both. A
less dissipative limiter should sharpen them and move the LE and TE pieces.
The direction is not predicted.
Pass: none. This is a sensitivity test. |ΔMx| > 10 % means the limiter
matters and the numerics join the list of error sources.

Result: *pending*

### s04: finer axial cells in the near wake behind the TE (Gmsh mesh)
Case `gm_arc_M1.6_s04_tewake`, baseline `gm_arc_M1.6` (wall-conformal zoned
Gmsh mesh, 10.86 M cells; at it. 1500 Mx −0.0021, Cx 0.630, C_Af 0.432,
C_Ab 0.198). One change in `system/gmshParams`: `hRelax` 2.0 → 0.5 mm. That
caps the axial cells from the base plane to `xSlabEnd` (x 800–830, across the
whole slab) and sets the start of the wake zone's axial ramp at x = 830
(0.5 mm there, `hWake` 4 mm at x = 1200). The bevel itself is already at
0.2–0.31 mm and does not change. Budget: 13.07 M cells (fins 7.58 M, wake
0.56 M), close to the 13.3 M that HiSA has survived on 12 ranks.

Hypothesis: the fin LE and flat-surface roll agree across finwake, fin6 and
the Gmsh mesh, but the TE bevels give +0.0106 in finwake against about
+0.002 in fin6 and Gmsh. finwake's fin boxes reach x = 830/890 at level 5/4
(0.42/0.83 mm axially); the Gmsh near wake has 2 mm cells from x = 806. The
TE bevels sit in the base expansion, so a coarse near wake may smear the
expansion and the base pressure that load them.
Pass: TE-bevel roll moves towards finwake's +0.0106 (|Δ| > 0.002), or C_Ab
moves. If neither moves, the near-wake axial resolution is ruled out.

Result (2026-10-06): **not run.** The mesh built cleanly (13,069,674
hexahedra, the same checkMesh flags as the baseline), but HiSA was killed by
the kernel's out-of-memory killer at it. 52 (rank 7 at 4.5 GB). The baseline
peaks at about 46 GB for 10.86 M cells, about 4.3 GB per million, so about
12 M cells is the limit on 12 ranks with this mesh. Replaced by s06 (0.7 mm).

### s05: near-wake axial cell 1.0 mm (ladder point between baseline and s04)
Case `gm_arc_M1.6_s05_tewake1`, baseline `gm_arc_M1.6`. One change in
`system/gmshParams`: `hRelax` 2.0 → 1.0 mm (s04 has 0.5). Budget 11.58 M
cells (fins 6.15 M, wake 0.50 M). It runs on a second machine at the same time
as s04 (README step 5b).

Hypothesis: as s04. With the baseline (2.0) and s04 (0.5), this gives three
points at a constant refinement ratio of 2. Those give the order of
convergence and an extrapolated value for the TE-bevel roll and C_Ab.
Pass: none on its own. It feeds the ladder.

Result: *pending*

### s06: near-wake axial cell 0.7 mm (s04 within the memory limit)
Case `gm_arc_M1.6_s06_tewake07`, baseline `gm_arc_M1.6`. One change in
`system/gmshParams`: `hRelax` 2.0 → 0.7 mm. Budget 12.20 M cells, an
estimated 53 GB peak on the CFD server, which is borderline. With s05 (1.0)
it gives the ladder 2.0 / 1.0 / 0.7.

Hypothesis and pass: as s04.

Result (2026-10-08): **no effect.** Stopped at it. 4391, flat since about
it. 1500. Mean of the last 100 its: Cx 0.6310, Mx −0.00217 (baseline 0.6301,
−0.00211). C_Af 0.432, C_Ab 0.199 (baseline 0.432, 0.198). Fin roll by chord
is identical to the baseline to four decimals: LE +0.0132, flats −0.0172,
TE bevels +0.0019. Base Cp −0.164 at the axis to −0.209 at r = 25 mm, as before.
The axial cell behind the TE is ruled out, both for the roll and for C_Ab.
s05 (1.0 mm) would add nothing and is not needed. The remaining difference
from finwake is the cross-section resolution of the fin region (finwake
0.94 mm at level 5, Gmsh 2.25 mm in the hood and 3 mm outside it).

### s07: TE-bevel flow on `gm_arc_M1.6` and `finwake` (no solve)
Hypothesis: the TE-bevel viscous Cx is negative on the Gmsh mesh (−0.0001
on both bevels) and positive on finwake, so the Gmsh flow separates on the
bevels. `scripts/te_map.py` maps Cp and axial skin friction on fin 0 over the
last 8 mm of chord (0.5 mm bins), in four span bands. It reads the
`wallSample` written by `wall_breakdown.py`. The bevel runs 4.83 mm, from
the shoulder at dx ≈ 4.8 mm to the TE at x = 800.

**Result (2026-10-11): confirmed. The Gmsh bevels separate on both sides;
on finwake only the concave one does.**

| | Gmsh convex | Gmsh concave | finwake convex | finwake concave |
|---|---|---|---|---|
| Cf_x on the bevel (×10³) | −0.5 … −1.4 | −0.4 … −1.5 | +0.2 … +4.0 | −0.1 … −1.4 (r > 50 mm) |
| reversed from | ~0.5 mm past the shoulder, all spans | same | root corner only (r < 50, last 2 mm) | ~1 mm past the shoulder |
| Cp on the bevel | −0.36 → −0.24 | −0.36 → −0.23 | −0.37 … −0.38, held to the TE | −0.37 → −0.19 |

- On Gmsh the expansion at the shoulder decays straight back to the base
  pressure (Cp ≈ −0.24) and is the same on both sides, so the TE bevels
  cancel (+0.0019). On finwake the convex bevel stays attached and holds
  Cp ≈ −0.37 over the outer three span bands, while the concave bevel
  separates. That asymmetry is finwake's +0.0106.
- The Gmsh shoulder also lacks finwake's skin-friction peak (Cf_x ≈ +4·10⁻³
  over the first 1 mm of the bevel and the last 1 mm of the flat), which
  suggests the expansion fan at the shoulder is under-resolved.
- So the roll gap is a separation question on the convex TE bevel, decided
  in the first ~1 mm past the shoulder. The cells normal to the bevel and
  across the shoulder are the target of the s09+ ladder. Which mesh is
  physically right is not known yet.

### s08: chordwise grading at the TE bevel's shoulder (Gmsh mesh)
Case `gm_arc_M1.6_s08_teshoulder`, baseline `gm_arc_M1.6`. One change in
`system/gmshParams`: the new key `hTEShoulder` 0 → 0.2 mm. Axial edges
leaving the fin's TE shoulder (x = z2 = 795.17) now start at 0.2 mm and
grow at 1.2. Before, the shoulder was a free end: on the bevel the cells
grew from 0.2 mm at the TE to about 1 mm at the shoulder, and on the flat
ahead of it they were at the 2.5 mm `hFinChord` cap. The bevel goes from
10 to 14 chordwise cells. That count is coupled to a sleeve circumferential
family through the tip column, so the nose and body zones grow as well.
Budget: 12.02 M cells (baseline 10.86), below s06's 12.20 M, which ran.

Hypothesis: s07 places the separation within ~0.5 mm past the shoulder
on both bevels. The Gmsh shoulder also lacks finwake's skin-friction peak,
so the expansion fan there is under-resolved. The cells normal to the
bevel are not the cause: inside the 6 mm wrap they stay well below the
`hFinSpan` cap. Resolving the corner chordwise should keep the convex
bevel attached and move the TE-bevel roll towards finwake's +0.0106.
Pass: TE-bevel roll moves by more than +0.002, or the convex bevel's
Cf_x turns positive (`scripts/te_map.py`). If neither happens, the
shoulder's chordwise resolution is ruled out.

**Result (2026-10-13): no effect. Ruled out.** 12,017,570 cells, with
the same checkMesh flags as the baseline. The run was flat from it. 1300
and stopped at it. 2768; the peak memory was 50 GB.

| | s08 | baseline |
|---|---|---|
| Mx (last 100) | −0.00210 | −0.00211 |
| Cx | 0.6297 | 0.6301 |
| C_Af / C_Ab | 0.431 / 0.199 | 0.432 / 0.198 |
| TE bevels concave + convex | −0.0389 + 0.0406 = **+0.0017** | +0.0019 |

- The grading does resolve the shoulder. Cf_x now peaks at +3…+6·10⁻³
  over the last 1 mm of the flat and the first 0.5 mm of the bevel, as on
  finwake (`te_map.txt`).
- Both bevels still reverse from about 0.75 mm past the shoulder, at every
  span, as in the baseline. The separation is not caused by the
  under-resolved expansion fan.
- Remaining differences from finwake at the TE: the cells normal to the
  bevel past the layer stack (Gmsh grows at 1.2 to ~1 mm inside the
  wrap), the wake behind the TE across the span, and the numerics
  (s03 limiter, never run). Gmsh separating symmetrically while finwake
  stays attached on the convex side could also be a snappy artefact. That
  is not ruled out.

### s09: support sting behind the base (Gmsh mesh)
Case `gm_arc_M1.6_s09_sting`, baseline `gm_arc_M1.6`. One change: a sting
of diameter 1.12 in (28.448 mm) from the base to x = 1150, i.e. 4.4 D behind
the base and past the wake recompression at x ≈ 1000–1050. The size is
AEDC's sting 4S, "S-1.12F-35.38-1.850M", read as 1.12 in at the model end
(report PDF p.15, printed p.11). The report gives no sting size for LaRC
or MDAC.

In `gmshParams`: `stingDiameter 28.448`, `xStingEnd 1150`. The sting is the
wall patch `sting`, in its own sleeve zone that replaces the axis cores
behind the base. The `forces` function object still integrates only
`fuselage` and `stabilizers`, so the sting is not in the coefficients. The
base becomes an annulus, 87.4 % of the base area. Budget: 11.08 M cells
(baseline 10.86).

Why: the base pressure was measured on the sting (PDF p.15). The report's
C_Af = C_A − C_Ab removes the base load. C_Ab and the roll cannot be
corrected for the sting, so they include it. Our sting-free C_Ab is 0.20;
the tunnel gives 0.10 (LaRC) and 0.15 (MDAC). The TE bevels, our volatile
roll term (s07, s08), sit in that base flow.

Hypothesis: the sting raises the base pressure (C_Ab falls towards
0.10–0.15). That weakens the expansion behind the TE and changes the
TE-bevel separation and loading. The direction of the roll change is not
predicted.
Pass: none; this is a sensitivity test. If |ΔMx| > 0.002, or the TE-bevel
term changes, the sting matters for the validation. C_Ab is reported two
ways: the annulus force over S, and −Cp_b over the full base area.

**Result (2026-10-20): no effect, on the roll or on the base pressure.**
11,081,062 cells. All 40 seams stitched, including the sleeve's. checkMesh
gave no broken cells; max skewness was 6.46 (baseline 6.03). The run was
flat from it. 1000 and stopped at it. 1762, at 38.5 s/it and 44 GB.

| | s09 | baseline |
|---|---|---|
| Mx (last 100) | −0.00209 | −0.00211 |
| C_A (gauge pressure, `wall_breakdown`) | 0.610 | 0.630 |
| C_Af | 0.4325 | 0.432 |
| C_Ab, annulus force / S (area 0.873 S) | 0.177 | 0.198 |
| base Cp, mean (= C_Ab over the full base area) | −0.20 (−0.194 … −0.208) | −0.198 (−0.16 … −0.21) |
| LE / TE bevels concave + convex | +0.0133 / +0.0019 | +0.0133 / +0.0019 |

- The base pressure is unchanged. The lower C_Ab is only the area the
  sting covers. The convex TE bevel still has reversed flow at every span
  (`te_map.txt`, the same as s08's table).
- **`coefficients.csv` Cx (0.680) is wrong by +0.0706.** The `forces`
  object integrates absolute p (`pRef` 0). Without the sting's disk the
  walls are not closed, which adds p∞·πr_s²/(q∞S) = 0.0706. The viscous
  parts agree (0.0891) and Mx is unaffected (the disk is on the axis). Use
  the `wall_breakdown` C_A. The case's `forces` now has `pRef $pInf`, so
  clones of it are correct.
- A sting of d/D = 0.36 is ruled out as the cause of the C_Ab gap
  (0.20 vs 0.10–0.15) and of the roll deficit.
- `wall_breakdown.py` failed at first on stitched faces with more than 10
  vertices, which OpenFOAM writes over several lines; the parser is fixed.

### s10: bare body B1 against the report over Mach, Ma 1.6 first
Case `gm_b1_M1.6`: `gm_no_stab_M1.6`'s bare-body case (BCs, `postProcess`)
with `gm_arc_M1.6`'s `gmshParams`, i.e. the finned baseline's mesh without
the fins. Budget 6.20 M cells (the old `gm_no_stab_M1.6` is 9.6 M, with
nTheta 16 and a finer layer stack).

Why: our base pressure is C_Ab ≈ 0.20 with fins and 0.175 on the bare body,
against the report's B1F1 0.10 (LaRC) or 0.15 (MDAC), and B1 alone 0.086.
In both series the report's Ma 1.6 point is a dip: B1 alone goes 0.22 at
Ma 1.3, 0.086 at 1.6, 0.14 at 1.9. Reference: B1 alone, AEDC DT9B01,
digitized by the user in `literature/B1_MainBalance_{1,2,3}.csv`
(report PDF p.55–57).

Hypothesis: if our C_Ab and C_Af follow the tunnel at the Mach numbers
around 1.6, the 1.6 point is a tunnel artefact and the base flow needs no
numerics or turbulence-model change. If we sit about 2× high everywhere,
the base flow itself is wrong.
Plan: Ma 1.6 first, which also checks the grid against `gm_no_stab_M1.6`
(C_Ab 0.175, C_Af 0.230). Its cost decides how many more Mach numbers to
run (candidates 1.2, 1.3, 1.9, 2.36, 2.86, then transonic). Each is a
`create_case.py --template openfoam/gm_b1_M1.6 --Mach M` clone. This is the
first run with core pinning and jemalloc.

**Result, Ma 1.6 (2026-10-21):** 6,199,936 cells, 10 seams stitched, checkMesh
with one aspect-ratio flag (552 cells) and no broken cells. Flat from it. 1300
(Cx 0.4079 → 0.4091 at it. 1847), 19.9 s/it, so about 7 h to converge.

| B1 alone, Ma 1.6 | C_Af | C_Ab (= −Cp_b mean) | C_A |
|---|---|---|---|
| s10, 6.2 M | 0.228 | 0.181 | 0.409 |
| `gm_no_stab_M1.6`, 9.6 M | 0.230 | 0.175 | 0.405 |
| report B1 (AEDC DT9B01) | 0.167 | 0.086 | 0.253 |

- Grid-independent at this level (C_Af 1 %, C_Ab 3.5 %). The gap to the
  tunnel is not resolution.
- Base Cp −0.151 on the axis to −0.190 at r = 25 mm.
- Run history: hung at it. 248 on an Open MPI TCP handshake (fixed with
  `--mca btl self,sm`, c24e931, resumed with `--resume`). Then SIGKILL at
  it. 1847, almost certainly OOM: with jemalloc's decay disabled, freed
  memory never went back to the kernel (42 GB at it. 592 on a ~27 GB case).
  Reconstructed and post-processed by hand at it. 1800.

Other Mach numbers: `gm_b1_M1.3` and `gm_b1_M1.9`, the neighbours of the
report's Ma 1.6 dip, run in sequence (`create_case.py --template
openfoam/gm_b1_M1.6 --Mach M`; same mesh, same freestream p and T, so
Re ∝ U). Report B1 C_Ab / C_Af: Ma 1.3 0.220 / 0.239, Ma 1.9 0.140 / 0.096.
If ours land near those values, the 1.6 point is the tunnel's outlier.

**Result, Ma 1.3 and 1.9 (2026-10-22):** same 6.2 M mesh, 20.5 s/it. Ma 1.3
was flat from it. ~2400 (Fx +0.02 % to it. 3500) and was stopped and
post-processed at it. 3500. Ma 1.9 was stopped at it. 1100, with Fx still
creeping +0.2 N per 100 iterations (≈ 0.15 % left on C_A). Cy, Cz and the
moments are ≤ 1e-4, as the axisymmetry requires.

| B1 alone | C_Af ours / report | C_Ab ours / report | C_A ours / report |
|---|---|---|---|
| Ma 1.3 (it. 3500) | 0.248 / 0.239 | 0.222 / 0.220 | 0.470 / 0.459 (+2 %) |
| Ma 1.6 (it. 1800) | 0.228 / 0.167 | 0.181 / 0.086 | 0.409 / 0.253 (+62 %) |
| Ma 1.9 (it. 1100) | 0.213 / 0.096 | 0.163 / 0.140 | 0.376 / 0.236 (+59 %) |

Report C_A = C_Af + C_Ab (both on S_ref 12.566 in²; C_A itself is not
plotted). Our split: nose pressure 0.181 / 0.167 / 0.157 and friction
0.067 / 0.061 / 0.056 at Ma 1.3 / 1.6 / 1.9.

- Ma 1.3 matches on both base and forebody. The same mesh and numerics miss
  Ma 1.6 and 1.9 by about 60 % in C_A.
- The report's C_A drops 45 % from Ma 1.3 to 1.6, ours 13 %. Its C_Af at
  Ma 1.6 equals our nose pressure drag alone, leaving nothing for friction,
  and at Ma 1.9 (0.096) it is below our nose pressure drag (0.157). No split
  of our C_A fits the tunnel at Ma 1.6–1.9.
- The B1F1 data split the same way by facility. At Ma 1.6, LaRC CT9S08 gives
  C_Af 0.400, C_Ab 0.097, C_A 0.497, and MDAC DX5B04 gives 0.490, 0.150,
  0.640. The base dip at Ma 1.6 is only in the C/D-prefixed series (B1
  DT9B01, B1F1 CT9S08/S09); MDAC has none. Our finned C_A is 0.656
  (`finwake`), 0.630 (`gm_arc_M1.6`) and 0.610 (s09), i.e. on MDAC.
- The fin increment in C_Af agrees: LaRC 0.400 − 0.167 = 0.233, ours
  0.454 − 0.228 = 0.226.

**Conclusion: the base flow is not a numerics problem, and nothing changes in
the base modelling.** The LaRC/AEDC axial data at Ma 1.6–1.9 are
inconsistent with the same series at Ma 1.3 and with MDAC. How C_Af and C_Ab
were reduced is in the original data reports (refs 1–6, p.17), which we
don't have. The axial targets move to MDAC DX5B04 (table above), with
LaRC as a lower reference. Results: `results/gm_b1_M1.{3,6,9}/`.

### s11: first wall cell on the TE bevels, `finwake` vs Gmsh (no solve)
Hypothesis: `finwake`'s convex TE bevel stays attached because snappy drops
the layer stack at the sharp fin edges (the ~4 mm staircase band known since
the September layer fix), so its wall cell there is coarse (high y⁺), while
the Gmsh mesh keeps 3 µm and separates.
Method: `finwake` re-meshed unchanged on the new server (13,298,786 cells,
fin layers 12.1/13, 97.1 %). `scripts/first_cell.py` samples the wall cells'
centres onto the fin patch and reports h1 = 2 × the face-to-centre wall
distance. Validated on s09 (Gmsh): 2.4–4.0 µm on every fin surface, no face
above 10 µm.

**Result (2026-10-22): rejected.** `finwake`, fin 0, r = 50–80 mm, h1 in µm:

| Distance before TE | Convex bevel | Concave bevel |
|---|---|---|
| 4.75 mm (shoulder at 4.83) | 2.8–3.1 | 2.9–3.1 |
| 4.25 mm (Gmsh separates here, s07/s08) | 3.3–4.1 | 3.9–4.3 |
| 3.25 mm | 7–9 | 8 |
| 1.75 mm | 19–22 | 22 |
| 0.25 mm (TE edge) | 140–170 | 160–170 |

- Where the Gmsh flow separates, both meshes have a 3–4 µm wall cell.
- The layer collapse is real (median 33 µm, p90 147 µm over all TE
  bevels), but it builds up downstream of the separation point and is the
  same on both sides, while only the convex side stays attached on finwake.
- Still different between the meshes: chordwise cells along the bevel
  (snappy 0.2–0.4 mm; Gmsh graded at the shoulder only, growing towards
  ~1 mm), bevel-normal cells past the 0.6 mm stack (snappy 0.2–0.5 mm; Gmsh
  ratio 1.2 to the 2.25 mm cap, ~1 mm at the wrap edge), and the turbulence
  model question.

Next: s12, refine the Gmsh TE region (along and off the bevel) to snappy's
level, to test whether the Gmsh separation is grid-converged before any
turbulence-model comparison (SA, then EBRSM). In parallel, the user checks
the TE geometry in the report (bevel sides, shoulder radius, BL trip).
Results: `results/arc_M1.6_finwake/first_cell.txt`,
`results/gm_arc_M1.6_s09_sting/first_cell.txt`.

### s12: rounded fin LE, r = 0.16 mm (Gmsh)
Case `gm_arc_M1.6_s12_leround`: `gm_arc_M1.6` with `finLERadius 0.16` and
`hLERound 0.07` in `gmshParams`. Fig. 2 and Table 4 give the LE and TE
apexes a radius r = 0.008 in (0.16 mm here); the bevel shoulders are sharp
(both confirmed by the user). The apex stays at x = 660 (C_R apex to apex),
so the inscribed round moves the wedge and its shoulder 0.26 mm forward.

The TE stays sharp, as a documented deviation. With a rounded TE ending on
the base plane, the round, the base face and the rim meet tangentially at
every fin root, which hexahedra cannot fill. Shifting the fin 0.16 mm aft
avoids that, but the round then crosses the rim's shear-layer surface
r = R behind the base and breaks the wake-core blocks under each fin. The
TE needs its own re-layout of the base region; deferred until we know
whether the radius matters at all.

Geometry (`scripts/gmesh`): each LE half (the round's arc and the bevel)
is one exact quadratic NURBS edge, and the fin is its section revolved
about the arc axis. The scad's ruled wedges pair the arcs' root angles;
the revolved wedges are cones, which differ from them by < 8 um on the
exposed fin. Exposed fin volume +199 mm^3 (4 x 49.4 mm^3 in the LE slab:
the barrel is 0.26 mm longer), wall area +20 mm^2. All geometry checks
pass. The wall-area check tolerance is 5e-5 for this geometry: OCC's area
of trimmed NURBS pieces is off by up to 0.5 mm^2 (checked against direct
integration).

Mesh: 4 cells on each half of the round (first cell 0.07 mm at the apex).
The LE's chordwise count is tied, through the LE C-grid, to the radial
count at the hood front and from there to the sleeve's circumferential
count. So the finer LE also refines the body and nose rings: 12.07 M
cells (baseline 10.86; fins 5.69, body 3.59, nose 1.26). That is the only
side effect. Coarsened test mesh: near the LE the minimum scaled Jacobian
and the number of cells below 0.1 are the same as the baseline's (0.0071,
107).

Hypothesis: the round changes the LE bevel roll by a few percent (the LE
bow shock is detached either way), and the TE separation, which decides
the sign, is unaffected. Baseline `gm_arc_M1.6`: Mx −0.00204, LE +0.01319,
flat −0.01717, TE +0.00194.
**Result (read 2026-11-15; the run ended at it. 1659 on 2026-11-02 and was
never collected): the 0.16 mm LE radius moves the roll by −0.0045.** Mx
−0.00670 (flat from it. 1200, ±0.00003) against the sharp-LE baseline's
−0.00211 (it. 1754). Cx 0.6300 vs 0.6303. The whole change is on the LE
bevels: concave +0.1128 (sharp +0.1257), convex −0.1029 (sharp −0.1125),
net +0.0099 vs +0.0132; the flat sides and the TE bevels move by < 0.0003.
So the report's apex radius, 2 % of the fin thickness, shifts the roll by
half the full-body target, and in the wrong direction. The review (Sharma
& Kumar) says the same in words: "the edge shape has a significant effect
on the roll moment of the wraparound fins". Every sector case s13–s29 uses
the sharp LE (`finLERadius 0`). The TE apex (also r = 0.16 mm in the report)
is still sharp in both families; its layout was deferred (see above).

### Target change (2026-10-21): compare the fin-only roll
The report's own data (user-digitized B1F1 in `literature/`) show:
- At α = 0 the 4-fin model should not depend on φ, but MDAC's total reads
  −0.0227 / −0.0287 / −0.0229 at φ = 0 / 22.5 / 45 at Ma 1.6, and LaRC reads
  −0.0163 / −0.0149 at φ = 0 / 45. The measured repeatability is ±0.003 or
  more.
- At every Mach the fin-only roll ("rolling moment due to fin", fin-balance
  sum) is 22–77 % of the total. Our smooth body carries < 2 % of the roll,
  so the CFD roll is fin roll and the total includes hardware we don't model.

The target is now the MDAC fin-only C_ℓ = −0.0094 at Ma 1.6, φ = 0
(`Mx = +0.0094`), with the φ scatter (`Mx` +0.006 … +0.013) as the pass band.
`CLAUDE.md` → Validation target lists the assumptions: S_ref 12.566 in²,
and C_NF perpendicular to the root radius line, which makes the p.18
formula equal to the exact fin roll; checked on s09.

Re-scored at Ma 1.6:

| Case | Mx (fin roll) | vs +0.0094 |
|---|---|---|
| `finwake` | +0.0086 | 92 %, **pass** |
| `finvol` | +0.0078 | 83 %, pass |
| `s02` | +0.0059 | 63 %, borderline (edge of the band) |
| `fin6` | ≈ 0 | fail |
| Gmsh `gm_arc_M1.6`, s06, s08, s09 | −0.0020 … −0.0022 | wrong sign, fail |
| Gmsh sector s13 (= full body) | −0.0022 | wrong sign, fail |
| s14 rFar 1.2 m / s15 growth 1.2 / s16 SA | −0.0007 (oscillating) / −0.0017 / −0.0004 | wrong sign, fail |
| s17 Re 2.33e6 / s18 rFar clean / s19 coarse / s21 fine | −0.0041 / −0.0018 / −0.0004 / −0.0020 | wrong sign, fail |
| s22 Ma 2.5 / s23 Ma 3.0 (targets +0.0056…+0.0171 / +0.0192…+0.0253) | +0.0120 / +0.0149 | right sign: pass / 77 % |
| Mach sweep s26 / s24 / s25 (Ma 1.2 / 1.9 / 2.2) | +0.0020 (unsteady) / −0.0060 / +0.0044 | CFD crossover ≈ Ma 2.05; Ma 1.2 target +0.025 |

The open question is unchanged: snappy keeps the convex TE bevel attached and
lands in the band; Gmsh separates both bevels (s07, s08) and gets the wrong
sign. Which TE flow is physical decides it.

### s13–s16: one unattended queue (2026-11-03)
Prompted by Sharma & Kumar, "A Ready Reckoner of CFD for Wrap-around Fins"
(INCAS Bull. 11(2) 2019, `literature/mesh-literature.pdf`), and the
professor's suggestion to try Spalart-Allmaras. The four steps form a
ladder, each one change from the previous, run back to back by
`scripts/run_queue.sh` on the server (`endTime 2000` for all four; the Gmsh
family was read at it. 1500 so far). Template: `gm_arc_M1.6` (Mx −0.00204,
Cx 0.630, 10.86 M cells).

### s13: 90° periodic sector of the Gmsh mesh
Case `gm_arc_M1.6_s13_sector`: `caseProperties` `sectors 4`. At α = 0 the
flow is 4-fold periodic, so one fin in a 90° wedge with cyclic sides is the
same problem at a quarter of the cells. `gen_mesh.py` tags every block with
its wedge (cell zones `<zone>_w<k>`); `rebuild-mesh.sh` keeps wedge 0 (fin
0, +Y) with `topoSet`/`subsetMesh`, pairs the exposed faces as a rotational
`cyclic` (`wedgeA` z < 0, `wedgeB` z > 0), then stitches the seams inside
the wedge. `post_process.py` and `wall_breakdown.py` scale Cx, Mx and the
areas by `sectors`; Cy, Cz, My, Mz are one fin's and are no longer a check.
Layout change forced by the cut: the wedge boundary is the gap-ray plane
(52.79° from the fin) inside Γ and the strip G → C1 (to 45° on P) outside
it, and the wake and far end caps used 20 radial rays with the axis inside
a core block. They now take the sleeve's ring (16 rays, square core on the
bisector rays, rim cylinder) plus the outer zone's lines to P, leaving W
twice (one prism per fin, W–E–D). The equal-wedge-volume check in
`checks.py` confirms the classification. Full mesh 11.32 M (was 10.86;
wake 0.79 vs 0.56 M, far 0.43 vs 0.33 M), wedge ≈ 2.8 M.
Hypothesis: the sector reproduces the full body. Pass: Mx within ±0.0003
of −0.00204, Cx within ±0.003 of 0.630 (s04–s06 moved the wake cells and
changed Mx by < 0.0002, so the wake layout should not matter). This is
also the first HiSA run with a cyclic pair; a failure here fails the queue.
First launch (2026-11-02 23:15 UTC): the cut worked (2,835,124 cells, 49,775
faces per side) but createPatch could not order the cyclic faces: the edge
distributions broke ties towards the parametric start, so rotated copies
of an edge with opposite parametrisation got mirror-asymmetric nodes (2 mm
at the far-field end cap). `size_driven`/`two_sided` are now symmetric
under swapping the ends. Checked on a coarsened test mesh: every node on
a wedge boundary has its 90° image within 1e-11 mm. Interior nodes in the
fin hoods and columns still differ between fins by up to 0.4 mm (same in
every earlier full-body Gmsh run; not on the cyclic faces).
Second and third launch: the pair had to be made after the stitch (a
cyclic is re-ordered after every topology change and the first Γ seam
broke it), and then a plain `cyclic` still failed: the stitch moved 18
seam-edge points by 45 µm and split one face on one side only (5 vertices
against 4), and a cyclic needs identical faces. The pair is therefore a
`cyclicAMI` (geometric overlap, the identity up to those faces).
**Result (2026-11-03): pass.** 2,835,124 cells (a quarter of 11.32 M),
9.7 s/it on 12 ranks, 2000 its in 5.3 h, 12 GB. AMI weights 1.000 on both
sides. Mean of the last 100 its: Cx 0.6293 (p 0.5402, v 0.0892), Mx −0.00218
(p −0.00204, v −0.00014), flat from it. 1000 (±0.00002). Against
`gm_arc_M1.6` (Cx 0.630, Mx −0.00204): ΔMx −0.00014, ΔCx −0.0007, inside the
band. Region split (`wall_breakdown.csv`, ×4): nose 0.179, cylinder 0.051,
fins 0.201, base 0.198; fin roll −0.00208, body −0.00009. The sector is the
Gmsh family's baseline from here on (4× cheaper; Cy, Cz, My, Mz are one
fin's and no longer a check).

### s14: far-field radius 0.6 → 1.2 m (s01, on the sector)
Case `gm_arc_M1.6_s14_rfar`: s13 with `rFar 1200`. The review's rule of
thumb is a radial extent of several body lengths; ours is 0.75 L. s00's
wave-path argument says the nose wave leaves at x ≈ 0.62 m and a reflection
could reach the body only behind the base, and the characteristic far field
passed 6 % of the amplitude. Full mesh 12.16 M (far 1.28 M), wedge ≈ 3.0 M.
Hypothesis: no change. Pass: same band as s13.
**Result (2026-11-03): inconclusive, Mx does not settle.** 3,048,172 cells,
10.7 s/it, 2000 its in 6.0 h. Cx 0.6290 (p 0.5398, v 0.0892): unchanged.
Mx is not steady: the 100-it means wander between −0.0003 and −0.0011 from
it. 1000 on (s13: −0.00218 ± 0.00002 over the same span), and within the
last 300 its the instantaneous value sweeps from 0.0000 to −0.0018 with a
period of a few tens of iterations. The oscillation is in the fin loading
(Cx steady to 0.0003; `wall_breakdown` at it. 2000: fins −0.00073, body
−0.00009). The only input change is `rFar`, but it also doubles the far
zone's circumferential count (that family runs through the whole far zone),
so the far side of every seam with the inner groups is finer too. Neither a
pass nor a measured change: a pseudo-time oscillation of the residual
quantity. Options: resume s14 for +1000 its to see whether it decays, or
hold `hFar`'s circumferential count at s13's and move only the radius.
Decision (user, 2026-11-03): let s15 and s16 finish, then resume s14 to
it. 3000 (`endTime 3000`, `run-simulation.sh --resume`; the resumed part
lands in `postProcessing/forces/2000`, so `coefficients.csv` then covers
its. 2001–3000 and the first 2000 are in the result commit 3d6825c).
**Result at it. 3000 (2026-11-04): still oscillating, mean about −0.0007.**
100-it means over its. 2000–3000: −0.00105, −0.00027, −0.00066, −0.00110,
−0.00025; instantaneous range −0.0016 … +0.0006. Cx 0.6289. The
extension did not help: the larger domain turns s13's steady −0.00218
into an oscillation around −0.0007. The wall split at it. 3000 shows
where: the flat concave side −0.0703 (s13 −0.0713) and the flat convex
side +0.0559 (s13 +0.0548), the LE/TE bevels unchanged to 0.0001. So the
fin's flat-surface loading, not the bevels, moves with the far field, by
about 1.5 % of each side, and does not settle. Whether that is the
boundary distance or the far zone's finer seams is open (both changed).
`results/gm_arc_M1.6_s14_rfar/coefficients.csv` holds all 3000 its.

### s15: wall growth 1.4 → 1.2
Case `gm_arc_M1.6_s15_layer12`: s14 with `layerRatio 1.2`. The review's
rule for y⁺ ≈ 1 meshes is a growth ≤ 1.2; our 13-cell stack grows at 1.4
(0.59 mm thick, then 1.2). With `layerRatio = growth` the stack is one 1.2
progression from 3 µm: ~10 more cells on every wall-normal edge. Full mesh
16.04 M (fins 8.95 vs 5.51 M), wedge ≈ 4.0 M. s11 left the bevel-normal
cells past the 0.6 mm stack as one of the remaining differences to
`finwake`.
Hypothesis: a change here means the wall-normal resolution past the stack
matters for the TE-bevel separation. Pass: unchanged from s14 means the
stack is converged.
**Result (2026-11-03): small change, inside the s14 noise.** 4,019,396
cells, 14.4 s/it, 2000 its in 8.1 h. Cx 0.6272 (p 0.5379, v 0.0893; base
0.1962 vs 0.1972), Mx −0.00171 (p −0.00156, v −0.00014), 100-it means
−0.0016 … −0.0019 from it. 750, instantaneous range −0.0026 … −0.0009
(noisier than s13's ±0.00002, quieter than s14). Fin roll −0.00192. The TE
map is s13's: both bevels separate ~0.5 mm past the shoulder, convex
Cf_x −0.6 … −1.0·10⁻³. The finer wall-normal stack changes neither the
separation nor the sign; it moves Cx by −0.002 and Mx by about +0.0005
against s13, less than s14's oscillation. The stack is converged for this
question.

### s16: Spalart-Allmaras
Case `gm_arc_M1.6_s16_sa`: s15 with `RASModel SpalartAllmaras`, `0/nuTilda`
(freestream 3 ν∞ = 1.556e-4 m²/s per Spalart & Rumsey 2007, 0 at the wall,
`k`/`omega` removed), `div(phi,nuTilda)` and `grad(nuTilda)` as for k/ω,
relaxation 0.5. `run-simulation.sh` now derives the required fields from
the RAS model. SST's shear-stress limiter separates earlier under an adverse
pressure gradient than SA; the roll sign is decided by whether the convex
TE bevel separates within 1 mm of the shoulder (s07).
Hypothesis: SA keeps the convex bevel attached and Mx moves towards
`finwake`'s +0.0086. Report Mx against +0.0094 and the TE map
(`results/<case>/te_map.txt`, Cf_x sign on both bevels). A pass is not
proof that SA is right; the comparison is the result.
**Result (2026-11-04): fail. SA separates both bevels too and raises the
base drag.** 4,019,396 cells (s15's mesh), 2000 its in 7.8 h. Mx −0.00040
(p −0.00026, v −0.00014), 100-it means −0.0004 … −0.0006 from it. 1000,
instantaneous range −0.0014 … +0.0003; fin roll −0.00071. The convex TE
bevel still separates: Cf_x −0.8 … −1.4·10⁻³ over the last 2.5 mm, SA only
moves the separation ~1 mm aft (reattached-looking +0.07 … +0.17·10⁻³ at
3.75 mm before the TE where SST has −0.8). Both sides stay symmetric, so
the roll stays a small residual of the wrong sign. The axial force is
worse: Cx 0.6711 (p 0.5718, v 0.0993), base C_Ab 0.229 against SST's
0.196 and the MDAC target 0.150 (base Cp −0.247 at r = 25 mm vs −0.206),
cylinder friction 0.0573 vs 0.0511, viscous Cx +11 %. Turbulence model
is not what separates `finwake` from the Gmsh family; the finwake convex
bevel stays attached for a reason SA does not reproduce either.

**s16 extension (requested 2026-12-14): does the SA run converge?** At it.
2000 the roll's 200-it means had levelled (−0.0006, −0.0006, −0.0004,
−0.0005 from it. 1200) but the instantaneous range was still −0.0014 …
+0.0003, and Cx was still rising: 0.6600, 0.6643, 0.6677, 0.6705 over the
same four blocks, +0.003 to +0.004 per 200 its. `endTime` 2000 → 5000 and
`purgeWrite` 0 → 2, `run-simulation.sh --resume` (the resumed part lands in
`postProcessing/forces/2000`); about 12 h at 14 s/it. Converged means: Cx
200-it means within ±0.001 over the last 1000 its and the Mx range inside
±0.0003. Otherwise SA has a limit cycle on this mesh like s14 and s21.
*pending*

### s17–s23: second sector queue, prepared 2026-11-06 (not started)
All clone `gm_arc_M1.6_s13_sector` (one change each, `endTime 2000`), to run
back to back with `scripts/run_queue.sh` in the order below (cheapest and
most informative first, the 31 M-cell full mesh last). Times assume 3.3 s/it
per million sector cells on 12 ranks. Pass bands are s13's unless stated.

### s17: Reynolds number of the MDAC tunnel
Case `gm_arc_M1.6_s17_re`: `pInf` 28536.7 → 79278.6 Pa, so Re_D 0.84e6 →
2.33e6 (MDAC 7.0e6/ft × 4 in); `omegaInf` follows (595460). Same mesh, so
y⁺ rises ×2.8 (wall average ~1.3, nose-tip maximum ~20): to be read from
`yPlus` before trusting wall-sensitive numbers; a 1 µm first cell is the
follow-up if the roll moves. September's Re test (snappy, bevel attached)
moved the roll < 2 %; on the Gmsh mesh the bevel separation decides the
sign, and the bevel sits inside the body's boundary layer, whose thickness
the Reynolds number sets. 2.84 M cells, ~5.5 h.
Hypothesis: if the separation is Re-sensitive, the roll moves by more than
0.0005; if not, Re is cleared for the whole comparison.
**Result (2026-11-10): Re-sensitive, the wrong way.** 2000 its, 5.5 h, Mx
−0.00410 (p −0.00399, v −0.00011), steady from it. 1000 (±0.00001): the
wrong-sign roll doubles against s13's −0.00218. Cx 0.6239 (p 0.5509,
v 0.0730): friction down 18 % as Re demands, base C_Ab 0.206 up from 0.198.
Fin split: concave flat −0.0733 (s13 −0.0713), convex flat +0.0549 (same),
concave TE −0.0399 (−0.0382), convex TE +0.0422 (+0.0402), LE ±0.001. The
convex TE bevel still separates (Cf_x −0.3 … −0.7·10⁻³ over the last 4 mm,
weaker than at low Re but the same sign). So on this mesh the roll moves
by 0.002 between the two tunnels' Reynolds numbers, away from the report:
Re is not cleared, and the MDAC comparison should use s17's conditions.
y⁺ not yet read (wall average expected ~1.3).

### s18: far-field radius alone
Case `gm_arc_M1.6_s18_rfarclean`: `rFar 1200` with `hFar 120` (scaled with
the radius, so the far zone's circumferential count stays at s13's: far
zone 0.448 M vs 0.434 M full-mesh cells, only the radial ramp grows). s14
changed both the radius and the far seams' cell size and oscillated. 2.83 M
cells, ~5.5 h.
Hypothesis: s13's steady −0.00218 returns if s14's oscillation came from
the finer far seams; it oscillates if the boundary distance itself matters.
**Result (2026-11-10): steady, −0.00181.** 2,838,166 cells, 2000 its,
5.4 h. Mx −0.00181 (p −0.00168, v −0.00013), flat from it. 1000 (±0.00002);
Cx 0.6292, base 0.198, all unchanged. So s14's oscillation came from the far
zone's finer seams (the far side of every P seam was no longer the coarse
side), not from the boundary distance. The radius alone moves Mx by +0.0004:
both flat fin sides lose ~2 % (concave −0.0698 vs −0.0713, convex +0.0537 vs
+0.0548), bevels unchanged. Within the s13 band for Cx, at its edge for Mx;
`rFar 1200` with `hFar` scaled is the safer far field from here on, and s14
is superseded.

### s22: Ma 2.5 on the sector
Case `gm_arc_M1.6_s22_M2p5`: `create_case.py --Mach 2.5` (UInf 850.66 m/s,
kInf/omegaInf recomputed). Report fin-only roll at Ma 2.5 (CX5C04)
C_ℓ −0.0056, i.e. Mx +0.0056; the report's roll magnitude has a minimum at
Ma 1.6, so a second Mach point tests whether the sign problem is a Ma 1.6
feature. Same mesh, ~5.5 h.
Hypothesis: the Gmsh family keeps the wrong sign at Ma 2.5 too (the TE
bevel separation is set by the base expansion, which is Mach-weak), or
flips, which would make Ma 1.6 the special case the report also shows.
**Result (2026-11-10): right sign, inside the band.** 2000 its, 5.5 h, Mx
**+0.01204** (p +0.01204, v −0.00001), steady from it. 1000 (±0.00001).
Report fin-only at Ma 2.5: CX5C04 −0.0056 (φ 0), CX5C05 −0.0113 (22.5),
CX5C06 −0.0171 (45), i.e. Mx +0.0056 … +0.0171: s22 sits in the middle.
Axial: Cx 0.4669 (p 0.3978, v 0.0691) against MDAC C_A 0.459 (C_Af 0.374,
C_Ab 0.085); ours C_Af 0.327, C_Ab 0.140, so the total matches to 2 % and
the base is again too high (base Cp −0.146 at r = 25 mm). Fin split: the LE
bevels shrink to ±0.082 (±0.12 at Ma 1.6), the flat sides nearly cancel
(concave −0.0085, convex +0.0188), the TE bevels cancel (−0.0184/+0.0192);
the roll comes from the flat convex side. The TE map shows both bevels
reattaching 2–4 mm before the TE at r < 65 mm (Cf_x +0.4 … +1.7·10⁻³),
unlike Ma 1.6 where both stay separated to the edge.
So the Gmsh sector gets the roll right at Ma 2.5 and wrong at Ma 1.6. The
review (Sharma & Kumar, Table IV) lists CFD roll reversals at Ma 1.4–1.9
for refs 1, 19, 20, 21 where the tests show ~1.0: our Ma 1.6 sign error
looks like that known CFD shift of the reversal Mach number, not a mesh
defect. Next: locate the CFD crossover (Ma 1.9, 2.2 on the sector).

### s23: Ma 3.0 on the sector
Case `gm_arc_M1.6_s23_M3p0`: `--Mach 3.0` (UInf 1020.79 m/s). Report
fin-only at Ma 3.0: C_ℓ −0.0192, Mx +0.0192, the largest fin-only value in
the dataset. Same mesh, ~5.5 h.
Hypothesis: as s22; a large positive target makes a sign error unmistakable.
**Result (2026-11-11): right sign, 23 % low.** 2000 its, 5.4 h, Mx
**+0.01487** (p +0.01486), steady from it. 1000 (±0.00001). Report fin-only
at Ma 3.0: CX5C04 −0.0192 (φ 0), CX5C05 −0.0253, CX5C06 −0.0243, i.e. Mx
+0.0192 … +0.0253: ours is 77 % of the φ = 0 value, just below the band.
Axial: Cx 0.4060 against MDAC C_A 0.403 (C_Af 0.343, C_Ab 0.060); ours
C_Af 0.293, C_Ab 0.113: total within 1 %, base again ~0.05 too high and the
forebody correspondingly low. Fin split: LE ±0.070, flat −0.0062/+0.0207,
TE −0.0141/+0.0147; both TE bevels reattached from 2.25 mm before the TE.
Mach trend of the Gmsh sector (fin-only report in brackets): Ma 1.6
−0.0022 (+0.0094), Ma 2.5 +0.0120 (+0.0056 … +0.0171), Ma 3.0 +0.0149
(+0.0192 … +0.0253). The CFD crossover lies between 1.6 and 2.5; the
report's fin-only roll is positive (our sign) from Ma 0.8 up. Reference
runs at Ma 1.9 and 2.2 would locate it.

### s19–s21: uniform refinement ladder on the sector
`gmshParams` `coarsen` (new): every size cap is multiplied by it, the 3 µm
wall stacks and the seam/LE end conditions stay, so the ladder refines
everything off the wall uniformly. Ratio 1.25 per step:
- s19 `gm_arc_M1.6_s19_k125`: coarsen 1.25, 7.91 M full → 1.98 M cells, ~4 h
- s13: coarsen 1.0, 11.32 M → 2.84 M (done)
- s20 `gm_arc_M1.6_s20_k080`: coarsen 0.8, 18.53 M → 4.63 M, ~8.5 h
- s21 `gm_arc_M1.6_s21_k063`: coarsen 0.63, 31.44 M → 7.86 M, ~14.5 h; the
  31 M full mesh goes through Gmsh, gmshToFoam and subsetMesh before the
  cut (s15's 16 M did), so this one runs last.
Hypothesis: the Gmsh family's −0.0022 is grid-converged (Richardson over
four points), or it drifts towards the finwake value with refinement,
which would make the gap a resolution question after all.
**Result (2026-11-11): not grid-converged; the off-wall boundary layer is
the weak point.** s20 (coarsen 0.8) did not mesh: `stitchMesh` aborted in
`polyTopoChange::compactAndReorder` on `seam_far_20` (a far end-cap disk,
309 master faces against 5300 slave; the other 11 seams stitched), the
stitcher's known fragility rather than a layout error; s19 and s21 ran.

| coarsen | sector cells | s/it | Cx | Cx_p | Cx_v | cylinder Cx | Mx (last 100) | last-300 Mx range |
|---|---|---|---|---|---|---|---|---|
| 1.25 (s19) | 1.98 M | 6.4 | 0.6162 | 0.5365 | 0.0797 | 0.0441 | −0.00040 | ±0.00002 |
| 1.0 (s13) | 2.84 M | 9.7 | 0.6293 | 0.5402 | 0.0892 | 0.0508 | −0.00218 | ±0.00002 |
| 0.63 (s21) | 7.88 M | 39.7 | 0.6468 | 0.5411 | 0.1058 | 0.0626 | −0.00199 | −0.0036 … −0.0008 |

The pressure force is converged (0.5365/0.5402/0.5411), the viscous force
is not: +12 % then +19 % per step, almost all on the cylinder (0.044 →
0.051 → 0.063) and the fins' flat sides (concave −0.069/−0.071/−0.077).
The 3 µm stack ends at 0.59 mm and the axial/outer-BL cap `hWall 2.0`
(scaled by coarsen) leaves ~6 cells across the 12 mm body boundary layer
at coarsen 1; the fin root sits inside that layer. Mx is non-monotonic
(−0.0004 / −0.0022 / −0.0020) and the fine run oscillates (±0.0014),
so no Richardson estimate is possible; the roll at Ma 1.6 is a residual
of terms that each move by 0.002–0.008 with the off-wall resolution.
Conclusion: the next mesh lever is the wall-normal distribution beyond
the stack (a 1.2 growth continued to ~1 mm, or `hWall` 1.0 and the fins'
`hFinSpan` lower), tested on the sector before any further physics step.

### s24–s26: Mach sweep on the sector (2026-11-11)
User's request after s22/s23: more Mach numbers to compare with the report.
Convention as s22/s23: `create_case.py --Mach` with p∞ and T∞ fixed, so Re_D
scales with Mach (0.84e6 × Ma/1.6); `purgeWrite 2` (disk). Targets are the
MDAC fin-only series CX5C04/05/06 at φ = 0/22.5/45, in our sign (Mx = −C_ℓ).
- s24 `gm_arc_M1.6_s24_M1p9`: Ma 1.9 from s13. No fin-only data at 1.9
  (LaRC total CT9S08 +0.0136); locates the CFD crossover with s25.
- s25 `gm_arc_M1.6_s25_M2p2`: Ma 2.2 from s13. Same purpose.
- s26 `gm_arc_M1.6_s26_M1p2`: Ma 1.2 from **s18** (rFar 1.2 m, hFar 120):
  at Ma 1.2 the nose wave meets a 0.6 m boundary at x ≈ 0.4 m and its
  reflection would reach the fins (Mach angle 56°); with 1.2 m it returns
  behind the base. Fin-only targets Mx +0.0250 / +0.0266 / +0.0218,
  totals +0.0305 / +0.0440 / +0.0292; MDAC C_A at 1.2 from the A-charts.
  The 21° sharp nose has a detached shock below Ma ≈ 1.25, so a subsonic
  pocket sits ahead of the tip.
Hypothesis: Mx crosses zero between 1.6 and 2.5 (s24/s25 bracket it) and is
large and positive at 1.2 if the CFD reversal is a shift rather than a
sign error over the whole supersonic range.
**Result (2026-11-12): the crossover is at Ma ≈ 2.05, and Ma 1.2 is small.**
2000 its each (5.9 / 6.5 / 7.2 h). The whole sector sweep, our sign, mean of
the last 100 its, report fin-only CX5C04/05/06 at φ 0 / 22.5 / 45 in
brackets:

| Ma | Mx | steady? | Cx | C_Ab | fin LE / flat / TE (concave, convex) | report fin-only |
|---|---|---|---|---|---|---|
| 1.2 (s26) | +0.0020 | no: −0.0021 … +0.0067, means +0.0020 … +0.0037 | 0.672 | 0.219 | +0.106/−0.090, −0.275/+0.260, −0.051/+0.054 | [+0.0250 / +0.0266 / +0.0218] |
| 1.6 (s13) | −0.0022 | yes | 0.629 | 0.198 | +0.124/−0.112, −0.071/+0.055, −0.038/+0.040 | [+0.0094 / +0.0057 / +0.0130] |
| 1.9 (s24) | −0.0060 | yes | 0.579 | 0.176 | +0.122/−0.113, −0.017/−0.000, −0.029/+0.031 | [—] |
| 2.2 (s25) | +0.0044 | yes | 0.512 | 0.154 | +0.099/−0.095, −0.008/+0.008, −0.022/+0.023 | [—] |
| 2.5 (s22) | +0.0120 | yes | 0.467 | 0.140 | +0.083/−0.082, −0.008/+0.019, −0.018/+0.019 | [+0.0056 / +0.0113 / +0.0171] |
| 3.0 (s23) | +0.0149 | yes | 0.406 | 0.113 | +0.070/−0.070, −0.006/+0.021, −0.014/+0.015 | [+0.0192 / +0.0253 / +0.0243] |

- The CFD curve has a negative dip from Ma 1.6 to 1.9 (minimum −0.0060 at
  1.9) and crosses zero between 1.9 and 2.2 (≈ 2.05 by interpolation); the
  report's fin-only roll is positive throughout, with its own magnitude
  minimum at 1.6–2.5. So the CFD "reversal" sits about 1 Mach above the
  tests, as in the review's refs 19–21.
- Ma 1.2: Cx 0.672 with base 0.219; the flat sides carry ±0.27 each and
  cancel to −0.015, the LE bevels +0.017, TE +0.003; the sum +0.002 against
  +0.025 measured, and the signal wanders by ±0.004 (both TE bevels fully
  separated, Cf_x −0.8 … −2.3·10⁻³; detached nose shock). Not converged
  enough to call a value; a longer run or a smaller pseudo-CFL would be
  needed before using it.
- Through the sweep the LE bevel pair shrinks monotonically (+0.124 →
  +0.070) and cancels better; the flat-side net turns from −0.016 (1.6)
  through −0.017 (1.9) to 0 (2.2) and +0.011 (2.5), which is the sign
  change; the TE bevels reattach from Ma 2.2 up (Cf_x > 0 at 3.75 mm).
- Base drag is too high at every Mach (0.219/0.198/0.176/0.154/0.140/0.113
  against MDAC 0.150 at 1.6, 0.085 at 2.5, 0.060 at 3.0); the totals match
  MDAC within 2 % at 1.6, 2.5, 3.0.
`results/gm_arc_M1.6_s2[4-6]_*/`.

### s27–s29 and the s26 extension, queued 2026-11-14
- s27 `gm_arc_M1.6_s27_growth11`: s13 with `growth 1.1` (the growth beyond
  every stack and end condition; the 3 µm/1.4 stack itself unchanged). The
  ladder (s19–s21) left the viscous force unconverged with the cells beyond
  the 0.6 mm stack as the suspect; `hWall 1.0` was the alternative (22.8 M
  full, 5.7 M sector) and growth 1.1 is the targeted one: 17.7 M full →
  4.4 M sector, ~8 h. Pass: Cx_v and cylinder Cx within 3 % of s13 means
  the off-stack cells were not it; a move of Mx by > 0.002 reopens the mesh.
- s28 `gm_arc_M1.6_s28_M2p5_re`, s29 `gm_arc_M1.6_s29_M3p0_re`: s22 / s23
  with p∞ set for Re_D 2.33e6 (50,740 / 42,282 Pa; MDAC 7.0e6/ft at every
  Mach), omegaInf recomputed. With s17 (Ma 1.6) this is the Re-matched
  curve against the fin-only data; the sweep so far let Re_D drift with
  Mach (1.31e6 at 2.5, 1.58e6 at 3.0). ~5.5 h each.
- s26 extension: `endTime 4000`, `run-simulation.sh --resume` after the
  queue (the resumed part lands in `postProcessing/forces/2000`); the Ma
  1.2 roll wandered by ±0.004 over the last 300 of 2000 its.
All with `purgeWrite 2`. Server disk was at 90 % (38 GB free); pruning the
old processor snapshots is left to the user (the agent's delete was blocked).
**s27 result (2026-11-15): the off-stack growth is cleared.** 4,433,042
cells, 2000 its in 8.9 h. Cx 0.6236 (p 0.5335, v 0.0901), Mx −0.00188
(steady). Against s13: Cx_v +1 % (cylinder 0.0511 vs 0.0508, fins 0.0267
vs 0.0260), so the cells beyond the stack are not what moved the viscous
force in the ladder; that leaves the wall-parallel spacing (axial `hWall`,
circumferential `nTheta`), which coarsen also scaled. The base fell 0.198 →
0.192 and Mx rose by +0.0003; both small. Fin split unchanged to 0.0005.
**s28 result (2026-11-15): Re is negligible at Ma 2.5.** Mx +0.01224
against s22's +0.01204 (steady, ±0.0001); Cx 0.4626 (p 0.4007, v 0.0619:
friction −10 % as Re demands), base 0.143. So the Re sensitivity found at
Ma 1.6 (s17, −0.0022 → −0.0041) is confined to the separated-bevel regime.
**s29 result (2026-11-15): Re is negligible at Ma 3.0 too.** Mx +0.01488
against s23's +0.01487 (steady); Cx 0.4034 (p 0.3472, v 0.0562).
**s26 extension (2026-11-15): Ma 1.2 settles at about +0.0022.** Its.
2000–4000 from raw `postProcessing/forces/2000/moment.dat` on the server
(`post_process.py` reads only `forces/0`, so `results/` still holds the
2000-it file): 100-it means +0.0021 … +0.0027 over the last 1000 its,
instantaneous +0.0005 … +0.0034 over the last 300, Cx ≈ 0.675. Against
+0.025 measured: an order of magnitude low, no longer a convergence question.

### s30–s33: edge shape and fin-passage resolution on the sector, queued 2026-11-15
Prompted by the review's "the edge shape has a significant effect on the
roll moment" and the s12 result read the same day (rounded LE apex r =
0.16 mm: Mx −0.0021 → −0.0067 on the full body). All from s13 unless stated,
`purgeWrite 2`, run after the s29 solve and the s26 extension finish.
- s30 `gm_arc_M1.6_s30_leround`: `finLERadius 0.16`, `hLERound 0.07` (the
  report's LE apex; TE apex still sharp, its base-rim layout is pending).
  12.52 M full → 3.13 M sector, ~6.5 h. Expect −0.0067 if the sector
  reproduces s12.
- s31 `gm_arc_M1.6_s31_M2p5_leround`: s22 (Ma 2.5) with the same LE round.
  Decides whether the Ma 2.5 pass (+0.0120 in +0.0056 … +0.0171) survives
  the report's real edge.
- s32 `gm_arc_M1.6_s32_finspan12`: `hFinSpan 1.2` (cells inside the 6 mm
  wrap: span, thickness, tip cap; the review's "fin tips and fin-body
  juncture"). 11.70 M full → 2.92 M sector, ~6 h.
- s33 `gm_arc_M1.6_s33_slab15`: `hSlabOuter 1.5` (the fin passage outside
  the wraps, where the LE shocks cross and reflect on the neighbouring fin,
  the review's Fig. 8–9). 23.58 M full → 5.89 M sector, ~10 h.
**Result (2026-11-17, read 2026-11-19): no step fixes the sign; s33 exposes
the body boundary layer.** 2000 its each, all steady; last-100 means:

| step | cells | Cx (p / v) | Mx | reference |
|---|---|---|---|---|
| s30 LE round, Ma 1.6 | 3.14 M | 0.6301 (0.5407 / 0.0894) | −0.00221 | s13 −0.00218 |
| s31 LE round, Ma 2.5 | 3.14 M | 0.4730 (0.4057 / 0.0673) | +0.01152 | s22 +0.01204 |
| s32 `hFinSpan 1.2` | 2.93 M | 0.6300 (0.5400 / 0.0899) | −0.00263 | s13 −0.00218 |
| s33 `hSlabOuter 1.5` | 5.90 M | 0.6492 (0.5410 / 0.1082) | −0.00337 | s13 −0.00218 |

- s30 does not reproduce s12 (full body, −0.0067): the sector's LE bevel
  pair is +0.1136 / −0.1009, net +0.0127 (sharp s13 +0.0124; s12 +0.0099).
  Unexplained; s12's mesh predates the sector layout.
- s31: the Ma 2.5 pass survives the report's LE apex (−4 %).
- s33 changed more than the passage: `hSlabOuter` also caps a radial edge
  family shared by the nose, body and fin zones (log.gmsh: nose 0.97 → 2.24 M,
  body 2.84 → 5.94 M full-mesh cells). Friction rose on the whole body:
  nose 0.0124 → 0.0153, cylinder 0.0508 → 0.0651, fins 0.0260 → 0.0278,
  the same jump as s21 (0.0147 / 0.0626 / 0.0286).
- Cf_x along the body (wallSample at it. 2000, binned in x, by q∞; no solve):
  turbulent from the first 5 mm in s13, s16 (SA), s17, s21 and s33 (5.5·10⁻³
  at x = 2.5 mm against 6.4 turbulent / 4.0 laminar flat plate), so there is
  no laminar run and the body matches the LaRC trip (24 mm at our scale).
  From x ≈ 30 mm s13 falls 20–25 % below s21/s33 and the turbulent estimate
  (x = 325 mm: 1.65 / 2.07 / 2.17 against 2.41·10⁻³): the baseline's body
  boundary layer is under-resolved radially beyond the stack. The fins were
  not binned.
So s33 is the better-resolved mesh and the baseline from here on (Cx 0.649
against MDAC 0.640); the roll moves further the wrong way with it.

### s34: MDAC freestream at Ma 1.6 on the s33 mesh (approved 2026-11-19)
Case `gm_arc_M1.6_s34_mdac`: `create_case.py --template gm_arc_M1.6_s33_slab15`,
then `freestreamProperties` only. T∞ 193.79 K (MDAC Tt 67.75 °F, report
Table 3, PDF p.46; was 288.15 K) and p∞ 46,764.6 Pa: the MDAC static
pressure 36,822.5 Pa (Pt 22.7 psia) × 101.6/80, because the report's model is
D = 4 in and ours 80 mm. Re_D 2.32e6 (MDAC 7.0e6/ft × 4 in; the unscaled
static pressure gives 6.97e6/ft, so the table is self-consistent). UInf
446.47 m/s, kInf 7.475, omegaInf 486,079 (I and muRatio held). One change
from s33: the freestream state. s17 raised p∞ alone at 288 K on the s13
mesh (−0.0022 → −0.0041). Same 5.90 M mesh, ~12 h.
Hypothesis: as s17, the wrong-sign roll grows with Re on the better-resolved
mesh too (about −0.005); T∞ matters only through the Sutherland law's shape
under an adiabatic wall, so a result within 0.0005 of an s33-plus-Re scaling
clears temperature. Average y⁺ rises to about 1 (3 µm first cell kept).
**Result (2026-11-19): wrong sign, larger; Cx on MDAC.** 5,899,870 cells,
2000 its in 11.9 h, steady from it. 1000. Mx **−0.00545** (last 300:
−0.0055 … −0.0054) against s33's −0.00337: the Re shift (−0.0021) equals
s13 → s17 (−0.0019), so it carries over to the better mesh and T∞ adds
nothing visible. Cx 0.6406 (p 0.5510, v 0.0896) against MDAC C_A 0.640;
base 0.205 (MDAC 0.150), friction: nose 0.0124, cylinder 0.0548, fins
0.0225. Fin split against s33: concave flat −0.0759 (−0.0743), concave TE
−0.0411 (−0.0390), convex TE +0.0431 (+0.0407), LE pair and convex flat
within 0.0013: as in s17, the change sits on the concave side and the TE
bevels.

### s35–s36: MDAC freestream at Ma 2.5 and 3.0 on the s33 mesh (approved 2026-11-19)
The Ma 2.5 pass and the Ma 3.0 value (s22/s23, s28/s29) were obtained on the
s13 mesh, whose body boundary layer is under-resolved (s33); at Ma 1.6 the
s33 mesh moved Mx by −0.0011. Both from s34, changing Mach and with it the
MDAC state from Table 3 (PDF p.46), static pressure × 101.6/80 as in s34:
- s35 `gm_arc_M1.6_s35_M2p5_mdac`: Ma 2.5, Tt 61.9 °F, Pt 32.35 psia →
  T∞ 128.78 K, p∞ 16,579.0 Pa, UInf 568.68 m/s, Re_D 2.29e6.
- s36 `gm_arc_M1.6_s36_M3p0_mdac`: Ma 3.0, Tt 57 °F, Pt 41.5 psia →
  T∞ 102.51 K, p∞ 9,892.8 Pa, UInf 608.85 m/s, Re_D 2.30e6.
kInf/omegaInf recomputed (I, muRatio held). T∞ near 100 K is the tunnel's
real static temperature; Sutherland's law is at the low end of its range
there. Same 5.90 M mesh, ~10–12 h each, queued behind s34.
Hypothesis: the roll stays within 0.001 of s28 (+0.0122) and s29 (+0.0149),
since Re and the LE apex were negligible at these Mach numbers; a larger
move means the high-Mach agreement was a property of the coarser mesh.
**Result (2026-11-20): the high-Mach roll holds on the better mesh.** 2000
its each (12.2 / 13.0 h), steady.

| | Mx | earlier (s13 mesh, ours / MDAC Re) | MDAC fin-only φ 0 / 22.5 / 45 | Cx (p / v) | MDAC C_A | base |
|---|---|---|---|---|---|---|
| s34, Ma 1.6 | −0.00545 | −0.00218 / −0.00410 | +0.0094 / +0.0057 / +0.0130 | 0.6406 (0.5510 / 0.0896) | 0.640 | 0.205 |
| s35, Ma 2.5 | +0.01192 | +0.01204 / +0.01224 | +0.0056 / +0.0113 / +0.0171 | 0.4784 (0.4013 / 0.0771) | 0.459 | 0.142 |
| s36, Ma 3.0 | +0.01469 | +0.01487 / +0.01488 | +0.0192 / +0.0253 / +0.0243 | 0.4177 (0.3468 / 0.0709) | 0.403 | 0.114 |

Roll: Ma 2.5 inside the band, Ma 3.0 at 77 % of φ = 0, both within 0.0003
of the s13-mesh values; the fin split is unchanged to 0.0003. So the
mesh/Re sensitivity of the roll is confined to Ma 1.6, where both TE bevels
stay separated. Axial: with the resolved body layer the friction is higher
(cylinder 0.0451 / 0.0403 against s28/s29's 0.0343 / 0.0303) and Cx now
sits 4 % above MDAC at Ma 2.5 and 3.0 (was within 2 %), on MDAC at 1.6; the
base stays ~0.055 above MDAC at every Mach, so the earlier 2 % agreement
came from a low forebody friction offsetting the high base.

### s37: inviscid (Euler) at Ma 1.6 on the s33 mesh (approved 2026-11-20)
The review (Sharma & Kumar, Table IV) lists the CFD roll reversal at Ma
1.4–1.9 for every viscous computation ([1], [19], [20], [21]; [21] is our
setup: density-based, AUSM, second order, Sutherland) and at ~1, where the
tests have it, only for the inviscid one ([26]). Our Ma 1.6 sign follows
whether the TE bevels separate (s07, s16, s17).
Case `gm_arc_M1.6_s37_euler` from s34, HiSA's inviscid recipe (its
agard445 example; `createFields.H` switches on max(mu) = 0): Sutherland
`As 0` (so mu = 0; the first attempt, `transport const` with `mu 0`, failed
at startup on 2026-11-20 because const transport is not built with janaf
thermo), `simulationType laminar`, wall `U` `slip`. The `yPlus` function
object is removed (it divides by nu = 0; second failed start, 2026-11-22). Mesh, schemes
and freestream as s34; `0/k`, `omega`, `nut`, `alphat` stay but are unused.
Hypothesis: without the boundary layer the bevels cannot separate the same
way and Mx turns positive, towards +0.0094; then the sign error is in the
viscous separation. A negative Mx puts it in the wave pattern itself
(geometry, edges, fin passage). Risks: the 3 µm wall cells are needless
and stiff for Euler; the inviscid base flow is set by numerical viscosity,
so C_Ab is not comparable and the run may not settle; `te_map` is
meaningless without wall shear.
**Result (2026-11-22): hypothesis rejected. Inviscid Mx is −0.0154, three
times further the wrong way.** 5,899,870 cells, 2000 its in 8.8 h; Mx flat
from it. 400 (last 300: −0.0154 … −0.0152), Cx 0.605 wandering 0.591 … 0.624
(the inviscid base, C_Ab 0.244). `wall_breakdown.py` failed on the uniform
zero `wallShearStress` sample and was rerun by hand with zero shear.

| fin Mx | LE pair | flat pair | TE pair | sum |
|---|---|---|---|---|
| s37 Euler | +0.1285 − 0.1183 = +0.0102 | −0.0808 + 0.0540 = −0.0268 | −0.0572 + 0.0584 = +0.0012 | −0.0154 |
| s34 viscous | +0.1252 − 0.1119 = +0.0133 | −0.0759 + 0.0552 = −0.0207 | −0.0411 + 0.0431 = +0.0020 | −0.0055 |

- With slip walls the TE bevels carry the full expansion (±0.058 against
  ±0.042) and still cancel, so the bevel separation is not what sets the
  sign: attached or separated, the TE pair nets +0.001 … +0.002.
- The negative roll is the flat sides' net (−0.027 inviscid, −0.021
  viscous), mainly 30–60 % chord in both and also 90–110 mm in the Euler run;
  the LE pair is positive in both.
- Viscosity moves Mx by +0.010 towards the tests; it is not the source of
  the wrong sign. The review's inviscid result ([26], reversal near Ma 1) is
  not reproduced here.
So at Ma 1.6 the wrong sign is in the inviscid wave pattern on the flat fin
sides (geometry, edges, fin passage), and turbulence-model tuning (SST a1,
EBRSM) is not expected to fix it.

### s38: fin shape, Gmsh against OpenSCAD against the snappy surface (no solve, 2026-11-23)
After s37 the question was whether the two mesh families (finwake +0.0086,
Gmsh −0.002 … −0.005) compute the same fin. Compared, for the fin at +Y:
`arc_M1.6_finwake/constant/triSurface/stabilizers.stl` (the OpenSCAD
geometry finwake was meshed from), the `stabilizers` wall vertices of
`gm_arc_M1.6_s34_mdac` (wallSample), and finwake's snapped `stabilizers`
patch (`surfaceMeshExtract -constant`).
**Result: the same shape in all three.**
- Gmsh wall vertices to the OpenSCAD surface: mean 0.0002 mm, max 0.0023 mm
  (27,543 vertices); arc angle, bow direction, bevels and root agree.
- finwake's snapped vertices to the OpenSCAD surface: 0 to 0.06 mm for
  r > 45 mm; up to 0.49 mm only in a strip at the root (r < 40.3 mm), where
  body-surface faces at the junction belong to the `stabilizers` patch.
- LE apex at x = 660.000 and TE at 800.000 at every span station in both
  meshes: snappy did not round or shorten the edges.
So the family split is not geometry. With s19/s13/s33/s37 the Gmsh results
order as coarser −0.0004, baseline −0.0022, finer −0.0034, inviscid
−0.0154: less numerical or physical dissipation gives a more negative
roll, which makes finwake's +0.0086 look like an under-resolved result
rather than the converged one (not shown directly).

### s39: comparison with Paek et al. 1999 and the JPL test (no solve, 2026-11-23)
`literature/Roll_Moment_WAF.pdf` (J. Spacecraft and Rockets 36:53): Euler
on the TTCP body (fin passage, 108×33×57 + 2×65×9×11 cells) against a JPL
wind-tunnel test (1 cal = 1.524 cm, no trips; their ref. 11, Dahlke TR
RD-77-4). Digitized by the user: `literature/Koreans_Fig5.csv` (roll vs
Mach: JPL, Edge's laminar Navier-Stokes, Paek), `Koreans_Fig11.csv`
(sectional roll along the span; the M 1.5 series stops at 0.80 of the
radius), `Koreans_Fig12.csv` (along the chord). Their sign is positive nose
to tail, i.e. our Mx. `scripts/plot_paek_comparison.py` →
`reports/figures/paek_comparison{,_ru}.png`.
**Result: our CFD reproduces Paek's computation, and the JPL test has our
sign at Ma 1.6.**

| Ma | JPL | Paek Euler | ours Euler | ours SST (s13 mesh / s33 mesh) |
|---|---|---|---|---|
| 1.6 | −0.0108 | −0.0164 | −0.0154 (s37) | −0.0022 / −0.0055 |
| 2.5 | — | +0.0144 | — | +0.0120 / +0.0119 |
| 3.0 | +0.0200 (3.05) | +0.0163 | — | +0.0149 / +0.0147 |
| crossover | ≈ 1.8 | 1.8 | — | 2.05 |

- Euler against Euler at Ma 1.6: −0.0154 against −0.0164 (6 %).
- Chordwise distribution (Fig. 12 against `wall_breakdown` in 10 mm bins,
  as d Mx / d(x/c)): at Ma 2.5 the SST curve follows Paek's (+0.07 … +0.09
  over the front 20 %, zero near mid-chord, −0.04 aft); at Ma 1.6 against
  their 1.5 both show + at the LE, −0.15 … −0.2 at 0.3–0.45, a positive bump
  near mid-chord (ours at 0.54, theirs 0.48: the Mach angle), − at 0.7 and
  back to zero at the TE. The matching shapes also confirm the sign
  convention and the fin's handedness.
- So the negative roll at Ma 1.6 is what this geometry gives; it is "wrong"
  only against the MDAC series (and AEDC/LaRC), not against JPL. The tests
  disagree: crossover ≈ 1.0 (AEDC), ≈ 1.8 (JPL), none above 0.8 (MDAC).
  Viscosity moves our crossover from Paek's 1.8 to 2.05 and the Ma 1.6
  value from −0.015 towards the JPL −0.011.

### s40–s44: Euler Mach sweep on the s33 mesh (approved 2026-11-23)
After s39: Paek's Euler curve covers Ma 1.2–3.0 and our Euler has one point
(s37, Ma 1.6, within 6 %). The SST sweep disagrees with JPL and Paek at
Ma 1.2 (+0.002 against −0.008 at 1.31 / −0.014 at 1.2); an Euler point
there separates the turbulence model from the Ma 1.2 setup (detached nose
shock, far field). All as s37 (Sutherland `As 0`, laminar, slip wall, no
`yPlus`), changing Mach; the freestream state stays s34's (it does not
enter an inviscid coefficient). Cases were made with `create_case.py` from
s34 (it needs a non-zero viscosity for omegaInf) plus s37's four files.
- s40 `gm_arc_M1.6_s40_euler_M1p2`: Ma 1.2, with `rFar 1200`, `hFar 120`
  as s26 (the nose wave's reflection from a 0.6 m boundary would reach the
  fins). Paek −0.0140.
- s41 `gm_arc_M1.6_s41_euler_M1p9`: Ma 1.9. Paek ≈ +0.002 (crossover 1.8).
- s42 `gm_arc_M1.6_s42_euler_M2p2`: Ma 2.2. Paek +0.0160.
- s43 `gm_arc_M1.6_s43_euler_M2p5`: Ma 2.5. Paek +0.0144.
- s44 `gm_arc_M1.6_s44_euler_M3p0`: Ma 3.0. Paek +0.0163.
2000 its, ~9 h each, one queue in this order.
Hypothesis: each within 0.003 of Paek and a crossover at 1.8–1.9. A positive
s40 puts the Ma 1.2 disagreement in our setup, not in SST.
**s40 result (2026-11-23): positive and not settled, so Ma 1.2 is a setup
question.** 5,902,912 cells, 2000 its in 9.8 h. Mx +0.0066 over the last
100 its; 100-it means +0.0045 … +0.0114 from it. 300, instantaneous −0.0025
… +0.0174 over the last 300; Cx wanders 0.61 … 0.65; the residual stays at
~4·10⁻³ of its start. Paek has −0.0140, JPL −0.0076 at 1.31. Euler and SST
(s26, +0.002) agree in sign here, so the turbulence model is not what
separates us from Paek at Ma 1.2; candidates are the detached nose shock
(21° sharp nose, detached below Ma ≈ 1.25), the far field, and an unsteady
inviscid base. `wall_breakdown.py` failed again on the uniform shear list;
fixed in the script (uniform `N{(...)}` lists), rerun pending the queue.
**s41 result (2026-11-23): Ma 1.9 is still negative, −0.0073.** 2000 its in
8.8 h, steady from it. 500 (last 300: −0.0074 … −0.0071), Cx 0.556. Paek
is about +0.002 here (−0.0046 at 1.79, +0.0089 at 2.0), so our inviscid
crossover lies above 1.9, later than Paek's 1.8. SST gave −0.0060 at 1.9:
the late crossover is in our inviscid solution too, and the s39 remark that
viscosity moves it from 1.8 to 2.05 is wrong.
**s42–s44 results (2026-11-24): positive and steady, below Paek.** 2000 its
each, last 300 its within ±0.0001. Mx (last 100) against Paek's Euler and
our SST:

| Ma | case | Euler Mx | Paek | SST | Cx | C_Ab |
|---|---|---|---|---|---|---|
| 1.2 | s40 | +0.0066 (unsteady) | −0.0140 | +0.0022 (s26) | 0.653 | 0.234 |
| 1.6 | s37 | −0.0154 | −0.0164 | −0.0055 (s34) | 0.605 | 0.244 |
| 1.9 | s41 | −0.0073 | ≈ +0.002 | −0.0060 (s24) | 0.556 | 0.215 |
| 2.2 | s42 | +0.0099 | +0.0160 | +0.0044 (s25) | 0.470 | 0.180 |
| 2.5 | s43 | +0.0124 | +0.0144 | +0.0119 (s35) | 0.427 | 0.161 |
| 3.0 | s44 | +0.0113 | +0.0163 | +0.0147 (s36) | 0.368 | 0.133 |

- Hypothesis (each within 0.003 of Paek, crossover 1.8–1.9): holds at 1.6
  and 2.5 only. Our inviscid crossover is Ma 2.03 (linear between s41 and
  s42), Paek's 1.86 (between his 1.79 and 2.0 points): the curve is shifted
  by about 0.17 in Mach, and 0.005 lower at Ma 3.0.
- Our Euler and SST cross at the same Mach (2.03 / 2.05); viscosity changes
  the magnitude (a third of the Euler value at 1.6, 1.3× at 3.0), not the
  crossover.
- `wall_breakdown.csv` for s37 and s40–s44 was regenerated on the server
  with the fixed script after the queue ended.
- Open: the shift against Paek (his ~0.2 M-cell grid, tip shape, or our
  setup) and the Ma 1.2 setup.

### s45–s48: Euler at Ma 0.8, 0.9, 1.3, 1.4 (approved 2026-11-24)
After s40–s44: the Euler curve has a gap between the unsteady positive
Ma 1.2 point and the steady −0.0154 at 1.6, and nothing below 1.2, where
JPL has −0.027 (Ma 0.70 and 0.86). All as s40 (Euler, `rFar 1200`,
`hFar 120`), changing Mach only; made with `create_case.py` from s34 plus
s40's `0/U`, thermo, turbulence, `postProcess` and `gmshParams`.
- s48 `gm_arc_M1.6_s48_euler_M1p4`: Ma 1.4. Paek −0.0167.
- s47 `gm_arc_M1.6_s47_euler_M1p3`: Ma 1.3. Paek ≈ −0.015 (between his 1.2
  and 1.4 points), JPL −0.0076 at 1.31.
- s46 `gm_arc_M1.6_s46_euler_M0p9`: Ma 0.9. JPL −0.0271 at 0.86; no Paek.
- s45 `gm_arc_M1.6_s45_euler_M0p8`: Ma 0.8. JPL −0.027 at 0.70–0.86.
2000 its each, one queue in this order (1.4, 1.3, 0.9, 0.8).
Hypothesis: 1.4 steady and within 0.003 of Paek; 1.3 negative, which would
confine the Ma 1.2 problem to the detached-shock range (below ≈ 1.25).
The subsonic pair is exploratory: the far field is 15 D with the inlet
10 D upstream, and a steady inviscid base flow may not settle, so an
unsteady result there says little about the roll.
**s48 result (2026-11-25): Ma 1.4 is −0.003 and not steady; the hypothesis
fails.** 5,902,912 cells, 2000 its in 8.5 h. Mx −0.0028 over the last 100
its; 100-it means drift −0.0046 … −0.0028 from it. 800, instantaneous
±0.001 around them; Cx 0.62 … 0.65. Paek has −0.0167, JPL −0.0108 at 1.62
and −0.0076 at 1.31. The fin roll by chord changes smoothly from s37
(Ma 1.6) through s48 to s40 (Ma 1.2): the positive bump (the neighbour
fin's shock) moves forward, 70 → 50 mm, and the rear third of the chord
turns from negative to positive. So the positive Ma 1.2 value is the end of
a trend that starts below 1.6, not a jump at shock detachment. Confound:
s48 has `rFar 1200` and s37 `rFar 600`.
**s47 result (2026-11-25): Ma 1.3 is about zero and not steady.** 2000 its
in 9.4 h. Mx −0.0015 over the last 100 its, −0.0007 over the last 500;
100-it means −0.0015 … +0.0009 from it. 500, instantaneous ±0.005;
Cx 0.62 … 0.66. Paek ≈ −0.015, JPL −0.0076 at 1.31. It sits between s48
(−0.003) and s40 (+0.007), so the Euler roll rises steadily from −0.015 at
Ma 1.6 through zero at about 1.3; the hypothesis (negative at 1.3) fails.
s46 (Ma 0.9) at it. 500: 100-it means −0.019 … −0.025, Cx 0.26 (JPL −0.027
at 0.86).
**Queue stopped by hand 2026-11-25 18:01 UTC (the server was needed).** s46
was at it. ~600; its last write is it. 500 (`processor*/500`, mesh kept).
Resume with `./run-simulation.sh --resume openfoam/gm_arc_M1.6_s46_euler_M0p9`,
then `wall_breakdown.py`; s45 was not started and needs the full queue.
Restarted 2026-11-29 22:26 UTC (s46 `--resume` from it. 500, then s45).
**s46 result (2026-11-30): Ma 0.9 is −0.021, unsteady, near JPL.** Its
`coefficients.csv` holds it. 501–2000 only (the first 592 its stay on the
server in `postProcessing/forces/0`). Mx −0.0209 over the last 100 its,
−0.022 over it. 501–2000; 100-it means −0.019 … −0.026, instantaneous
−0.045 … +0.007; Cx 0.21 … 0.25. JPL −0.0271 at 0.86. So the Euler roll is
strongly negative below Ma 1, about zero at 1.2–1.4, −0.015 at 1.6 and
positive from 2.0.
s45 (Ma 0.8) at it. 1500: 100-it means −0.027 … −0.040, about −0.034 from
it. 500; Cx ≈ 0.18 (JPL −0.027 at 0.70–0.86).
**s45 result (2026-11-30): Ma 0.8 is −0.033, unsteady, beyond JPL.** 2000
its in 12.7 h. Mx −0.0342 over the last 100 its, −0.0327 over the last 500;
100-it means −0.027 … −0.040 from it. 500, instantaneous −0.064 … +0.004;
Cx 0.165 … 0.19, still falling. JPL −0.027 at 0.70 and 0.86.
Summary of s45–s48: the Euler roll is −0.033 (0.8), −0.021 (0.9), +0.007
(1.2), −0.001 (1.3), −0.003 (1.4), −0.015 (1.6); only 1.6 and above are
steady. Below Ma 1 the sign and size are JPL's; at 1.2–1.4 our roll is
about 0.01 above JPL and 0.015 above Paek. Open: an Euler Ma 1.6 on the
`rFar 1200` mesh (the far field differs between s48 and s37), and a
time-accurate run for the unsteady range.

### s49: Euler at Ma 1.1 (approved 2026-12-02)
After s45–s48: the roll goes from −0.021 at Ma 0.9 to +0.007 at 1.2 with
nothing in between. `gm_arc_M1.6_s49_euler_M1p1`: as s40, Ma 1.1 only
(made the same way). 2000 its. No Paek or JPL point at 1.1 (JPL: −0.027 at
0.86, −0.0076 at 1.31).
Hypothesis: between the neighbours, −0.02 … +0.007, and unsteady like them.
The setup commit could not be pushed before the run (GitHub host key missing
locally); the 19 tracked case files went to the server by rsync.
**Result (2026-12-02): about −0.001, strongly unsteady; within the
hypothesis.** 5,902,912 cells, 2000 its in 11.4 h. Mx −0.0079 over the last
100 its but −0.0016 over the last 500 and −0.0013 over it. 500–2000; 100-it
means −0.0079 … +0.0075, instantaneous −0.019 … +0.022; Cx 0.62 … 0.66. The
last-100 value is not representative here. With s45–s48 the Euler roll is
near zero over Ma 1.1–1.4 (−0.001, +0.007, −0.001, −0.003), with the swing
from −0.021 between Ma 0.9 and 1.1.

### s50: why the Euler roll leaves Paek's curve below Ma 1.5 (analysis, no solve, 2026-12-02)
Slices (`postProcess` cutting planes, p / rho / Ma) and `wall_breakdown` at
it. 1900 and 2000 for s46, s49, s40, s47, s48, with s37 and s41 as steady
references. Figure: `scripts/plot_euler_chordwise.py`.
- **The chordwise fin loading is one pattern in x/β, β = √(M²−1).** Plotted
  against distance from the LE divided by β, the sectional roll of s40, s47,
  s48, s37, s41 and Paek's Fig. 12 (Ma 1.5) fall on one curve: positive to
  25 mm, trough at 40, spike at 57 (the neighbour fin's LE shock), trough at
  85–95, zero at 110–125, then a positive lobe out to at least 200.
- **The roll is that pattern cut off at the trailing edge, 140 mm / β.**
  Cut-off at 86 mm (Ma 1.9), 112 (1.6), 125 (1.5), 143 (1.4), 169 (1.3),
  211 (1.2). The most negative roll is where the cut falls on the zero at
  110–125 (Ma 1.5–1.6: ours −0.0154, Paek's minimum −0.0177 at 1.49). Below
  Ma 1.5 the positive lobe comes onto the chord and cancels it: rear third
  of the chord −0.024 (1.6), +0.003 (1.4), +0.018 (1.3), +0.029 (1.2).
- **Not the unsteadiness.** Between it. 1900 and 2000 the 10 mm chord bins
  change by ≤ 0.001 at Ma 1.2–1.4 (≤ 0.004 at 1.1); the pressure change is
  in the wake (|ΔCp| up to 0.9 behind the base, < 0.05 around the fins).
  The fin passage is supersonic at Ma ≥ 1.2 apart from the pockets behind
  the detached LE shocks.
- **Sensitivity:** the fin area is 11.7 S, so a mean pressure difference
  between the two sides of ΔCp ≈ 0.003 is the whole 0.015 gap to Paek.
- **Why Paek has no rise: not established.** His Fig. 12 stops at
  x/β = 125, where the lobe starts, so his loading agrees with ours over
  everything he shows. Candidates: his grid (108 × 33 × 57 for the whole
  fin passage, 33 cells from fin to fin) smears the second shock arrival
  at x/β ≈ 114; our lobe is a reflection from the mesh (cell-size jump
  outside the fin wrap, the `rZone` seam at r = 120 mm). JPL's rise from
  −0.0108 (1.62) to −0.0076 (1.31) is in the direction of the lobe at
  about half our size.
- `wall_breakdown.py --time T` read the newest sample instead of T when a
  newer one existed; fixed.
- Tests that would decide it: Ma 1.3 with first-order reconstruction (or a
  mesh coarsened to Paek's passage resolution) — a return to about −0.015
  puts the difference in his dissipation; Ma 1.3 with `rZone` moved out —
  a change puts it in our mesh.

### s51, s52: the two tests of the Ma 1.3 positive lobe (approved 2026-12-04)
After s50. Both from s47 (Euler, Ma 1.3, `rFar 1200`; Mx about −0.001,
rear third of the chord +0.018), one change each:
- s52 `gm_arc_M1.6_s52_euler_M1p3_rz200`: `rZone` 120 → 200 mm, so the
  stitched inner | far seam is 113 mm from the fin tips instead of 33.
  Hypothesis: if the lobe is a reflection from the seam, the rear-chord
  loading changes (the returning wave arrives later or leaves the chord)
  and the roll moves towards −0.015; unchanged within 0.002 clears the seam.
  It does not test the cell growth between the fin wrap and the seam.
- s51 `gm_arc_M1.6_s51_euler_M1p3_o1`: `reconstruct(rho|U|T)` wVanLeer →
  upwind (first order) on the s47 mesh. Hypothesis: if numerical
  dissipation removes the second shock arrival, the rear-chord lobe goes
  and the roll returns to about −0.015, which makes Paek's coarse grid a
  sufficient explanation; a lobe that survives first order is not a
  resolution effect. First order on 5.9 M cells is not Paek's scheme on
  0.2 M, so this bounds the effect, it does not reproduce his run.
2000 its each, queue order s52, s51 (a mesh failure shows first).
**s52 result (2026-12-05): unchanged, the seam is cleared.** 12,887,005
cells (the larger inner zone also refined the fin-tip blocks: 4.6× the
prisms), 2000 its in 19.8 h, no memory failure (43 GB at it. 7). Mx −0.0009
over the last 100 its, −0.0008 over the last 500 (s47: −0.0015 / −0.0007);
instantaneous −0.0026 … +0.0011 over the last 500, half of s47's swing.
Chord thirds at it. 2000: front +0.013, mid −0.030, rear +0.015 (s47:
+0.009, −0.030, +0.018). The rear-chord positive lobe is there with the
seam 113 mm from the tips and on 2.2× the cells, so it is not a reflection
from the seam and not under-resolution on our side.
**s51: did not run.** HiSA has no first-order reconstruction: `upwind` is
rejected, valid schemes are Minmod, wMUSCL, wSuperBee, wVanLeer. The
dissipation test needs another form (a mesh coarsened towards Paek's
passage resolution, or Minmod as a weaker version).

### s53: Ma 1.3 Euler on a fin region coarsened towards Paek's grid (approved 2026-12-07)
After s52 and the failed s51: is the rear-chord positive lobe lost on a
grid like Paek's (108 × 33 × 57 for the fin passage: about 3 mm from fin to
fin at mid-span)? `gm_arc_M1.6_s53_euler_M1p3_coarse`: s47 with the four
fin-region cell sizes doubled, `hFinChord` 2.5 → 5.0, `hFinSpan` 2.25 → 4.5,
`hSlabOuter` 1.5 → 3.0, `hLE` 0.2 → 0.4; one change (fin-region resolution),
everything else as s47. The 3 µm wall stack and growth 1.2 stay, so only
the cells away from the walls coarsen. 2000 its.
Hypothesis: if Paek's resolution is what removes the lobe, the rear third
of the chord falls from +0.018 towards the −0.024 of Ma 1.6 and the roll
goes to about −0.015; a roll still within 0.003 of zero means a grid twice
as coarse keeps the lobe and his grid is not the explanation by itself
(his scheme and domain remain).
**Result (2026-12-07): the lobe stays; the hypothesis that the grid removes
it fails.** 2,838,166 cells (s47: 5,902,912), 2000 its in 4.0 h. Mx −0.0014
over the last 100 its, −0.0016 over the last 500; 100-it means −0.0006 …
−0.0017, instantaneous −0.0030 … +0.0002. Chord thirds at it. 2000: front
+0.010, mid −0.028, rear +0.016 (s47: +0.009, −0.030, +0.018; s52: +0.013,
−0.030, +0.015); every 10 mm bin within 0.0012 of s47. Over 2.8 M, 5.9 M and
12.9 M cells the Ma 1.3 roll is −0.0016, −0.0007, −0.0008: grid-independent
to 0.001, against Paek's −0.015. A fin-to-fin cell of 3 mm, his mid-span
value, keeps the lobe in HiSA, so his grid alone does not explain the
difference. Left: his scheme's dissipation (not reproducible here, HiSA
has no first-order option), his single-passage domain and boundaries, and
the fin tip and edge shapes of his model against ours.

### s54: what makes the roll near zero at Ma 1.1–1.4 in our runs (analysis, no solve, 2026-12-07)
Fin surface pressure (`wallSample` of s40, s47, s48, s37, s41) mapped on
chord × radius for each side, and the net roll per 2.5 mm cell
(`reports/figures/fin_maps_euler.png`); chord thirds of the SST runs from
their `wall_breakdown.csv`.
- **Each side carries one oblique compression band, the neighbour fin's LE
  shock.** At Ma 1.6: concave side from (55 mm, r 48) to (80 mm, r 87);
  convex side from (52 mm, r 40) to (95 mm, r 87). Compression on the concave
  side is positive roll, on the convex side negative.
- **Below Ma 1.5 a second band is on the chord**: the first one reflected
  across the passage. Ma 1.3: concave side at 115–125 mm, r 65–85, and convex
  side behind 100 mm at r 40–55. Ma 1.2: 105 mm and 90 mm. Ma 1.4: only the
  convex-root one, behind 120 mm. None at Ma 1.6.
- **The swing is on the outer half of the span, rear third of the chord**
  (r > 62 mm, x > 90 mm): −0.034 (Ma 1.6), +0.004 (1.4), +0.019 (1.3),
  +0.028 (1.2). That is where the second concave-side band lands. The inner
  half changes by < 0.01.
- Also growing as Mach falls: suction behind the LE bevel on both sides
  (Cp −0.3 at Ma 1.2), which removes the front third's positive roll
  (+0.032 at 1.6, +0.002 at 1.2).
- **Viscosity changes every third by 0.01–0.02, and we have no viscous run
  on the current mesh between Ma 1.2 and 1.6.** Ma 1.6, Euler s37 → SST s34:
  front +0.032 → +0.036, mid −0.023 → −0.038, rear −0.024 → −0.003; the
  Euler bump at 70 mm (first band) is gone in SST. Ma 1.2, Euler s40 → SST
  s26 (older mesh, other Re): +0.002 / −0.024 / +0.029 → −0.009 / 0.000 /
  +0.013. The totals agree (+0.007, +0.004) by cancellation.
- **The experiments do not agree here either:** at Ma 1.2–1.3 JPL has
  −0.008, MDAC fin-only +0.025 (our sign). Our 0 … +0.007 lies between.
Proposed next steps, none approved:
1. SST at Ma 1.3 (and 1.4) on the s33 mesh at MDAC conditions, as s34–s36:
   the viscous answer where only Euler exists.
2. Time-accurate (dual time) continuation of one Ma 1.3 run: a true mean
   in place of the average of an unsettled pseudo-time run.
3. Full 360° on the s53 coarse fin mesh (4 × 2.84 M = 11.4 M cells, fits):
   drops the imposed 4-fold periodicity of the reflected-shock pattern.
4. LE apex rounding (`finLERadius 0.16`) at Ma 1.3: the shock that
   reflects is the detached LE shock; its strength depends on the edge.

### s55, s56: k-ω SST at Ma 1.3 and 1.4, MDAC freestream (approved 2026-12-07)
After s54 (step 1). The viscous counterparts of s47 and s48: as s34
(s33 mesh, SST, MDAC conditions) with the Mach number and its freestream,
and the s47 far field (`rFar 1200`, `hFar 120`) so each pairs with its
Euler run on the same mesh.
- s55 `gm_arc_M1.6_s55_M1p3_mdac`: Ma 1.3, MDAC Table 3 (PDF p.46)
  Tt 50.2 °F, Pt 24 psia → T∞ 211.70 K, p∞ 75846.8 Pa (static × 101.6/80),
  Re_D 2.72·10⁶.
- s56 `gm_arc_M1.6_s56_M1p4_mdac`: Ma 1.4; MDAC has no 1.4 point, Tt
  56.05 °F and Pt 23.57 psia are interpolated between its 1.3 and 1.6 rows
  → T∞ 205.83 K, p∞ 64855.2 Pa, Re_D 2.60·10⁶.
References (our sign): Euler −0.001 (1.3), −0.003 (1.4); JPL −0.0076 at
1.31; MDAC fin-only +0.025 at 1.2 and +0.0094 at 1.6, no point between.
2000 its each, queue order s55, s56.
Hypothesis: the boundary layer weakens the reflected shock on the rear
outer span, as it removed the first shock's bump at Ma 1.6 (s34), so the
rear third drops below the Euler +0.018 / +0.003 and the roll goes
negative, towards JPL: −0.003 … −0.010 at both. A roll at or above the
Euler value says viscosity does not remove the reflected-shock lobe.
**s55 result (2026-12-08): Ma 1.3 SST is +0.0015; the hypothesis fails.**
5,902,912 cells, 2000 its in 13.4 h. Mx +0.0019 over the last 100 its,
+0.0015 over the last 500 and over it. 500–2000; 100-it means +0.0009 …
+0.0024, instantaneous −0.0020 … +0.0063; Cx 0.672, C_Ab 0.222. Chord thirds
at it. 2000: front +0.006, mid −0.020, rear +0.015 (Euler s47: +0.009,
−0.030, +0.018). The rear-third lobe is as large as in the Euler run, so
the SST boundary layer does not weaken the reflected shock's contribution;
the mid-chord trough is shallower (−0.020 against −0.030), which moves the
total up, not down. Against the references: JPL −0.0076 at 1.31, MDAC
fin-only about +0.02 by interpolation between its 1.2 and 1.6 points.
**s56 result (2026-12-08): Ma 1.4 SST is +0.0022; same outcome.**
5,902,912 cells, 2000 its in 14.3 h. Mx +0.0023 over the last 100 its,
+0.0022 over the last 500; 100-it means +0.0018 … +0.0026 from it. 600 on,
instantaneous −0.0002 … +0.0040 (steadier than s55); Cx 0.662, C_Ab 0.217.
Chord thirds at it. 2000: front +0.017, mid −0.028, rear +0.014 (Euler
s48: +0.020, −0.027, +0.003). Here the SST rear-third lobe is larger than
the Euler one, not smaller: the boundary layer strengthens the rear
contribution at Ma 1.4, and the roll moves from the Euler −0.003 to
+0.002. Both SST points sit between JPL (negative) and MDAC fin-only
(about +0.015 … +0.02), with the sign of MDAC. Viscosity is ruled out as
the way to a negative roll below Ma 1.5.

### s57: 90° periodic sector of the snappy `finwake` mesh (requested 2026-12-15)
After the review with the professor: `finwake` (+0.0085, 92 % of the fin-only
target) is the only family with the MDAC sign, but at 13.3 M cells it sits on
the server's memory limit, so nothing on it can be refined. A 90° wedge is
the same problem at a quarter of the cells (as s13 was for the Gmsh mesh).
Case `arc_M1.6_s57_sector` from `arc_M1.6_finwake` with `sectors 4`.
The existing mesh cannot be cut: the fins sit on the ±Y/±Z axes, so the cut
planes are at ±45°, diagonal to the Cartesian cells. Instead `blockMeshDict`
is one quadrant of finwake's O-grid (a quarter of the core, half of two outer
blocks, same 30 mm cells) turned −45° about X: the wedge spans ±45° around
fin 0 and its flat sides are grid planes, patches `cutA`/`cutB`.
`rebuild-mesh.sh` runs snappy on the wedge with the sides as plain patches,
then pairs them as the cyclicAMI `wedgeA`/`wedgeB` and writes the
`wedgeFaces` set for the single-processor constraint (the s13 pieces).
`snappyHexMeshDict`, schemes, freestream and wall treatment are finwake's,
unchanged; finwake's castellation ended at 6.47 M cells against
`maxGlobalCells` 10.5 M, so that limit did not shape its mesh. `endTime`
2000 (finwake had 1000 and its Cx was still drifting), `purgeWrite 2`.
Not the same mesh as finwake: the background cells now meet the fin at 45°
to their old orientation, and the snappy roll has moved between 0 and
+0.0085 with mesh changes (fin6, s02).
Untested: snappy's layers where the body meets the side planes; the AMI
weights of two independently snapped sides.
Reference: there is no finwake solution to restart. The server was
reinstalled on 2026-10-19 and holds only a re-meshed finwake (13,298,786
cells, no time directories); `results/arc_M1.6_finwake/` (1000 its, Mx
+0.00852, flat to 0.00005 over the last 100 its, Cx 0.654 still drifting)
is the comparison.
Hypothesis: the sector reproduces finwake. Pass: Mx +0.0075 … +0.0095 and
Cx within ±0.01 of 0.654 at it. 1000, and Mx steady over its. 1000–2000.
A roll outside that says the snappy result depends on how the cells meet
the fin, which is itself the answer to whether finwake can be trusted.
**Result (2026-12-16): pass. The sector reproduces finwake: Mx +0.0098,
steady.** 3,307,872 cells (a quarter of finwake's 13,298,786 is 3,324,697),
Mesh OK (a first for the snappy family), fuselage layers 12.8 of 13
(98.9 %), fins 11.9 (95.6 %; finwake 12.8 / 12.1). 2000 its in 6.8 h
(12.3 s/it). At it. 901–1000, finwake's length: Mx +0.0095, Cx 0.655
(finwake +0.0085, 0.654). Then Mx +0.0095 → +0.0098, flat from it. 1600
(100-it means +0.00978 … +0.00980, instantaneous +0.00974 … +0.00987);
Cx 0.658 → 0.6645, +0.0002 over the last 100. C_Af 0.457, C_Ab 0.208.
cyclicAMI weights: averages 0.998 / 0.999, but one side's minimum is 0.18
(s58: 0.956), a few badly matched faces of 53,319.

| fin roll | LE bevels | flat sides | TE bevels (concave + convex) | total |
|---|---|---|---|---|
| finwake, it. 1000 | +0.0140 | −0.0159 | −0.0409 + 0.0515 = +0.0106 | +0.0086 |
| s57, it. 2000 | +0.0133 | −0.0152 | −0.0404 + 0.0521 = +0.0117 | +0.0098 |
| s58 (MDAC freestream) | +0.0128 | −0.0167 | −0.0513 + 0.0530 = +0.0017 | −0.0022 |

- The split is finwake's, term by term, including the TE asymmetry
  (concave −0.040 against convex +0.052). Turning the background cells by
  45° and cutting to a wedge does not change the snappy result, so finwake
  is reproducible and the sector is its stand-in at a quarter of the cost.
- With s58 this separates the two changes: the mesh is neutral, and the
  MDAC freestream (Re_D 0.84e6 → 2.32e6, T∞ 288 → 194 K) takes the roll
  from +0.0098 to −0.0022, all of it on the concave TE bevel (−0.040 →
  −0.051), which then cancels the convex one.
- So the snappy family lands on the MDAC value (+0.0094) only at a Reynolds
  number that is not MDAC's; at MDAC's it gives the Gmsh family's −0.002.

### s58: MDAC freestream on the snappy sector (requested 2026-12-15)
The roll target is MDAC data, and run 3's freestream matches no tunnel:
unit Reynolds number 3.2e6/ft (LaRC 3.0, MDAC 7.0), Re_D 0.84e6 (LaRC 1.0,
MDAC 2.33), Tt 436 K (LaRC 339, MDAC 293). Case `arc_M1.6_s58_sector_mdac`:
`create_case.py --template arc_M1.6_s57_sector`, then
`freestreamProperties` copied from s34: T∞ 193.79 K (MDAC Tt 67.75 °F),
p∞ 46764.6 Pa, U∞ 446.47 m/s, kInf/omegaInf for the same I and muRatio.
Re_D 2.32e6 and the temperatures are MDAC's; the pressure is MDAC's static
× 101.6/80, the price of matching Re_D on an 80 mm body (it does not enter
a coefficient). Mesh, schemes and run control as s57.
Two changes against finwake (sector, freestream), by the user's decision:
s57 isolates the first and its mesh is built (3,307,872 cells, Mesh OK,
dry-run OK, not solved), so it can still be run to separate them.
Wall: the 3 µm first cell was set for Re_D 0.84e6; y+ rises with the
Reynolds number (s34: same stack, same conditions).
On the Gmsh mesh this change moved the roll away from MDAC (s17 −0.0022 →
−0.0041, s34 −0.0034 → −0.0055).
Hypothesis: none firm. Report Mx against +0.0094 (band +0.006 … +0.013),
Cx against MDAC 0.640, and the base/forebody split.
**Result (2026-12-16): Mx −0.0021, steady; the wrong sign, and the Gmsh
family's value.** 3,308,306 cells (fuselage layers 12.8 of 13, fins 11.9;
finwake 12.8 / 12.1), one skew face (4.77), dry-run OK. 2000 its in 7.1 h
(12.8 s/it). 200-it means from it. 1000: Mx −0.0020, −0.0020, −0.0020,
−0.0021, −0.0021 (last 200 its −0.00212 … −0.00208); Cx 0.654, 0.658,
0.660, 0.661, 0.661. C_Af 0.447, C_Ab 0.214 (MDAC 0.490 / 0.150).
cyclicAMI weights: source 0.9996 … 1.036, target 0.956 … 1.105, averages
1.0000 / 0.9993, so the two snapped sides differ locally by up to 10 %.

| fin roll | LE bevels | flat sides | TE bevels (concave + convex) | total |
|---|---|---|---|---|
| finwake | +0.0140 | −0.0159 | −0.0409 + 0.0515 = +0.0106 | +0.0086 |
| s58 | +0.0128 | −0.0167 | −0.0513 + 0.0530 = +0.0017 | −0.0022 |
| Gmsh s13 | +0.0124 | — | −0.0382 + 0.0402 = +0.0020 | −0.0022 |

The whole difference to finwake is again the TE bevel pair: finwake's
concave bevel carries −0.041 against the convex +0.052, here the two are
−0.051 and +0.053 and cancel. By magnitude both bevels look like finwake's
attached convex one (Gmsh, both separated: 0.038 / 0.040); no `te_map` yet,
so that is an inference from the force, not from Cf. Two changes separate
s58 from finwake (sector mesh, MDAC freestream); s57 isolates the mesh.

### s59–s63: Mach sweep on the snappy sector at Re_D 0.84e6 (requested 2026-12-16)
User's request after s57: a sweep at the conditions that gave the MDAC roll
at Ma 1.6. All from s57 (`create_case.py --template arc_M1.6_s57_sector
--Mach`), T∞ 288.15 K, and p∞ = 28536.7 × 1.6/Ma so that **Re_D stays
0.84e6** (the user's choice; s22–s26 held p∞ and let Re_D drift 0.63–1.58e6,
and s57/s58 showed the roll sign at Ma 1.6 depends on Re_D). kInf/omegaInf
from `update_freestream` for the new p∞. Mesh dictionaries, schemes, 2000
its as s57; the wall stack keeps roughly s57's y⁺ at constant Re_D.
- s59 `arc_M1.6_s59_M1p9`: Ma 1.9, p∞ 24030.9 Pa.
- s60 `arc_M1.6_s60_M2p2`: Ma 2.2, p∞ 20754.0 Pa.
- s61 `arc_M1.6_s61_M2p5`: Ma 2.5, p∞ 18263.5 Pa.
- s62 `arc_M1.6_s62_M3p0`: Ma 3.0, p∞ 15219.6 Pa.
- s63 `arc_M1.6_s63_M1p2`: Ma 1.2, p∞ 38048.9 Pa, and a second change as in
  s26: far-field radius 0.6 → 1.2 m in `blockMeshDict` (35 radial cells in
  the outer blocks instead of 10, same size), so the nose wave's reflection
  returns behind the base.
Fin-only targets (CX5C04/05/06, φ 0 / 22.5 / 45, our sign): Ma 1.2 +0.0250 /
+0.0266 / +0.0218; 2.5 +0.0056 / +0.0113 / +0.0171; 3.0 +0.0192 / +0.0253 /
+0.0243; none at 1.9 and 2.2. Gmsh sector at fixed p∞ (s26, s24, s25, s22,
s23): +0.0020 (unsteady), −0.0060, +0.0044, +0.0120, +0.0149.
Caveat: MDAC ran at Re_D 2.33e6, where this mesh gives −0.0021 at Ma 1.6
(s58), so agreement here is agreement at a Reynolds number that is not the
tunnel's.
Hypothesis: the roll stays positive over the whole range (no crossover), the
TE bevel asymmetry of s57 persisting; a negative value at 1.9 would mean
s57's +0.0098 sits on the edge of the same reversal.
Queue order s59, s60, s61, s62, s63 (`scripts/run_queue.sh`), ~7 h each.
**Result (2026-12-18, s60 still running): the hypothesis fails. The roll
reverses at Ma 1.9 (−0.0064), as on the Gmsh sector.** 2000 its each,
6.9–7.5 h; mean of the last 200 its; Gmsh sector at fixed p∞ and report
fin-only (φ 0 / 22.5 / 45) for comparison:

| Ma | Mx | steady? | Cx | C_Ab | fin LE / flat / TE (concave, convex) | Gmsh sector | report fin-only |
|---|---|---|---|---|---|---|---|
| 1.2 (s63) | +0.0093 | still rising: +0.0090, +0.0092, +0.0093, +0.0093 | 0.714 | 0.246 | +0.105/−0.088, −0.300/+0.286, −0.054/+0.060 | +0.0020 | +0.0250 / +0.0266 / +0.0218 |
| 1.6 (s57) | +0.0098 | yes | 0.665 | 0.208 | +0.127/−0.114, −0.080/+0.064, −0.040/+0.052 | −0.0022 | +0.0094 / +0.0057 / +0.0130 |
| 1.9 (s59) | −0.0064 | yes (±0.00001) | 0.607 | 0.180 | +0.125/−0.114, −0.022/+0.003, −0.035/+0.036 | −0.0060 | — |
| 2.2 (s60) | *running* | | | | | +0.0044 | — |
| 2.5 (s61) | +0.0104 | yes (±0.00002) | 0.480 | 0.134 | +0.083/−0.081, −0.005/+0.014, −0.021/+0.021 | +0.0120 | +0.0056 / +0.0113 / +0.0171 |
| 3.0 (s62) | +0.0144 | yes (±0.00001) | 0.416 | 0.106 | +0.070/−0.070, −0.004/+0.018, −0.015/+0.015 | +0.0149 | +0.0192 / +0.0253 / +0.0243 |

- From Ma 1.9 up the snappy sector repeats the Gmsh sector to 0.0005–0.0016
  although Re_D differs (0.84e6 here, 1.0–1.58e6 there): same reversal at
  1.9, same recovery at 2.5 and 3.0 (in the MDAC φ scatter at 2.5, 25 %
  below it at 3.0).
- The two mesh families differ only at Ma 1.2 and 1.6, and there by the TE
  bevel pair: s57 −0.040/+0.052 and s63 −0.054/+0.060 are asymmetric, s59
  −0.035/+0.036 is balanced like every Gmsh case. So s57's +0.0098 is not
  the low end of a curve that stays positive; it sits just below a reversal.
- Ma 1.2 is steady here (Gmsh s26 oscillated −0.002 … +0.007) but is 37 %
  of the MDAC value, and Cx still creeps (+0.001 per 200 its).
- Meshes 3.30–3.31 M cells (s63 3.55 M with the 1.2 m far field), layers as
  s57.
- **s60 failed at start and was rerun.** Its snapped sides left 25 faces of
  wedgeB with zero AMI overlap (weights min 0; s57/s59 0.18, s58/s61–s63
  0.956); `decomposePar` wrote T = 0 there and the thermo constructor
  trapped. Fix `5e27011`: `lowWeightCorrection 0.2` on the pair in
  `rebuild-mesh.sh` (those faces take their own cell value), applied to
  s60's existing mesh by editing `polyMesh/boundary` and re-decomposing.
  s57–s59 and s61–s63 ran without it.
*pending (s60)*

### s64: 0.4 mm gap between the body and the fin root (approved 2026-12-26)
The tunnel model was not fused. Each fin sat on its own three-component
balance with a 0.02 in gap to the body, "taken off the total exposed span at
the root chord" (RD-TM-72-1 Vol I p.6 and Fig. 2; the MDAC fin-only roll is
fin-balance data, so the same mounting applies there). At our scale that is
0.4 mm, 10 % of the fin thickness. Dahlke (RD-77-4 p.22) names the fin-body
juncture as the primary influence on the roll, and the step-down body, which
changes only the root region, changes the supersonic sign (his Fig. 13, 26).
The gap fin F10 (0.22 in) showed a small effect, but only up to Ma 1.3.
Case `arc_M1.6_s64_rootgap` from `arc_M1.6_s58_sector_mdac` (snappy sector,
MDAC freestream, Mx −0.0021): `rootGap 0.4` in `caseProperties`. New
geometry parameter `root_gap` in the scad (fins cut at r = R + gap,
concentric with the body; 0 reproduces the old STL byte for byte), passed by
`rebuild-mesh.sh`, inherited by `create_case.py`.
Second change, forced by the first: the fin surface cells are 0.47 mm, larger
than the gap, so a box around the root of fin 0 (`finRoot0`, x 0.657–0.803,
y 0.0396–0.0412, z −0.0020–0.0055) is refined to level 8 (0.117 mm, 3–4
cells across the gap). The 13-layer stack (0.59 mm) does not fit in the gap;
snappy will thin or drop the layers there, so the slot flow is under-resolved
at the walls (gap Reynolds number ~8000, pressure-driven). If the roll moves,
a fused control with the same box (s65) is needed before reading it as the
gap's effect; the snappy roll has moved with mesh changes before (fin6, s02).
Mesh first, check layer coverage and checkMesh at the root, then solve
2000 its as s58.
Hypothesis: the gap lets the concave-side pressure leak to the convex side
along the root and changes the root-chord loading; pass (as an effect) is
Mx moving by more than 0.002 from −0.0021. Towards +0.0094 would point to
the mounting as part of the MDAC sign; no change rules the gap out.
**Result (2026-12-27): Mx +0.00045, steady; +0.0026 from s58, an effect by
the stated threshold, but small against the target and not yet separable
from the mesh change.** 4,607,337 cells (s58 3,308,306), one skew face
(4.18), non-orthogonality max 75°. 2000 its in 9.95 h (17.7 s/it). 200-it
means from it. 1000: Mx +0.00043, +0.00045, +0.00045, +0.00045, +0.00045
(last 100 its +0.00043 … +0.00047); Cx 0.651 → 0.658 (s58 0.654 → 0.661).
C_Af 0.444, C_Ab 0.214 (s58 0.447 / 0.214).
Layers: fuselage 5.88 of 13 (48.6 % of 247,935 faces), fins 2.79 (28.3 % of
174,265); s58 12.8 / 11.9 on 111,885 / 43,453 faces. The box added ~267,000
level-8 wall faces and ~80 % of them have no layers; extruded faces rose
from ~152,000 to 212,667, so the layers outside the box are inferred intact
(not mapped). No layers on the gap walls, on the body beside the root, or
on the lowest ~0.8 mm of the fin sides.

| fin roll | LE bevels (concave + convex) | flat sides (concave + convex) | TE bevels (concave + convex) | total |
|---|---|---|---|---|
| s58, fused | +0.1284 − 0.1156 = +0.0128 | −0.0818 + 0.0652 = −0.0166 | −0.0513 + 0.0530 = +0.0017 | −0.0021 |
| s64, 0.4 mm gap | +0.1281 − 0.1155 = +0.0126 | −0.0792 + 0.0647 = −0.0145 | −0.0508 + 0.0532 = +0.0024 | +0.0005 |

- The whole change is on the concave flat side (−0.0818 → −0.0792), spread
  over the chord (thirds −0.051/+0.004/−0.035 → −0.052/+0.006/−0.034); the
  bevels and the convex side move by ≤ 0.0007. The span lost to the gap
  (0.4 of ~53 mm) accounts for at most ~0.0006 per side.
- Direction: towards MDAC (+0.0094), covering 23 % of the distance from
  s58. The gap alone does not give the MDAC sign with any margin.
- Not separable yet from the level-8 box and the missing layers at the
  junction. Control proposed (s65, not approved): s58 fused with the same
  `finRoot0` box.


### s65: fused control for s64, same root refinement box (approved 2026-12-27)
s64 changed two things against s58: the 0.4 mm root gap and the level-8 box
`finRoot0` around the root of fin 0. Case `arc_M1.6_s65_rootbox` from
`arc_M1.6_s58_sector_mdac`: `snappyHexMeshDict` is s64's (same box, same
level), `rootGap 0`, everything else s58's. One change against s58 (the box),
one against s64 (the gap).
Not a perfect control: without the gap the junction is a plain corner and
snappy will probably keep more of the layers there than in s64; the layer
counts are reported with the result.
Hypothesis: the box alone does not move the roll (Mx within 0.001 of s58's
−0.0021), so s64's +0.0026 is the gap. A shift of about +0.0026 here would
make s64 a mesh effect.
*pending*

### s66–s71: Gmsh Mach sweep with the 90° fin, MDAC conditions (approved 2026-12-27)
Every finned case so far has `xi 79.61`, from reading the report's b/2 as arc
length. The drawings give a 90° arc (CLAUDE.md, "Reference configuration"):
the fin is 53.2 mm tall instead of 47.9 mm and its bow 11.1 mm instead of
8.8 mm. The sweep runs on the s33 mesh settings at the Mach numbers the MDAC
tunnel was calibrated for (TD-77-5 Table 3, PDF p.46; no 1.9 or 2.2 there),
T∞ from Tt, p∞ from Pt × 101.6/80 for our D as in s34. A first version of
these steps on the s13 mesh at the old freestream (95027ac) was replaced
before anything was solved.

| Step | Ma | T∞, K | p∞, Pa | Re_D | Twin (79.61°) | Twin Mx | MDAC fin-only φ 0 / 22.5 / 45 |
|---|---|---|---|---|---|---|---|
| s66 `gm_arc_M1.6_s66_xi90_mdac` | 1.6 | 193.79 | 46764.6 | 2.32e6 | s34 | −0.0055 | +0.0094 / +0.0057 / +0.0130 |
| s67 `gm_arc_M1.6_s67_xi90_M3p0_mdac` | 3.0 | 102.51 | 9892.8 | 2.30e6 | s36 | +0.0147 | +0.0192 / +0.0253 / +0.0243 |
| s68 `gm_arc_M1.6_s68_xi90_M2p5_mdac` | 2.5 | 128.78 | 16579.0 | 2.29e6 | s35 | +0.0119 | +0.0056 / +0.0113 / +0.0171 |
| s69 `gm_arc_M1.6_s69_xi90_M2p0_mdac` | 2.0 | 163.26 | 29247.7 | 2.30e6 | none | | none |
| s70 `gm_arc_M1.6_s70_xi90_M1p2_mdac` | 1.2 | 217.25 | 79223.5 | 2.53e6 | none | | +0.0250 / +0.0266 / +0.0218 |
| s71 `gm_arc_M1.6_s71_xi90_M1p3_mdac` | 1.3 | 211.70 | 75846.8 | 2.72e6 | s55 | +0.0015 | none |

Where a twin exists the fin angle is the only change. s70 and s71 use the
1.2 m far field, as s55. The fin root is still fused (no 0.02 in gap). 2000
its each; s70 and s71 may oscillate and need more. Queue order as listed.
`scripts/check_fin.py` compares the fin with the report's drawing: the scad's
90° fin and the wall of the finished s66 mesh match on all 14 checks (arc
90.00°, R 36.000 / 40.000 mm, b/2 2.638 in), the 79.61° fin fails five. s66
mesh: 6,136,150 cells, checkMesh as s34's (skewness 6.04 on 830 faces at the
LE, aspect ratio 1766, non-orthogonality max 85.5°).
Hypothesis: the taller fin raises the roll at Ma 2.5 and 3.0 by up to 30 %,
which would bring Ma 3.0 to the MDAC φ = 0 value (+0.019). At Ma 1.6 the roll
is a small residual of ±0.12 terms and its change cannot be predicted: a value
inside +0.0057 … +0.0130 means the fin angle was the cause of the wrong sign;
a value still below zero rules it out.
**s66 result (2026-12-28): Ma 1.6, Mx −0.0113, wrong sign and twice s34's; the
fin angle is not the cause of the sign.** 6,136,150 cells, 2000 its in 12.2 h,
steady from it. 1200 (100-it means −0.01129 … −0.01133, last 300 its −0.0112 …
−0.0114). Cx 0.6726 (p 0.5804, v 0.0922) against s34's 0.6406 and MDAC C_A
0.640; C_Af 0.465 (MDAC 0.490), C_Ab 0.208 (0.150).

| fin roll | LE bevels | flat sides (concave + convex) | TE bevels | total |
|---|---|---|---|---|
| s34, 79.61° | +0.0133 | −0.0759 + 0.0552 = −0.0207 | +0.0020 | −0.0054 |
| s66, 90° | +0.0166 | −0.0736 + 0.0429 = −0.0308 | +0.0029 | −0.0113 |

The change sits on the convex flat side (+0.0552 → +0.0429), mostly over its
rear 50 mm (+0.0247 → +0.0135); the LE bevels move the other way by +0.0033.
Both TE bevels stay separated, as in s34.
The value is close to the JPL free-flight point (about −0.011, scatter ±0.006)
and on the side of Paek's Euler result (−0.0165).
**s67 result (2026-12-28): Ma 3.0, Mx +0.0232, inside the MDAC φ scatter
(+0.0192 / +0.0253 / +0.0243); the Ma 3.0 shortfall was the short fin.**
6,136,150 cells, 2000 its in 13.5 h, steady (+0.02321 … +0.02323 from it.
1000). The roll rises 58 % on s36 (+0.0147), twice the hypothesis' 30 %.
Cx 0.4338 (p 0.3606, v 0.0731) against s36's 0.4177 and MDAC C_A 0.403, so 8 %
high (was 4 %); C_Af 0.319, C_Ab 0.115 (s36 0.304 / 0.114).

| fin roll | LE bevels | flat sides (concave + convex) | TE bevels | total |
|---|---|---|---|---|
| s36, 79.61° | −0.0003 | −0.0075 + 0.0219 = +0.0144 | +0.0006 | +0.0147 |
| s67, 90° | −0.0004 | −0.0005 + 0.0233 = +0.0228 | +0.0008 | +0.0232 |

The gain is on the concave flat side. At Ma 1.6 (s66) the change was on the
convex side and of the opposite sign, so the wrong sign there has another cause.

**s68 result (2026-12-29): Ma 2.5, Mx +0.0200, above the TD-77-5 φ scatter
(+0.0056 / +0.0113 / +0.0171), 8 % above RD-77-4's value for the same MDAC test
(+0.0185, Fig. 8, PDF p.17).** 6,136,150 cells, 2000 its (paused for 1 h at
it. 65, resumed in place), steady (+0.0199 … +0.0201 over the last 300 its).
The roll rises 68 % on s35 (+0.0119), so s35 sat inside the scatter only because
of the short fin. The two reports disagree by a factor of 3.3 at φ = 0, so this
Mach number does not decide between pass and fail.
Cx 0.4991 (p 0.4196, v 0.0795) against s35's 0.4784 and MDAC C_A 0.459, so 9 %
high (was 4 %); C_Af 0.355, C_Ab 0.145 (s35 0.336 / 0.142).

| fin roll | LE bevels | flat sides (concave + convex) | TE bevels | total |
|---|---|---|---|---|
| s35, 79.61° | +0.0009 | −0.0109 + 0.0212 = +0.0103 | +0.0007 | +0.0119 |
| s68, 90° | +0.0008 | −0.0062 + 0.0245 = +0.0183 | +0.0007 | +0.0200 |

Both flat sides gain, the concave one slightly more.

**s69 result (2026-12-30): Ma 2.0, Mx +0.0023, just above zero.** 6,136,150
cells, 2000 its in 14.0 h, steady (+0.0023 … +0.0024 over the last 300 its).
There is no old-fin twin and no MDAC point at this Mach number. A straight line
from s66 (Ma 1.6, −0.0113) puts the sign change at Ma ≈ 1.93; the 79.61° runs
on the s13 mesh crossed at about 2.05. JPL and Paek's Euler cross near 1.8.
Cx 0.5993 (p 0.5137, v 0.0856); C_Af 0.421, C_Ab 0.178.

| fin roll | LE bevels | flat sides (concave + convex) | TE bevels | total |
|---|---|---|---|---|
| s69, 90° | +0.0159 | −0.0075 − 0.0100 = −0.0174 | +0.0038 | +0.0023 |

The LE bevels still give the Ma 1.6 value (s66 +0.0166) and are gone by Ma 2.5
(s68 +0.0008), while the flat sides go from −0.0308 to +0.0183: the small total
is a balance of two terms seven times its size.
*pending: s70–s71*

### s72–s76: more Mach numbers for the 90° fin sweep (approved 2026-12-30)
Same mesh settings, fin and solver as s66–s71; only the freestream changes.
TD-77-5 Table 3 has no row at these Mach numbers, so Tt and Pt are
interpolated linearly between its neighbouring rows (1.3, 1.6, 2.0, 2.5), as
in s56; p∞ is the static pressure × 101.6/80. There is no MDAC fin-only point
at any of them.

| Step | Ma | T∞, K | p∞, Pa | Re_D | Far field | 79.61° twin (Mx) |
|---|---|---|---|---|---|---|
| s72 `gm_arc_M1.6_s72_xi90_M1p8_mdac` | 1.8 | 178.06 | 37211.2 | 2.33e6 | 0.6 m | none |
| s73 `gm_arc_M1.6_s73_xi90_M1p4_mdac` | 1.4 | 205.83 | 64855.2 | 2.59e6 | 1.2 m | s56 (+0.0022) |
| s74 `gm_arc_M1.6_s74_xi90_M2p2_mdac` | 2.2 | 148.49 | 23438.0 | 2.32e6 | 0.6 m | none (s25: s13 mesh, other Re, +0.0044) |
| s75 `gm_arc_M1.6_s75_xi90_M1p9_mdac` | 1.9 | 170.53 | 33030.8 | 2.32e6 | 0.6 m | none (s24: s13 mesh, other Re, −0.0060) |
| s76 `gm_arc_M1.6_s76_xi90_M1p5_mdac` | 1.5 | 199.84 | 55178.9 | 2.46e6 | 1.2 m | none |

2000 its each, in this order, started by a second queue once s71 ends. s73
and s76 may oscillate, as s56 and s70 do: quote the mean of the last 500 its.
Hypothesis: the sign change lies between Ma 1.9 and 2.0 (linear estimate from
s66 and s69: 1.93), so s72 and s75 are negative and s74 is about +0.009; the
most negative roll lies between Ma 1.4 and 1.8.
*pending: s72–s76*

### Planned
- extend finwake from it. 1000 (restart, +500–1000 its) to converge Cx / C_Ab
- s02 redo with the sleeve stopping at x = 0.80 (removes the base-region confound)
- downstream trim (outlet 5.6 → 2.4 m, ~−0.4 M cells), then a small base refinement (level-5 disk x 0.80–0.82)
- fin-region cell-size ladder (fin boxes one level coarser), then Richardson extrapolation
- fin layer handover (16 layers, last layer ≈ 0.47 mm)
- directional y/z refinement in a fin-following sleeve
- fin TE/LE feature edges at level 7
- s01 (larger domain) as a confirmation
