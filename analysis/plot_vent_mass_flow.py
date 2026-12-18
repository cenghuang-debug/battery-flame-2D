#!/usr/bin/env python3
"""
Figure 2 of the paper: vent-gas mass flow rate of the NCA100 cell against time, as used
at the vent boundary of the CFD model (from Kim et al. 2021, J Power Sources 489:229496).

Input : CO2_sweep/battery_flames_2D_NCA100_CO2_045/0.org/mfr_NCA100.dat
        (OpenFOAM table, kg/s for the 5° wedge; the full cell is 360/5 = 72 times this)
Output: <out>/<name>.png and .pdf (default analysis/output/fig2_vent_mass_flow)

Usage : python plot_vent_mass_flow.py [--out DIR] [--name NAME]
"""
import argparse
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.ticker import AutoMinorLocator, FormatStrFormatter, MultipleLocator
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "CO2_sweep" / "battery_flames_2D_NCA100_CO2_045" / "0.org" / "mfr_NCA100.dat"
WEDGE_TO_FULL = 360.0 / 5.0
W_GAS = 23.0e-3                                   # kg/mol, NCA100 surrogate


def read_table(path):
    pairs = re.findall(r"\(\s*([-\d.eE+]+)\s+([-\d.eE+]+)\s*\)", path.read_text())
    d = np.array([[float(t), float(m)] for t, m in pairs])
    return d[:, 0], d[:, 1] * WEDGE_TO_FULL       # s, kg/s (full cell)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "analysis" / "output"))
    ap.add_argument("--name", default="fig2_vent_mass_flow")
    args = ap.parse_args()

    t, m = read_table(TABLE)
    total = np.trapezoid(m, t) if hasattr(np, "trapezoid") else np.trapz(m, t)
    i = int(np.argmax(m))
    t_end = t[np.nonzero(m)[0][-1] + 1] if np.nonzero(m)[0][-1] + 1 < len(t) else t[-1]

    # Style: Arial, boxed axes, inward ticks on all sides with
    # minor ticks, light grid, NCA100 as black solid line, units in brackets.
    arial = Path("/mnt/c/Windows/Fonts/arial.ttf")
    if arial.exists():
        font_manager.fontManager.addfont(str(arial))
        plt.rcParams["font.family"] = "Arial"
    plt.rcParams.update({"font.size": 14, "mathtext.default": "regular"})
    fig, ax = plt.subplots(figsize=(5.5, 4.1), constrained_layout=True)
    ax.plot(t, m, color="k", ls="-", lw=2.0)
    ax.set_xlim(0, 18)
    ax.set_ylim(0, 0.004)
    ax.set_xlabel("time [s]")
    ax.set_ylabel("Mass flow rate [kg/s]")
    ax.yaxis.set_major_locator(MultipleLocator(0.001))
    ax.xaxis.set_major_locator(MultipleLocator(5))
    ax.yaxis.set_major_formatter(FormatStrFormatter("%.3f"))
    ax.xaxis.set_minor_locator(AutoMinorLocator())
    ax.yaxis.set_minor_locator(AutoMinorLocator())
    ax.tick_params(which="both", direction="in", top=True, right=True)
    ax.tick_params(which="major", length=6)
    ax.tick_params(which="minor", length=3)
    ax.grid(True, which="major", color="#e0e0e0", lw=0.8)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(out / f"{args.name}.{ext}", dpi=300, facecolor="white")
    print("written", out / f"{args.name}.png",
          f"peak {1e3*m[i]:.2f} g/s at {t[i]} s, end {t_end} s, total {1e3*total:.2f} g")


if __name__ == "__main__":
    main()
