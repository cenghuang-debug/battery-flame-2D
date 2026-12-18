#!/usr/bin/env python3
"""
Figure for the CH4 cup-burner validation.

(a) critical agent fraction vs. global strain rate, N2 and CO2, with the
    measured cup-burner MEC (band = measurement uncertainty) and a_ref.
(b) ratio R(a) = X_crit,CO2 / X_crit,N2 vs. strain, with the measured 0.606.

Input : ../results/ch4_validation.csv, ../results/ch4_n2_calibration.csv,
        ../results/ch4_radiation.csv (optically thin radiation at a_ref, open symbols)
Output: ../figures/ch4_validation.png and .pdf, or <dir>/<name>.png/.pdf with
        python plot_ch4_validation.py --out <dir> [--name <name>] [--single]

--single: one-panel version for the manuscript (Figure 3): panel (b)
dropped, no annotation box, arrows for the radiation shift at a_ref, Arial, inward ticks (same style
as the vent mass flow figure).
"""

import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import AutoMinorLocator, MultipleLocator, NullLocator, ScalarFormatter

ROOT = Path(__file__).resolve().parent.parent
RES, FIG = ROOT / "results", ROOT / "figures"

# Validated categorical slots 1-2 (dataviz palette, light mode); orange is
# below 3:1 contrast, so every series is also direct-labelled and has its
# own marker shape.
COL = {"N2": "#257de0", "CO2": "#f47230"}
MARK = {"N2": "o", "CO2": "s"}
NAME = {"N2": "N$_2$", "CO2": "CO$_2$"}
MEC = {"N2": (0.259, 0.010), "CO2": (0.157, 0.006)}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
A_REF = 80.0


def load():
    d = {}
    for f, akey in (("ch4_validation.csv", "a_target"), ("ch4_n2_calibration.csv", "a")):
        with open(RES / f) as fh:
            for r in csv.DictReader(fh):
                d.setdefault(r["agent"], {})[float(r[akey])] = float(r["X_crit"])
    return {k: (np.array(sorted(v)), np.array([v[a] for a in sorted(v)])) for k, v in d.items()}


def load_rad():
    """Radiating runs at a_ref (optically thin): {agent: (a, X_crit)}."""
    with open(RES / "ch4_radiation.csv") as fh:
        return {r["agent"]: (float(r["a"]), float(r["X_crit"])) for r in csv.DictReader(fh)}


def style(ax):
    ax.set_xscale("log")
    ax.set_xticks([50, 60, 80, 100, 150, 200, 300])
    ax.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.grid(True, color=GRID, lw=0.8)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(TEXT2)
    ax.tick_params(colors=TEXT2, labelcolor=TEXT)
    ax.set_xlabel(r"global strain rate $a = 4|V_O|/L$ (1/s)", color=TEXT)


def plot_single(d, rad, out, name):
    """One-panel Figure 3 (manuscript version)."""
    arial = Path("/mnt/c/Windows/Fonts/arial.ttf")
    if arial.exists():
        font_manager.fontManager.addfont(str(arial))
        plt.rcParams["font.family"] = "Arial"
    plt.rcParams.update({"font.size": 14, "mathtext.default": "regular"})
    fig, ax = plt.subplots(figsize=(6.0, 4.6), constrained_layout=True)
    for ag in ("N2", "CO2"):
        a, x = d[ag]
        m, u = MEC[ag]
        ax.axhspan(100 * (m - u), 100 * (m + u), color=COL[ag], alpha=0.15, lw=0)
        ax.axhline(100 * m, color=COL[ag], lw=1, ls="--")
        ax.plot(a, 100 * x, color=COL[ag], lw=2, marker=MARK[ag], ms=7, mec=COL[ag])
        x0 = 100 * np.interp(A_REF, a, x)
        x1 = 100 * rad[ag][1]
        ax.plot([rad[ag][0]], [x1], ls="none", marker=MARK[ag], ms=9, mfc="white",
                mec=COL[ag], mew=2, zorder=5)
        xa = A_REF / 1.09            # arrow just left of a_ref: no radiation -> radiation
        ax.annotate("", xy=(xa, x1), xytext=(xa, x0),
                    arrowprops=dict(arrowstyle="-|>", color="k", lw=1.3, mutation_scale=9,
                                    shrinkA=0, shrinkB=0))
        dy = 1.2 if ag == "N2" else -1.4
        xl = 150 if ag == "N2" else 120
        ax.text(xl, 100 * np.interp(xl, a, x) + dy, NAME[ag], color=COL[ag], ha="left",
                va="bottom" if dy > 0 else "top", fontsize=14)
    ax.axvline(A_REF, color="0.6", lw=1, ls=":", zorder=0)
    ax.text(A_REF * 1.02, 32.6, r"$\mathit{a}_{ref}$", ha="left", va="center", fontsize=13)
    ax.set_xscale("log")
    ax.set_xlim(45, 320)
    ax.set_xticks([50, 60, 80, 100, 150, 200, 300])
    ax.xaxis.set_major_formatter(ScalarFormatter())
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_ylim(0, 35)
    ax.yaxis.set_major_locator(MultipleLocator(5))
    ax.yaxis.set_minor_locator(AutoMinorLocator())
    ax.tick_params(which="both", direction="in", top=True, right=True)
    ax.set_xlabel(r"Global strain rate $\mathit{a}$ [s$^{-1}$]")
    ax.set_ylabel("Critical mole fraction in oxidiser [%]")
    handles = [Line2D([], [], color="k", marker="o", ms=7, lw=2, label="without radiation"),
               Line2D([], [], color="k", marker="o", ms=9, mfc="white", mew=2, ls="none",
                      label="with radiation"),
               Patch(facecolor="0.85", edgecolor="0.4", ls="--", label="cup-burner MEC")]
    ax.legend(handles=handles, frameon=False, loc="upper right", fontsize=12)
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(out / f"{name}.{ext}", dpi=300, facecolor="white")
    print("written", out / f"{name}.png (single panel)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(FIG), help="output directory")
    ap.add_argument("--name", default="ch4_validation", help="file name without extension")
    ap.add_argument("--single", action="store_true", help="one-panel manuscript version")
    args = ap.parse_args()
    d = load()
    rad = load_rad()
    if args.single:
        plot_single(d, rad, Path(args.out), args.name)
        return
    plt.rcParams.update({"font.size": 10})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4.2), constrained_layout=True)

    # (a) critical fraction
    for ag in ("N2", "CO2"):
        a, x = d[ag]
        m, u = MEC[ag]
        ax1.axhspan(100 * (m - u), 100 * (m + u), color=COL[ag], alpha=0.12, lw=0)
        ax1.axhline(100 * m, color=COL[ag], lw=1, ls="--")
        ax1.plot(a, 100 * x, color=COL[ag], lw=2, marker=MARK[ag], ms=8,
                 mec="white", mew=1.5, label=f"{NAME[ag]}, no radiation")
        ar, xr = rad[ag]
        ax1.plot([ar], [100 * xr], ls="none", marker=MARK[ag], ms=9, mfc="white",
                 mec=COL[ag], mew=2, label=f"{NAME[ag]}, with radiation")
        ax1.text(305, 100 * m, f"{NAME[ag]} cup burner\n{100*m:.1f} %",
                 va="center", ha="left", color=TEXT, fontsize=9)
        ax1.text(a[-1] * 0.97, 100 * x[-1] - 1.2, f"{NAME[ag]}", ha="right",
                 va="top", color=TEXT, fontsize=9)
    ax1.axvline(A_REF, color=TEXT2, lw=1, ls=":")
    aN, xN = d["N2"]
    aC, xC = d["CO2"]
    x_pred = np.interp(A_REF, aC, xC)
    x_rad = rad["CO2"][1]
    ax1.annotate(f"$a_{{ref}}$ = {A_REF:.0f} 1/s\nCO$_2$ predicted {100*x_rad:.1f} % "
                 f"(radiation)\n{100*x_pred:.1f} % (no radiation)",
                 xy=(A_REF, 100 * x_rad), xytext=(50, 5),
                 color=TEXT, fontsize=9,
                 arrowprops=dict(arrowstyle="-", color=TEXT2, lw=0.8))
    ax1.set_ylabel("critical agent mole fraction in oxidiser (%)", color=TEXT)
    ax1.set_ylim(0, 40)
    ax1.set_xlim(45, 320)
    style(ax1)
    ax1.legend(frameon=False, loc="upper right", labelcolor=TEXT)
    ax1.set_title("(a) CH$_4$ counterflow extinction limit", loc="left", color=TEXT)

    # (b) ratio
    common = sorted(set(aN) & set(aC))
    R = [np.interp(a, aC, xC) / np.interp(a, aN, xN) for a in common]
    ax2.axhline(0.606, color=TEXT2, lw=1, ls="--")
    ax2.text(310, 0.606, "cup burner\n0.606", va="center", ha="left", color=TEXT, fontsize=9)
    ax2.plot(common, R, color=TEXT, lw=2, marker="D", ms=7, mec="white", mew=1.5,
             label="no radiation")
    R_rad = rad["CO2"][1] / rad["N2"][1]
    ax2.plot([rad["CO2"][0]], [R_rad], ls="none", marker="D", ms=8, mfc="white", mec=TEXT,
             mew=2, label=f"with radiation ({R_rad:.3f})")
    ax2.legend(frameon=False, loc="upper right", labelcolor=TEXT)
    ax2.axvline(A_REF, color=TEXT2, lw=1, ls=":")
    ax2.set_ylabel(r"$R = X_{\mathrm{crit,CO_2}} / X_{\mathrm{crit,N_2}}$", color=TEXT)
    ax2.set_ylim(0.55, 0.70)
    ax2.set_xlim(45, 320)
    style(ax2)
    ax2.set_title("(b) relative effectiveness of CO$_2$ vs N$_2$", loc="left", color=TEXT)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(out / f"{args.name}.{ext}", dpi=300, facecolor="white")
    print("written", out / f"{args.name}.png",
          f"CO2 at a_ref: {100*x_pred:.2f} % (no rad), {100*x_rad:.2f} % (rad); R_rad {R_rad:.3f}")


if __name__ == "__main__":
    main()
