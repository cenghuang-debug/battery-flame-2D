#!/usr/bin/env python3
"""
Figure for the vent-gas extinction study.

(a) critical CO2 mole fraction in the oxidiser vs. global strain rate, six
    vent gases; solid = vent gas at 300 K, dashed/open = vent gas at its CFD
    vent temperature; 45 % CO₂, the nominal level of the FSS Code design quantity.
(b) critical CO2 at a_ref = 80 1/s per case, 300 K vs. hot vent gas.

Cases listed in PENDING are drawn as a lower bound (arrow) until rerun.

Input : ../results/vent_gas.csv, ../results/vent_gas_hot.csv (+ vent_gas_hot_rerun.csv)
Output: ../figures/vent_gas_extinction.png and .pdf

With argument "rad": optically thin radiation sets
Input : ../results/vent_gas_rad.csv, ../results/vent_gas_hot_rad.csv
Output: ../figures/vent_gas_extinction_rad.png and .pdf

With "--single": one-panel manuscript version (Figure 4): only the
bars at a_ref (former panel b); the strain dependence stays in Table 4. Same style as Figures 2-3
(Arial, inward ticks, no panel title).
"""

import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
RES, FIG = ROOT / "results", ROOT / "figures"

ORDER = ["LCO", "NMC", "LFP", "NCA100", "NCA50", "NCA25"]
# Validated categorical slots 1-6 (dataviz palette, light). Several are below
# 3:1 contrast -> distinct markers, legend and value labels.
COL = dict(zip(ORDER, ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]))
MARK = dict(zip(ORDER, ["o", "s", "^", "D", "v", "P"]))
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
A_REF, SOLAS = 80.0, 45.0
PENDING = {}     # case_id -> lower bound (%), drawn as ">= value" until rerun

T_VENT = json.loads((ROOT / "cases" / "vent_gas_compositions.json").read_text())["_T_vent_K"]


def load(fname, extra=()):
    """Read a result set; files in `extra` (reruns) override cases by case_id."""
    rows = {}
    for f in (fname, *extra):
        if (RES / f).exists():
            with open(RES / f) as fh:
                rows.update({r["case_id"]: r for r in csv.DictReader(fh)})
    d = {}
    if True:
        for r in rows.values():
            name, a = r["case_id"].split("_")[0], float(r["a"])
            if r["case_id"] in PENDING:
                d.setdefault(name, {})[a] = (PENDING[r["case_id"]], True)
            elif r["status"] == "ok":
                d.setdefault(name, {})[a] = (100 * float(r["X_crit"]), False)
    return d


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(TEXT2)
    ax.tick_params(colors=TEXT2, labelcolor=TEXT)


def plot_single(cold, hot, out, name):
    """One-panel Figure 4: critical CO2 at a_ref, 300 K vs. vent temperature."""
    from matplotlib import font_manager
    from matplotlib.patches import Patch
    from matplotlib.ticker import AutoMinorLocator, MultipleLocator
    arial = Path("/mnt/c/Windows/Fonts/arial.ttf")
    if arial.exists():
        font_manager.fontManager.addfont(str(arial))
        plt.rcParams["font.family"] = "Arial"
    plt.rcParams.update({"font.size": 14, "mathtext.default": "regular", "hatch.linewidth": 1.0})
    fig, ax = plt.subplots(figsize=(6.4, 5.6), constrained_layout=True)
    names = sorted(ORDER, key=lambda n: hot.get(n, cold[n])[A_REF][0])
    h = 0.38
    for i, n in enumerate(names):
        vc = cold[n][A_REF][0]
        ax.barh(i - h / 2 - 0.02, vc, height=h, color="0.70", edgecolor="0.35", lw=1.0)
        ax.text(54.6, i - h / 2 - 0.02, f"{vc:.1f}", va="center", ha="right", fontsize=11)
        if n in hot and A_REF in hot[n]:
            vh, lower = hot[n][A_REF]
            ax.barh(i + h / 2 + 0.02, vh, height=h, color="white", edgecolor="k",
                    hatch="///", lw=1.0)
            ax.text(54.6, i + h / 2 + 0.02, ("> " if lower else "") + f"{vh:.1f}",
                    va="center", ha="right", fontsize=11)
    ax.axvline(SOLAS, color="k", lw=1.2, ls="--")
    ax.text(SOLAS - 0.5, len(names) - 0.35, "45 % CO$_2$", ha="right", va="center", fontsize=12)
    ax.set_yticks(range(len(names)), [f"{n}\n({T_VENT[n]} K)" for n in names])
    ax.set_xlim(0, 55)
    ax.set_ylim(-0.6, len(names) - 0.05)
    ax.xaxis.set_major_locator(MultipleLocator(10))
    ax.xaxis.set_minor_locator(AutoMinorLocator())
    ax.tick_params(which="both", direction="in", top=True, right=True)
    ax.tick_params(axis="y", which="both", length=0)
    ax.set_xlabel("Critical CO$_2$ mole fraction in oxidiser [%]")
    handles = [Patch(facecolor="0.70", edgecolor="0.35", label="vent gas at 300 K"),
               Patch(facecolor="white", edgecolor="k", hatch="///",
                     label="vent gas at vent temperature")]
    ax.legend(handles=handles, frameon=False, loc="upper center", bbox_to_anchor=(0.5, 1.13),
              ncol=1, fontsize=12)
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(out / f"{name}.{ext}", dpi=300, facecolor="white")
    print("written", out / f"{name}.png (single panel)")


def main():
    rad = len(sys.argv) > 1 and sys.argv[1] == "rad"
    # optional: --out <dir> [--name <name>] (default ../figures/vent_gas_extinction[_rad])
    argv = sys.argv
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else FIG
    if rad:
        cold, hot = load("vent_gas_rad.csv"), load("vent_gas_hot_rad.csv")
    else:
        cold = load("vent_gas.csv")
        hot = load("vent_gas_hot.csv", extra=("vent_gas_hot_rerun.csv",))
    suffix = "_rad" if rad else ""
    if "--single" in argv:
        name = argv[argv.index("--name") + 1] if "--name" in argv else f"vent_gas_extinction{suffix}_single"
        plot_single(cold, hot, out, name)
        return
    plt.rcParams.update({"font.size": 10})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 5.0), constrained_layout=True,
                                   gridspec_kw=dict(width_ratios=[1.15, 1]))

    # (a) critical CO2 vs strain
    ax1.axhline(SOLAS, color=TEXT, lw=1.2, ls="--")
    ax1.text(310, SOLAS, "45 %\nCO$_2$", va="center", ha="left", color=TEXT, fontsize=9)
    for n in ORDER:
        for d, ls, filled in ((cold, "-", True), (hot, (0, (4, 2)), False)):
            if n not in d:
                continue
            a = sorted(d[n])
            x = [d[n][k][0] for k in a]
            ax1.plot(a, x, color=COL[n], lw=2 if filled else 1.6, ls=ls, marker=MARK[n],
                     ms=8 if filled else 7, mfc=COL[n] if filled else "white",
                     mec="white" if filled else COL[n], mew=1.5,
                     label=n if filled else None)
            for k in a:
                if d[n][k][1]:
                    ax1.annotate("", xy=(k, d[n][k][0] + 3), xytext=(k, d[n][k][0]),
                                 arrowprops=dict(arrowstyle="->", color=COL[n], lw=1.5))
    ax1.plot([], [], color=TEXT2, lw=2, marker="o", mec="white", label="vent gas 300 K")
    ax1.plot([], [], color=TEXT2, lw=1.6, ls=(0, (4, 2)), marker="o", mfc="white",
             mec=TEXT2, label="vent gas at vent temperature")
    ax1.axvline(A_REF, color=TEXT2, lw=1, ls=":")
    ax1.text(A_REF * 1.02, 56, "$a_{ref}$", color=TEXT2, fontsize=9)
    ax1.set_xscale("log")
    ax1.set_xticks([80, 100, 150, 200, 300])
    ax1.get_xaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
    ax1.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax1.set_xlim(72, 330)
    ax1.set_ylim(10, 58)
    ax1.grid(True, color=GRID, lw=0.8)
    ax1.set_xlabel(r"global strain rate $a = 4|V_O|/L$ (1/s)", color=TEXT)
    ax1.set_ylabel("critical CO$_2$ mole fraction in oxidiser (%)", color=TEXT)
    ax1.set_title("(a) extinction limit vs. strain rate"
                  + (", with radiation" if rad else ""), loc="left", color=TEXT)
    ax1.legend(frameon=False, fontsize=8.5, loc="lower left", labelcolor=TEXT, ncol=2)
    style(ax1)

    # (b) paired bars at a_ref, sorted by the hot value
    names = sorted(ORDER, key=lambda n: hot.get(n, cold[n])[A_REF][0])
    h = 0.38
    for i, n in enumerate(names):
        vc = cold[n][A_REF][0]
        ax2.barh(i - h / 2 - 0.02, vc, height=h, color=COL[n], edgecolor=COL[n], lw=1.5)
        ax2.text(56.5, i - h / 2 - 0.02, f"{vc:.1f}", va="center", ha="right",
                 color=TEXT, fontsize=8.5)
        if n in hot and A_REF in hot[n]:
            vh, lower = hot[n][A_REF]
            ax2.barh(i + h / 2 + 0.02, vh, height=h, color="white", edgecolor=COL[n],
                     hatch="///", lw=1.5)
            ax2.text(56.5, i + h / 2 + 0.02, ("> " if lower else "") + f"{vh:.1f}",
                     va="center", ha="right", color=TEXT, fontsize=8.5)
    ax2.axvline(SOLAS, color=TEXT, lw=1.2, ls="--")
    ax2.text(SOLAS, len(names) - 0.45, " 45 % CO$_2$", color=TEXT, fontsize=9, va="bottom")
    ax2.set_yticks(range(len(names)), [f"{n}\n{T_VENT[n]} K" for n in names])
    ax2.set_xlim(0, 57)
    ax2.set_xticks([0, 10, 20, 30, 40, 50])
    ax2.set_ylim(-0.6, len(names) - 0.05)
    ax2.grid(True, axis="x", color=GRID, lw=0.8)
    ax2.set_axisbelow(True)
    ax2.set_xlabel("critical CO$_2$ at $a_{ref}$ = 80 1/s (%)", color=TEXT)
    ax2.set_title("(b) solid: 300 K   hatched: vent temperature", loc="left", color=TEXT)
    style(ax2)

    name = argv[argv.index("--name") + 1] if "--name" in argv else f"vent_gas_extinction{suffix}"
    out.mkdir(parents=True, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(out / f"{name}.{ext}", dpi=300, facecolor="white")
    print("written", out / f"{name}.png")


if __name__ == "__main__":
    main()
