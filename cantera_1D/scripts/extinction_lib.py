"""
Shared functions: critical agent fraction for extinction of a counterflow
diffusion flame (fuel vs. air + agent, agent replacing air).

Used by run_case.py (one case per call; local or Slurm array task).
Method and equations: see the paper, Section 2.

Strain rate a = global (oxidizer-side) strain of Seshadri & Williams with
momentum-balanced streams, a = 4 |V_O| / L. Cantera's
strain_rate('potential_flow_oxidizer') = sqrt(-Lambda/rho_O) is a different
definition and is only reported (about 0.6 x a for CH4 flames).
"""

import logging
import warnings

import numpy as np
import cantera as ct

# Small cp/h jumps at 1000 K in minor low-T species (see mechanisms/README.md)
warnings.filterwarnings("ignore", message=".*discontinuity.*")

P = ct.one_atm
AIR = {"O2": 0.21, "N2": 0.79}

DEFAULTS = dict(
    T_burn=1000.0,     # K, burning if T_max > max(T_burn, T_inlet_max + dT_burn)
    dT_burn=20.0,      # K, needed for hot inlets (T_max = inlet T when extinct);
                       # 100 K was too strict for NCA50 at 1243 K (weak flame)
    step=0.02,         # coarse step in agent mole fraction
    tol=0.001,         # bisection tolerance (0.1 percentage point)
    x_max=0.95,        # give up above this agent fraction
    width=0.02,        # nozzle separation L, m
    transport="mixture-averaged",
    soret=False,       # thermal diffusion; with "multicomponent"
    radiation=False,
    # grid refinement (Cantera set_refine_criteria); per-case override for
    # grid-sensitivity checks
    ratio=3.0,
    slope=0.1,
    curve=0.2,
    prune=0.03,
    max_points=1000,   # = Cantera default; raised for fine grids
)


def oxidizer_X(agent, xa):
    """Oxidizer mole fractions with agent replacing air."""
    X = {k: (1.0 - xa) * v for k, v in AIR.items()}
    X[agent] = X.get(agent, 0.0) + xa
    return X


def set_inlets(f, gas, fuel, T_fuel, T_ox, agent, xa, a, width):
    """Inlet compositions and momentum-balanced mass fluxes for strain a."""
    set_streams(f, gas, fuel, T_fuel, T_ox, oxidizer_X(agent, xa), "X", a, width)


def set_streams(f, gas, fuel, T_fuel, T_ox, ox, ox_basis, a, width):
    """As set_inlets, with the oxidizer given directly as mole ("X") or mass
    ("Y") fractions (e.g. the CFD ambient composition)."""
    gas.TPX = T_fuel, P, fuel
    rho_f = gas.density
    if ox_basis == "Y":
        gas.TPY = T_ox, P, ox
    else:
        gas.TPX = T_ox, P, ox
    rho_o = gas.density
    X_ox = gas.X
    v_o = a * width / 4.0                 # a = 4 V_O / L
    v_f = v_o * np.sqrt(rho_o / rho_f)    # rho_F V_F^2 = rho_O V_O^2
    f.fuel_inlet.X = fuel
    f.fuel_inlet.T = T_fuel
    f.fuel_inlet.mdot = rho_f * v_f
    f.oxidizer_inlet.X = X_ox
    f.oxidizer_inlet.T = T_ox
    f.oxidizer_inlet.mdot = rho_o * v_o


def try_solve(f, T_burn, first=False):
    """Solve; return (burning, Tmax). Solver failure counts as extinct."""
    try:
        if first:
            f.solve(loglevel=0, auto=True)
        else:
            f.solve(loglevel=0, refine_grid=True)
    except ct.CanteraError as err:
        logging.info("    solver failure (counted as extinct): %s",
                     str(err).strip().splitlines()[0][:120])
        return False, float("nan")
    tmax = float(np.max(f.T))
    return tmax > T_burn, tmax


def apply_transport(f, o):
    """Set the transport model and Soret flag (again after every restore)."""
    f.transport_model = o["transport"]
    f.soret_enabled = bool(o["soret"])


def first_solve(f, o):
    """First solution. Multicomponent and/or Soret: converge with
    mixture-averaged transport first, then switch."""
    if o["transport"] == "mixture-averaged" and not o["soret"]:
        apply_transport(f, o)
        return try_solve(f, o["T_burn"], first=True)
    f.transport_model = "mixture-averaged"
    f.soret_enabled = False
    ok, tm = try_solve(f, o["T_burn"], first=True)
    logging.info("    start (mixture-averaged): Tmax=%7.1f %s", tm,
                 "burning" if ok else "extinct")
    if not ok:
        return ok, tm
    apply_transport(f, o)
    return try_solve(f, o["T_burn"])


def critical_fraction(mech, case, store, opts=None):
    """
    Step + bisection for the critical agent fraction of one case.

    case: dict with keys
        case_id, fuel (Cantera X string or dict), T_fuel, T_ox, agent, a
    store: path of a YAML file used to keep the last burning solution
    Returns a dict of results.
    """
    o = dict(DEFAULTS)
    o.update(opts or {})
    o.update({k: case[k] for k in DEFAULTS if k in case})   # per-case overrides

    gas = ct.Solution(str(mech))
    fuel, T_f, T_o = case["fuel"], float(case["T_fuel"]), float(case["T_ox"])
    agent, a = case["agent"].upper(), float(case["a"])
    tag = "last_burning"

    f = ct.CounterflowDiffusionFlame(gas, width=o["width"])
    apply_transport(f, o)
    f.set_refine_criteria(ratio=o["ratio"], slope=o["slope"], curve=o["curve"],
                          prune=o["prune"])
    f.set_max_grid_points(f.flame, int(o["max_points"]))
    f.radiation_enabled = bool(o["radiation"])
    if o["radiation"]:
        f.boundary_emissivities = 0.0, 0.0

    def info():
        return dict(Tmax=float(np.max(f.T)),
                    a_pot_ox=float(f.strain_rate("potential_flow_oxidizer")),
                    n_points=int(len(f.grid)))

    # Hot inlet: an extinct flame has T_max = max inlet temperature, so the
    # threshold must lie above it (hot vent-gas cases).
    o["T_burn"] = max(o["T_burn"], max(T_f, T_o) + o["dT_burn"])
    set_inlets(f, gas, fuel, T_f, T_o, agent, 0.0, a, o["width"])
    burning, tmax = first_solve(f, o)
    if not burning:
        raise RuntimeError(f"{case['case_id']}: undiluted flame does not burn "
                           f"(Tmax={tmax:.0f} K)")
    f.save(store, name=tag, overwrite=True)
    x_lo, x_hi, lo = 0.0, None, info()
    n_solves = 1

    def trial(xa, label):
        nonlocal n_solves
        f.restore(store, name=tag)
        apply_transport(f, o)
        set_inlets(f, gas, fuel, T_f, T_o, agent, xa, a, o["width"])
        ok, tm = try_solve(f, o["T_burn"])
        n_solves += 1
        logging.info("  %-12s %-4s a=%6g X=%.4f Tmax=%7.1f %s%s",
                     case["case_id"], agent, a, xa, tm,
                     "burning" if ok else "extinct", label)
        return ok

    xa = o["step"]
    while xa < o["x_max"]:
        if not trial(xa, ""):
            x_hi = xa
            break
        x_lo, lo = xa, info()
        f.save(store, name=tag, overwrite=True)
        xa += o["step"]
    if x_hi is None:
        raise RuntimeError(f"{case['case_id']}: no extinction below X={o['x_max']}")

    while x_hi - x_lo > o["tol"]:
        xm = 0.5 * (x_lo + x_hi)
        if trial(xm, " (bisect)"):
            x_lo, lo = xm, info()
            f.save(store, name=tag, overwrite=True)
        else:
            x_hi = xm

    x_crit = 0.5 * (x_lo + x_hi)
    return dict(X_crit=round(x_crit, 4),
                X_last_burning=round(x_lo, 4),
                X_first_extinct=round(x_hi, 4),
                X_O2_at_crit=round(AIR["O2"] * (1 - x_crit), 4),
                Tmax_last_burning=round(lo["Tmax"], 1),
                a_pot_ox=round(lo["a_pot_ox"], 2),
                n_points=lo["n_points"],
                n_solves=n_solves,
                width_m=o["width"], radiation=bool(o["radiation"]),
                transport=o["transport"], soret=bool(o["soret"]))


# ---------------------------------------------------------------------------
# Strain search at fixed oxidizer composition (gives chi_st,q
# at the CFD CO2 levels)
# ---------------------------------------------------------------------------

STRAIN_DEFAULTS = dict(
    a_start=100.0,     # 1/s, first (burning) strain rate
    factor=1.25,       # coarse step: a -> factor * a
    rtol_a=0.01,       # bisection (geometric) until a_hi / a_lo - 1 < rtol_a
    a_max=2.0e5,       # give up above this strain rate
)


def critical_strain(mech, case, store, opts=None):
    """
    Extinction strain rate at fixed oxidizer composition: raise the global
    strain a (same definition as critical_fraction) until the flame goes out,
    then bisect on log a. The last burning flame is kept in `store`.

    case: dict with keys
        case_id, fuel, T_fuel, T_ox, and either
        oxidizer_Y (mass fractions, e.g. the CFD ambient)  or  agent + X_agent
        (agent replacing air, as in critical_fraction); optional a_start etc.
    """
    o = dict(DEFAULTS)
    o.update(STRAIN_DEFAULTS)
    o.update(opts or {})
    o.update({k: case[k] for k in o if k in case})       # per-case overrides

    gas = ct.Solution(str(mech))
    fuel, T_f, T_o = case["fuel"], float(case["T_fuel"]), float(case["T_ox"])
    if "oxidizer_Y" in case:
        ox, basis = case["oxidizer_Y"], "Y"
        gas.TPY = T_o, P, ox
    else:
        ox, basis = oxidizer_X(case["agent"].upper(), float(case.get("X_agent", 0.0))), "X"
        gas.TPX = T_o, P, ox
    X_CO2_ox = float(gas["CO2"].X[0])
    X_O2_ox = float(gas["O2"].X[0])
    tag = "last_burning"

    f = ct.CounterflowDiffusionFlame(gas, width=o["width"])
    apply_transport(f, o)
    f.set_refine_criteria(ratio=o["ratio"], slope=o["slope"], curve=o["curve"],
                          prune=o["prune"])
    f.set_max_grid_points(f.flame, int(o["max_points"]))
    f.radiation_enabled = bool(o["radiation"])
    if o["radiation"]:
        f.boundary_emissivities = 0.0, 0.0

    def info():
        return dict(Tmax=float(np.max(f.T)),
                    a_pot_ox=float(f.strain_rate("potential_flow_oxidizer")),
                    n_points=int(len(f.grid)))

    o["T_burn"] = max(o["T_burn"], max(T_f, T_o) + o["dT_burn"])
    a_lo = float(o["a_start"])
    set_streams(f, gas, fuel, T_f, T_o, ox, basis, a_lo, o["width"])
    burning, tmax = first_solve(f, o)
    if not burning:
        raise RuntimeError(f"{case['case_id']}: flame does not burn at a_start="
                           f"{a_lo:g} 1/s (Tmax={tmax:.0f} K)")
    logging.info("  %-12s start a=%8.1f Tmax=%7.1f burning (X_CO2=%.4f, X_O2=%.4f)",
                 case["case_id"], a_lo, tmax, X_CO2_ox, X_O2_ox)
    f.save(store, name=tag, overwrite=True)
    lo, a_hi, n_solves = info(), None, 1

    def trial(a, label):
        nonlocal n_solves
        f.restore(store, name=tag)
        apply_transport(f, o)
        set_streams(f, gas, fuel, T_f, T_o, ox, basis, a, o["width"])
        ok, tm = try_solve(f, o["T_burn"])
        n_solves += 1
        logging.info("  %-12s a=%8.1f Tmax=%7.1f npts=%4d %s%s", case["case_id"], a, tm,
                     len(f.grid), "burning" if ok else "extinct", label)
        return ok

    a = a_lo * o["factor"]
    while a < o["a_max"]:
        if not trial(a, ""):
            a_hi = a
            break
        a_lo, lo = a, info()
        f.save(store, name=tag, overwrite=True)
        a *= o["factor"]
    if a_hi is None:
        raise RuntimeError(f"{case['case_id']}: no extinction below a={o['a_max']:g} 1/s")

    while a_hi / a_lo - 1.0 > o["rtol_a"]:
        am = np.sqrt(a_lo * a_hi)
        if trial(am, " (bisect)"):
            a_lo, lo = am, info()
            f.save(store, name=tag, overwrite=True)
        else:
            a_hi = am

    return dict(a_crit=round(float(np.sqrt(a_lo * a_hi)), 2),
                a_last_burning=round(a_lo, 2), a_first_extinct=round(a_hi, 2),
                X_CO2_ox=round(X_CO2_ox, 4), X_O2_ox=round(X_O2_ox, 4),
                Tmax_last_burning=round(lo["Tmax"], 1),
                a_pot_ox=round(lo["a_pot_ox"], 2),
                n_points=lo["n_points"], n_solves=n_solves,
                width_m=o["width"], radiation=bool(o["radiation"]),
                transport=o["transport"], soret=bool(o["soret"]))
