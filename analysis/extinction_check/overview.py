#!/usr/bin/env python3
"""
Two-case overview of the extinction check, 0 % and 45 % CO2.

(a, b) maps of the flame base: mixture fraction Z (grey; a mixing quantity, used instead of
       T because the EDM T is that of a flame forced to burn), the flame surface Z = Z_st
       (thin black where chi_st/chi_st,q < 1, thick red where > 1).
(c)    ratio chi_st/chi_st,q against height along the whole flame, red band = extinction likely.
(d)    maximum ratio on the flame surface against time (from output/<case>/summary.csv).

Usage: python overview.py [--t000 6] [--t045 6] [--zoom 0.15] [--out output/overview.png]
"""

import argparse
import csv
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import risk_map as rm
from foam_io import read_internal

HERE = Path(__file__).resolve().parent
CASES = [("battery_flames_2D_NCA100_CO2_000", "0 % CO₂", "#1f4e9c"),
         ("battery_flames_2D_NCA100_CO2_045", "45 % CO₂", "#c2410c")]
RED = "#d62728"
BAND = dict(color=RED, alpha=0.10, lw=0)


def load(name, t):
    case = HERE / "data" / name
    ref = rm.cantera_reference(rm.CANTERA_CASE[name])
    Y = rm.oxidizer_O2(case)
    Z_st = (Y / rm.S_STOICH) / (1 + Y / rm.S_STOICH)
    r, z = rm.cell_centres(case)
    tri = rm.triangulation(r, z)
    d = case / f"{t:g}"
    Z, chi, T = (read_internal(d / f, len(r)) for f in ("Z", "chi", "T"))
    return tri, Z, rm.flame_surface(tri, Z, chi, T, Z_st), ref, Z_st


def summary(name):
    p = HERE / "output" / name / "summary.csv"
    if not p.exists():
        return None
    rows = list(csv.DictReader(open(p)))
    return (np.array([float(r["time"]) for r in rows]),
            np.array([float(r["ratio_max"]) for r in rows]))


def segments_over(mask):
    """index ranges [i0, i1] of consecutive True values"""
    idx = np.flatnonzero(np.diff(np.r_[0, mask.astype(int), 0]))
    return list(zip(idx[::2], idx[1::2]))


def main(times, zoom, out):
    data = [load(name, t) for (name, _, _), t in zip(CASES, times)]
    r_max = zoom / 3

    fig = plt.figure(figsize=(11, 6.2), constrained_layout=True)
    gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 2.2], height_ratios=[1, 1])
    maps = []
    for k, ((name, lab, _), t, (tri, Z, fs, ref, Z_st)) in enumerate(zip(CASES, times, data)):
        ax = fig.add_subplot(gs[:, k])
        zp = ax.tripcolor(tri, Z, shading="gouraud", cmap="Greys", vmin=0, vmax=1)
        ratio = fs["chi"] / ref["chi_q"]
        ax.plot(fs["r"], fs["z"], color="k", lw=1)
        over = ratio > 1
        for i0, i1 in segments_over(over):
            ax.plot(fs["r"][i0:i1], fs["z"][i0:i1], color=RED, lw=4, solid_capstyle="butt")
        L_over = sum(fs["s"][min(i1, len(over) - 1)] - fs["s"][i0]
                     for i0, i1 in segments_over(over))
        if L_over > 2e-3:
            zo = fs["z"][over].max()
            ax.annotate(f"ratio > 1\nup to z = {100 * zo:.0f} cm",
                        xy=(fs["r"][over][-1], zo), xytext=(0.75 * r_max, 0.92 * zoom),
                        fontsize=8, color=RED, ha="center",
                        arrowprops=dict(arrowstyle="->", color=RED, lw=0.8))
        elif over.any():
            ax.text(0.75 * r_max, 0.92 * zoom,
                    f"ratio < 1 except\n{1000 * L_over:.1f} mm at\nthe vent corner",
                    fontsize=8, ha="center", color="k")
        else:
            ax.text(0.75 * r_max, 0.92 * zoom, "ratio < 1\neverywhere", fontsize=8,
                    ha="center", color="k")
        ax.set_xlim(0, r_max)
        ax.set_ylim(0, zoom)
        ax.set_aspect("equal")
        ax.set_xticks([0, round(r_max / 2, 3)])
        ax.set_xlabel("r (m)")
        if k == 0:
            ax.set_ylabel("z (m)")
        ax.set_title(f"({'ab'[k]}) {lab}, t = {t:g} s\nflame base", fontsize=9)
        maps.append(ax)
    fig.colorbar(zp, ax=maps, shrink=0.8, location="bottom", pad=0.02,
                 label="mixture fraction Z  (line: Z = Z$_{st}$; red: ratio > 1)")

    ax = fig.add_subplot(gs[0, 2])
    for (name, lab, col), t, (_, _, fs, ref, _) in zip(CASES, times, data):
        ax.semilogx(fs["chi"] / ref["chi_q"], fs["z"], color=col, lw=2,
                    label=rf"{lab}, t = {t:g} s ($\chi_{{st,q}}$ = {ref['chi_q']:.3g} 1/s)")
    ax.axvspan(1, 1e3, **BAND)
    ax.axvline(1, color=RED, lw=1)
    ax.axhline(zoom, color="0.6", ls=":", lw=0.8)
    ax.text(1.3, 0.97, "extinction likely", va="top", color=RED, fontsize=8,
            transform=ax.get_xaxis_transform())
    ax.set_xlim(1e-4, 3e2)
    ax.set_ylim(bottom=0)
    ax.set_xlabel(r"$\tilde\chi_{st}/\chi_{st,q}$ on the flame surface")
    ax.set_ylabel("z (m)")
    ax.grid(True, color="0.9", lw=0.6)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.set_title("(c) ratio along the whole flame (dotted: top of the maps)", fontsize=9)

    ax = fig.add_subplot(gs[1, 2])
    for name, lab, col in CASES:
        s = summary(name)
        if s is not None:
            ax.semilogy(*s, "o-", color=col, lw=1.5, ms=4, label=lab)
    ax.axhspan(1, 1e3, **BAND)
    ax.axhline(1, color=RED, lw=1)
    ax.set_ylim(3e-3, 2e2)
    ax.set_xlabel("time (s)")
    ax.set_ylabel(r"max $\tilde\chi_{st}/\chi_{st,q}$")
    ax.grid(True, color="0.9", lw=0.6)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    ax.set_title("(d) maximum ratio on the flame surface (at its base)", fontsize=9)

    fig.savefig(out, dpi=170)
    print(f"-> {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--t000", type=float, default=6.0)
    ap.add_argument("--t045", type=float, default=6.0)
    ap.add_argument("--zoom", type=float, default=0.15, help="height of the maps (m)")
    ap.add_argument("--out", default=str(HERE / "output" / "overview.png"))
    a = ap.parse_args()
    main([a.t000, a.t045], a.zoom, a.out)
