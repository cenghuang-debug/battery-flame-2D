#!/usr/bin/env python3
"""
CH4 validation: critical agent (N2, CO2) fraction for extinction of a CH4/air
counterflow diffusion flame, compared with cup-burner MEC data.

Setup
- Mechanism: San Diego 2016-12-14 (cantera_1D/mechanisms/sandiego20161214/).
- Fuel side: pure CH4, 300 K. Oxidizer side: air + agent, 300 K, 1 atm.
- Agent REPLACES air (cup-burner "standard method"):
      X_ox = (1 - X_a) * air + X_a * agent
- Strain rate: global strain of Seshadri & Williams (oxidizer side),
      a = (2|V_O|/L) * (1 + |V_F| sqrt(rho_F) / (|V_O| sqrt(rho_O)))
  With momentum-balanced streams (rho_F V_F^2 = rho_O V_O^2) this gives
      a = 4 |V_O| / L.
  Cantera's f.strain_rate('potential_flow_oxidizer') = sqrt(-Lambda/rho_O)
  is reported as well. It is a DIFFERENT definition (equivalent potential-flow
  strain from the radial pressure-gradient eigenvalue Lambda), and comes out
  at about 0.6 x the global value for these flames.
  (Hamins et al. 1994 used a = 2U/L with a liquid-pool fuel, i.e. V_F ~ 0,
  which is the same global formula.)
- Extinction: the flame is "burning" if T_max > T_BURN (default 1000 K).
  For each agent and strain rate the agent fraction is stepped up from 0
  until the flame goes out, then bisected to tolerance TOL. Each trial
  restarts from the last burning solution.
- Radiation: off by default (optically thin model with --radiation).

Reference data (Takahashi, Linteris & Katta 2007, Proc. Combust. Inst. 31,
Table 1, p. 4; doi:10.1016/j.proci.2006.08.112), CH4 cup burner, agent replacing air:
      CO2 15.7 +/- 0.6 %,  N2 25.9 +/- 1.0 %,  Ar 37.3 +/- 1.5 %
Literature strain-rate match: a = 50-60 1/s (Takahashi et al. 2003, p. 2;
Hamins et al. 1994, p. 225).

Usage:
    python ch4_validation.py                       # N2, CO2 at 50, 100, 300 1/s
    python ch4_validation.py --agents CO2 --strain 50
    python ch4_validation.py --radiation           # radiation sensitivity
Output: ../results/ch4_validation[_rad].csv  and  a log next to it.
"""

import argparse
import csv
import logging
import time
import warnings
from pathlib import Path

import numpy as np
import cantera as ct

# Small cp/h jumps at 1000 K in minor low-T species (see mechanisms/README.md)
warnings.filterwarnings("ignore", message=".*discontinuity.*")

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MECH = ROOT / "mechanisms" / "sandiego20161214" / "sandiego20161214.yaml"
RESULTS = ROOT / "results"

P = ct.one_atm
T_FUEL = 300.0
T_OX = 300.0
FUEL = "CH4:1"
AIR = {"O2": 0.21, "N2": 0.79}

# Measured cup-burner MEC (volume fraction in oxidizer), Takahashi et al. 2007, Table 1
MEC = {"CO2": (0.157, 0.006), "N2": (0.259, 0.010), "AR": (0.373, 0.015)}

T_BURN = 1000.0   # K, burning/extinct threshold on T_max
STEP = 0.02       # coarse step in agent mole fraction
TOL = 0.001       # bisection tolerance (0.1 percentage point)


def oxidizer_X(agent, xa):
    """Oxidizer mole fractions with agent replacing air."""
    X = {k: (1.0 - xa) * v for k, v in AIR.items()}
    X[agent] = X.get(agent, 0.0) + xa
    return X


def set_inlets(f, gas, agent, xa, a, width):
    """Set inlet compositions and momentum-balanced mass fluxes for strain a."""
    gas.TPX = T_FUEL, P, FUEL
    rho_f = gas.density
    gas.TPX = T_OX, P, oxidizer_X(agent, xa)
    rho_o = gas.density
    v_o = a * width / 4.0                 # a = 4 V_O / L (momentum balance)
    v_f = v_o * np.sqrt(rho_o / rho_f)
    f.fuel_inlet.X = FUEL
    f.fuel_inlet.T = T_FUEL
    f.fuel_inlet.mdot = rho_f * v_f
    f.oxidizer_inlet.X = oxidizer_X(agent, xa)
    f.oxidizer_inlet.T = T_OX
    f.oxidizer_inlet.mdot = rho_o * v_o


def try_solve(f, first=False):
    """Solve; return (burning, Tmax). Solver failure counts as extinct."""
    try:
        if first:
            f.solve(loglevel=0, auto=True)
        else:
            f.solve(loglevel=0, refine_grid=True)
    except ct.CanteraError as err:
        logging.debug("solver failure: %s", str(err).splitlines()[0])
        return False, float("nan")
    tmax = float(np.max(f.T))
    return tmax > T_BURN, tmax


def critical_fraction(gas, agent, a, width, radiation, store):
    """Step + bisection for the critical agent fraction at strain rate a."""
    f = ct.CounterflowDiffusionFlame(gas, width=width)
    f.transport_model = "mixture-averaged"
    f.set_refine_criteria(ratio=3, slope=0.1, curve=0.2, prune=0.03)
    f.radiation_enabled = radiation
    if radiation:
        f.boundary_emissivities = 0.0, 0.0
    tag = f"{agent}_a{a:g}"

    set_inlets(f, gas, agent, 0.0, a, width)
    burning, tmax = try_solve(f, first=True)
    if not burning:
        raise RuntimeError(f"{tag}: undiluted flame does not burn (Tmax={tmax:.0f} K)")
    f.save(store, name=tag, overwrite=True)
    x_lo, x_hi = 0.0, None
    lo_info = dict(Tmax=tmax, a_cantera=f.strain_rate("potential_flow_oxidizer"))

    # coarse stepping
    xa = STEP
    while xa < 0.95:
        f.restore(store, name=tag)
        set_inlets(f, gas, agent, xa, a, width)
        burning, tmax = try_solve(f)
        logging.info("  %-4s a=%5g  X=%.3f  Tmax=%7.1f  %s",
                     agent, a, xa, tmax, "burning" if burning else "extinct")
        if not burning:
            x_hi = xa
            break
        x_lo = xa
        lo_info = dict(Tmax=tmax, a_cantera=f.strain_rate("potential_flow_oxidizer"))
        f.save(store, name=tag, overwrite=True)
        xa += STEP
    if x_hi is None:
        raise RuntimeError(f"{tag}: no extinction found below X=0.95")

    # bisection
    while x_hi - x_lo > TOL:
        xm = 0.5 * (x_lo + x_hi)
        f.restore(store, name=tag)
        set_inlets(f, gas, agent, xm, a, width)
        burning, tmax = try_solve(f)
        logging.info("  %-4s a=%5g  X=%.4f  Tmax=%7.1f  %s (bisect)",
                     agent, a, xm, tmax, "burning" if burning else "extinct")
        if burning:
            x_lo = xm
            lo_info = dict(Tmax=tmax, a_cantera=f.strain_rate("potential_flow_oxidizer"))
            f.save(store, name=tag, overwrite=True)
        else:
            x_hi = xm

    return x_lo, x_hi, lo_info


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--agents", nargs="+", default=["N2", "CO2"],
                    help="agents: N2 CO2 AR (default N2 CO2)")
    ap.add_argument("--strain", nargs="+", type=float, default=[50, 100, 300],
                    help="global strain rates in 1/s (default 50 100 300)")
    ap.add_argument("--width", type=float, default=0.02,
                    help="nozzle separation L in m (default 0.02)")
    ap.add_argument("--radiation", action="store_true",
                    help="enable optically thin radiation (CO2, H2O)")
    args = ap.parse_args()

    RESULTS.mkdir(exist_ok=True)
    suffix = "_rad" if args.radiation else ""
    out_csv = RESULTS / f"ch4_validation{suffix}.csv"
    store = RESULTS / f"ch4_validation{suffix}_solutions.yaml"
    logging.basicConfig(
        level=logging.INFO, format="%(message)s",
        handlers=[logging.FileHandler(RESULTS / f"ch4_validation{suffix}.log", mode="w"),
                  logging.StreamHandler()])

    gas = ct.Solution(str(MECH))
    logging.info("Cantera %s | %s | %d species, %d reactions",
                 ct.__version__, MECH.name, gas.n_species, gas.n_reactions)
    logging.info("L = %.3f m, radiation = %s, T_BURN = %.0f K, TOL = %.4f",
                 args.width, args.radiation, T_BURN, TOL)

    rows = []
    for a in args.strain:
        for agent in [s.upper() for s in args.agents]:
            t0 = time.time()
            x_lo, x_hi, info = critical_fraction(gas, agent, a, args.width,
                                                 args.radiation, store)
            x_crit = 0.5 * (x_lo + x_hi)
            meas, unc = MEC.get(agent, (float("nan"), float("nan")))
            row = dict(agent=agent, a_target=a,
                       a_cantera_ox=round(info["a_cantera"], 2),
                       X_crit=round(x_crit, 4), X_last_burning=round(x_lo, 4),
                       X_first_extinct=round(x_hi, 4),
                       X_O2_at_crit=round(0.21 * (1 - x_crit), 4),
                       Tmax_last_burning=round(info["Tmax"], 1),
                       MEC_measured=meas, MEC_uncertainty=unc,
                       diff_pp=round(100 * (x_crit - meas), 2),
                       radiation=args.radiation, width_m=args.width,
                       runtime_s=round(time.time() - t0, 1))
            rows.append(row)
            logging.info("%s a=%g: X_crit=%.4f (measured %.3f, diff %+.2f pp), "
                         "Tmax=%.0f K, a_cantera=%.1f, %.0f s",
                         agent, a, x_crit, meas, row["diff_pp"], info["Tmax"],
                         info["a_cantera"], row["runtime_s"])

    with open(out_csv, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    # ratio check: X_crit(CO2) / X_crit(N2), measured 0.157/0.259 = 0.61
    logging.info("\nSummary (acceptance: |diff| <= 1.5 pp at a = 50-60 1/s)")
    by = {(r["agent"], r["a_target"]): r["X_crit"] for r in rows}
    for a in args.strain:
        line = "  a=%5g:" % a
        for agent in [s.upper() for s in args.agents]:
            line += "  %s %.1f %%" % (agent, 100 * by[(agent, a)])
        if ("CO2", a) in by and ("N2", a) in by:
            line += "  ratio CO2/N2 = %.3f (measured 0.606)" % (by[("CO2", a)] / by[("N2", a)])
        logging.info(line)
    logging.info("Results: %s", out_csv)


if __name__ == "__main__":
    main()
