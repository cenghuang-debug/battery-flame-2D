#!/usr/bin/env python3
"""
One-way extinction check:
compare the CFD scalar dissipation rate on the flame surface, chi_st(x, t), with the
Cantera extinction value chi_st,q of the same vent gas and ambient.

Input (reconstructed case, fields written by system/mixtureFraction):
    <case>/<time>/Z, chi, T        cell values (ascii or binary)
    <case>/0/C (or constant/C)     cell centres (postProcess -func writeCellCentres -time 0)

Method, per write time:
    1. triangulate the cell centres in the (r, z) plane (wedge: r = |(x, y)|);
       triangles with an edge > MAX_EDGE (the cut-out under the vent lip) are masked
    2. flame surface = iso-line Z = Z_st, Z_st = (Y_O2,ox/s)/(1 + Y_O2,ox/s), s = 0.892
       (same coupling function as the functionObject; Y_O2,ox from the case's 0.org/O2)
    3. chi and T interpolated linearly onto the iso-line; arc length s_f from the base
    4. ratio = chi_st / chi_st,q;  ratio > 1: local extinction likely (laminar-flamelet,
       one-way: the EDM flow field always burns)
    5. equivalent global strain a_eq = a_q * chi_st / chi_st,q (chi_st ~ a near extinction),
       compared with a_ref = 80 1/s of the cup-burner calibration

chi_st,q and a_q come from ../../cantera_1D/results/chi_st_q.csv (case ids below).

Usage:
    python risk_map.py <case_dir> [--times 0.5,1,...] [--out output/<case>]
    python risk_map.py --selftest
"""

import argparse
import csv
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from matplotlib.collections import LineCollection
from matplotlib.colors import TwoSlopeNorm
from scipy.interpolate import LinearNDInterpolator
from scipy.spatial import Delaunay, cKDTree

from foam_io import read_internal

HERE = Path(__file__).resolve().parent
CANTERA_CSV = HERE.parents[1] / "cantera_1D" / "results" / "chi_st_q.csv"
S_STOICH = 0.641 * 31.9988 / 23.000          # NCA100 single-step reaction (constant/reactions)
A_REF = 80.0                                  # 1/s, cup-burner calibration
MAX_EDGE = 3e-3                               # m; mask triangles across the vent-lip cut-out

# Cantera reference per CFD case: radiating, hot NCA100 vent gas (1169 K)
CANTERA_CASE = {
    "battery_flames_2D_NCA100_CO2_000": "NCA100_hot1169_CO2000_air021_rad_g2",  # 0.21 air
    "battery_flames_2D_NCA100_CO2_045": "NCA100_hot1169_CO2045_cfd_rad",
}


# --------------------------------------------------------------------------- inputs
def cantera_reference(case_id):
    for r in csv.DictReader(open(CANTERA_CSV)):
        if r["case_id"] == case_id:
            return dict(chi_q=float(r["chi_st_q"]), a_q=float(r["a"]), Z_st=float(r["Z_st"]))
    raise KeyError(f"{case_id} not in {CANTERA_CSV}")


def oxidizer_O2(case):
    txt = (case / "0.org" / "O2").read_text()
    for line in txt.splitlines():
        if line.startswith("internalField"):
            return float(line.split()[2].rstrip(";"))
    raise ValueError("no internalField in 0.org/O2")


def cell_centres(case):
    for p in (case / "0" / "C", case / "constant" / "C"):
        if p.exists():
            C = read_internal(p)
            return np.hypot(C[:, 0], C[:, 1]), C[:, 2]
    raise FileNotFoundError(f"{case}: no 0/C; run postProcess -func writeCellCentres -time 0")


def write_times(case):
    out = []
    for d in case.iterdir():
        try:
            t = float(d.name)
        except ValueError:
            continue
        if t > 0 and (d / "Z").exists() and (d / "chi").exists():
            out.append((t, d))
    return sorted(out)


# --------------------------------------------------------------------------- analysis
def triangulation(r, z):
    # cell centres lie on a regular grid -> degenerate Delaunay triangles; qhull "QJ"
    # joggles them so that every triangle has a finite area
    dl = Delaunay(np.column_stack([r, z]), qhull_options="QJ")
    tri = mtri.Triangulation(r, z, dl.simplices)
    tri.delaunay = dl
    xy = np.column_stack([r, z])
    p = xy[tri.triangles]
    edge = np.max(np.linalg.norm(p - np.roll(p, 1, axis=1), axis=2), axis=1)
    # solid regions (vent wall): no cells there, but Delaunay bridges their corners with
    # thin triangles. Any point inside a gas cell (dx x dz) lies within half the cell
    # diagonal of that cell's centre. Local half-diagonal per centre from its 1st and 3rd
    # nearest neighbours (dx, dz on a structured grid; works for stretched cells); drop
    # triangles whose centroid is farther than that from every cell centre.
    kd = cKDTree(xy)
    nn = kd.query(xy, k=4)[0]
    half_diag = 0.5 * np.hypot(nn[:, 1], nn[:, 3])
    d_c = kd.query(p.mean(axis=1))[0]
    tri.set_mask((edge > MAX_EDGE) | (d_c > half_diag[tri.triangles].max(axis=1)))
    return tri


def iso_lines(tri, Z, level):
    fig, ax = plt.subplots()
    cs = ax.tricontour(tri, Z, levels=[level])
    segs = []
    for path in cs.get_paths():                  # raw vertices: to_polygons() simplifies
        v, codes = path.vertices, path.codes
        if codes is None:
            parts = [v]
        else:
            starts = np.flatnonzero(codes == path.MOVETO)
            parts = np.split(v, starts[1:])
        segs += [p for p in parts if len(p) > 2]
    plt.close(fig)
    return segs


def flame_surface(tri, Z, chi, T, Z_st):
    """Longest Z = Z_st line (the main flame), ordered from its base (lowest z)."""
    segs = iso_lines(tri, Z, Z_st)
    if not segs:
        return None
    seg = max(segs, key=lambda s: np.sum(np.linalg.norm(np.diff(s, axis=0), axis=1)))
    if seg[0, 1] > seg[-1, 1]:
        seg = seg[::-1]
    r, z = seg[:, 0], seg[:, 1]
    s_f = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(r), np.diff(z)))])
    pts = np.column_stack([r, z])
    chi_s = LinearNDInterpolator(tri.delaunay, chi)(pts)
    T_s = LinearNDInterpolator(tri.delaunay, T)(pts)
    return dict(r=r, z=z, s=s_f, chi=chi_s, T=T_s)


def summarise(t, fs, ref):
    ratio = fs["chi"] / ref["chi_q"]
    ds = np.gradient(fs["s"])
    ok = np.isfinite(ratio)
    above = ok & (ratio > 1)
    # base length over which ratio > 1 without interruption (lift-off indicator)
    first_ok = np.argmax(ratio <= 1) if np.any(ratio[ok] <= 1) else len(ratio)
    base_ext = fs["s"][first_ok - 1] if first_ok > 0 and above[0] else 0.0
    return dict(
        time=t,
        flame_length_m=round(float(fs["s"][-1]), 4),
        z_tip_m=round(float(np.nanmax(fs["z"])), 4),
        chi_st_min=float(np.nanmin(fs["chi"])), chi_st_median=float(np.nanmedian(fs["chi"])),
        chi_st_max=float(np.nanmax(fs["chi"])),
        ratio_max=float(np.nanmax(ratio)),
        frac_length_ratio_gt1=float(np.sum(ds[above]) / np.sum(ds[ok])),
        base_length_ratio_gt1_m=round(float(base_ext), 4),
        a_eq_median=float(ref["a_q"] * np.nanmedian(ratio)),
        a_eq_max=float(ref["a_q"] * np.nanmax(ratio)),
        T_st_median=float(np.nanmedian(fs["T"])),
    )


# --------------------------------------------------------------------------- figures
def plot_map(path, tri, T, fs, ref, title):
    ratio = fs["chi"] / ref["chi_q"]
    lr = np.log10(np.clip(ratio, 1e-3, 1e3))
    fig, ax = plt.subplots(figsize=(4.2, 7.0), constrained_layout=True)
    tp = ax.tripcolor(tri, T, shading="gouraud", cmap="Greys", vmin=300, vmax=2300)
    pts = np.column_stack([fs["r"], fs["z"]])
    lc = LineCollection(np.stack([pts[:-1], pts[1:]], axis=1), cmap="RdBu_r",
                        norm=TwoSlopeNorm(vcenter=0.0, vmin=-3, vmax=3), linewidths=2.5)
    lc.set_array(0.5 * (lr[:-1] + lr[1:]))
    ax.add_collection(lc)
    z_top = max(0.1, 1.15 * float(np.nanmax(fs["z"])))      # zoom to the flame
    ax.set_xlim(0, max(0.04, 1.4 * float(np.nanmax(fs["r"])), z_top / 4))
    ax.set_ylim(0, z_top)
    ax.set_aspect("equal")
    ax.set_xlabel("r (m)")
    ax.set_ylabel("z (m)")
    ax.set_title(title, fontsize=9)
    fig.colorbar(tp, ax=ax, label="T (K)", shrink=0.6, location="right")
    cb = fig.colorbar(lc, ax=ax, shrink=0.6, location="right",
                      label=r"$\log_{10}(\tilde\chi_{st}/\chi_{st,q})$  (> 0: extinction likely)")
    cb.ax.axhline(0, color="k", lw=0.8)
    fig.savefig(path, dpi=200)
    plt.close(fig)


def plot_ratio_vs_s(path, profiles, ref, title):
    fig, ax = plt.subplots(figsize=(6, 4), constrained_layout=True)
    ts = [t for t, _ in profiles]
    cmap = plt.get_cmap("viridis")
    for i, (t, fs) in enumerate(profiles):
        ax.semilogy(fs["s"], fs["chi"] / ref["chi_q"], lw=1.2,
                    color=cmap(i / max(1, len(ts) - 1)), label=f"{t:g} s")
    ax.axhline(1.0, color="k", lw=1.0, ls="--")
    ax.text(0.99, 1.08, "extinction limit", transform=ax.get_yaxis_transform(),
            ha="right", va="bottom", fontsize=8)
    ax.set_xlabel("arc length along $Z = Z_{st}$ from the flame base (m)")
    ax.set_ylabel(r"$\tilde\chi_{st}/\chi_{st,q}$")
    ax.set_title(title, fontsize=9)
    ax.grid(True, which="major", color="0.9", lw=0.6)
    ax.legend(fontsize=7, ncol=2, title="time", title_fontsize=7, frameon=False)
    fig.savefig(path, dpi=200)
    plt.close(fig)


# --------------------------------------------------------------------------- driver
def analyse(case, times=None, out=None):
    case = Path(case).resolve()
    ref = cantera_reference(CANTERA_CASE[case.name])
    Y_ox = oxidizer_O2(case)
    Z_st = (Y_ox / S_STOICH) / (1 + Y_ox / S_STOICH)
    print(f"{case.name}: Z_st = {Z_st:.4f} (Cantera {ref['Z_st']:.4f}), "
          f"chi_st,q = {ref['chi_q']:.2f} 1/s, a_q = {ref['a_q']:.1f} 1/s")
    out = Path(out) if out else HERE / "output" / case.name
    out.mkdir(parents=True, exist_ok=True)

    r, z = cell_centres(case)
    tri = triangulation(r, z)
    n = len(r)
    rows, profiles = [], []
    for t, d in write_times(case):
        if times and not any(abs(t - x) < 1e-9 for x in times):
            continue
        Z = read_internal(d / "Z", n)
        chi = read_internal(d / "chi", n)
        T = read_internal(d / "T", n)
        fs = flame_surface(tri, Z, chi, T, Z_st)
        if fs is None:
            print(f"  t = {t:g} s: no Z_st line")
            continue
        s = summarise(t, fs, ref)
        rows.append(s)
        profiles.append((t, fs))
        with open(out / f"flame_surface_t{t:g}.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["s_m", "r_m", "z_m", "chi_st", "ratio", "T_K"])
            for k in range(len(fs["s"])):
                w.writerow([f"{fs['s'][k]:.5f}", f"{fs['r'][k]:.5f}", f"{fs['z'][k]:.5f}",
                            f"{fs['chi'][k]:.4g}", f"{fs['chi'][k] / ref['chi_q']:.4g}",
                            f"{fs['T'][k]:.1f}"])
        plot_map(out / f"risk_map_t{t:g}.png", tri, T, fs, ref,
                 f"{case.name.replace('battery_flames_2D_', '')}, t = {t:g} s")
        print(f"  t = {t:5g} s: flame {s['flame_length_m']:.3f} m, chi_st {s['chi_st_min']:.3g}"
              f"–{s['chi_st_max']:.3g} 1/s, max ratio {s['ratio_max']:.3g}, "
              f"length with ratio>1 {100 * s['frac_length_ratio_gt1']:.0f} %")
    if not rows:
        print("no write times with Z and chi")
        return []
    with open(out / "summary.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    plot_ratio_vs_s(out / "ratio_vs_arclength.png", profiles, ref,
                    f"{case.name.replace('battery_flames_2D_', '')}: "
                    rf"$\chi_{{st,q}}$ = {ref['chi_q']:.3g} 1/s")
    print(f"-> {out}")
    return rows


# --------------------------------------------------------------------------- self-test
def selftest():
    """Synthetic jet on a 2-D grid with an analytic Z field; checks the Z_st line,
    the interpolated chi and the summary against known values."""
    import tempfile
    nr, nz = 120, 300
    r1 = (np.arange(nr) + 0.5) * 1e-3
    z1 = (np.arange(nz) + 0.5) * 2e-3
    R, Zc = np.meshgrid(r1, z1)
    rr, zz = R.ravel(), Zc.ravel()
    width = 0.01 + 0.1 * zz                                  # spreading jet
    Zf = np.exp(-(rr / width) ** 2)                          # Gaussian mixture fraction
    D = 1e-3
    gradsq = (2 * rr / width ** 2 * Zf) ** 2                 # |dZ/dr|^2 (axial part neglected)
    chi = 2 * D * gradsq
    Z_st = 0.207
    tri = triangulation(rr, zz)
    fs = flame_surface(tri, Zf, chi, np.full_like(zz, 1500.0), Z_st)
    # exact: on Z = Z_st, r = width*sqrt(-ln Z_st), chi = 2D (2 sqrt(-ln Zst) Zst / width)^2
    w_exact = fs["r"] / np.sqrt(-np.log(Z_st))
    chi_exact = 2 * D * (2 * np.sqrt(-np.log(Z_st)) * Z_st / w_exact) ** 2
    err_r = np.nanmax(np.abs(fs["r"] - np.sqrt(-np.log(Z_st)) * (0.01 + 0.1 * fs["z"])))
    inner = (fs["z"] > 0.01) & (fs["z"] < 0.58)
    err_chi = np.nanmax(np.abs(fs["chi"][inner] / chi_exact[inner] - 1))
    ref = dict(chi_q=float(np.nanmedian(fs["chi"])), a_q=100.0, Z_st=Z_st)
    s = summarise(1.0, fs, ref)
    print(f"selftest: {len(fs['r'])} points, max |r - r_exact| = {err_r * 1e3:.3f} mm, "
          f"max chi rel. error = {100 * err_chi:.2f} %, "
          f"fraction ratio>1 = {s['frac_length_ratio_gt1']:.2f} (expect about 0.5)")
    assert err_r < 1e-3 and err_chi < 0.05 and 0.3 < s["frac_length_ratio_gt1"] < 0.7
    with tempfile.TemporaryDirectory() as d:
        plot_map(Path(d) / "m.png", tri, np.full_like(zz, 1500.0), fs, ref, "selftest")
        plot_ratio_vs_s(Path(d) / "p.png", [(1.0, fs)], ref, "selftest")
    print("selftest passed")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("case", nargs="?")
    ap.add_argument("--times", help="comma-separated write times (default: all)")
    ap.add_argument("--out")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
    elif a.case:
        analyse(a.case, [float(x) for x in a.times.split(",")] if a.times else None, a.out)
    else:
        ap.error("give a case directory or --selftest")
