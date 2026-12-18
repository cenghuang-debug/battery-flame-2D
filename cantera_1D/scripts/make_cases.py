#!/usr/bin/env python3
"""
Write case-set JSON files to ../cases/.

    python make_cases.py ch4_n2_calibration      # CH4, N2 + CO2, a = 60..90 1/s
    python make_cases.py vent_gas                # 6 vent gases x 3 strain rates, fuel at 300 K
    python make_cases.py vent_gas_hot            # 6 vent gases at their CFD vent temperature (677-1243 K)
    python make_cases.py ch4_radiation           # CH4, N2 + CO2 at a_ref = 80 1/s, optically thin radiation
    python make_cases.py vent_gas_rad            # as vent_gas, with optically thin radiation
    python make_cases.py vent_gas_hot_rad        # as vent_gas_hot, with optically thin radiation
    python make_cases.py nca100_strain_cfd       # NCA100 hot, CFD ambient at 0 % and 45 % CO2: extinction strain (radiation)
    python make_cases.py nca100_strain_grid      # grid sensitivity of the air case above (3 refinement levels)

Strain rates: a_ref = 80 1/s (cup-burner-equivalent, from the CH4 validation) plus 150 and 300 1/s for the strain sensitivity.

Each case: case_id, fuel, T_fuel, T_ox, agent, a  (+ optional overrides of
extinction_lib.DEFAULTS, e.g. "radiation": true).

Vent-gas compositions are read from ../cases/vent_gas_compositions.json
(mol %, same as the CFD cases; Golubkov 2014/2015).
"""

import json
import sys
from pathlib import Path

CASES = Path(__file__).resolve().parent.parent / "cases"


def ch4_n2_calibration():
    """Refine the CH4 strain-rate mapping between 50 and 100 1/s (global a)."""
    out = []
    for a in (60, 70, 80, 90):
        for agent in ("N2", "CO2"):
            out.append(dict(case_id=f"CH4_{agent}_a{a}", fuel="CH4:1",
                            T_fuel=300, T_ox=300, agent=agent, a=a))
    return out


def ch4_radiation(a=80):
    """Radiation sensitivity of the CH4 validation at a_ref."""
    return [dict(case_id=f"CH4_{agent}_a{a}_rad", fuel="CH4:1", T_fuel=300, T_ox=300,
                 agent=agent, a=a, radiation=True) for agent in ("CO2", "N2")]


def vent_gas(strains=(80, 150, 300), T_fuel=300, radiation=False):
    comp_file = CASES / "vent_gas_compositions.json"
    if not comp_file.exists():
        raise SystemExit(f"missing {comp_file} (vent-gas compositions not yet compiled)")
    comps = json.loads(comp_file.read_text())
    out = []
    for name, X in comps.items():
        if name.startswith("_"):
            continue
        for a in strains:
            c = dict(case_id=f"{name}_CO2_a{a}", fuel=X,
                     T_fuel=T_fuel, T_ox=300, agent="CO2", a=a)
            if radiation:
                c["case_id"] += "_rad"
                c["radiation"] = True
            out.append(c)
    # slowest first (low strain needs most CO2 -> most steps)
    out.sort(key=lambda c: c["a"])
    return out


def vent_gas_hot(names=("LCO", "NMC", "LFP", "NCA100", "NCA50", "NCA25"),
                 strains=(80, 150, 300), radiation=False):
    """Hot-vent-gas sensitivity: fuel at the CFD vent temperature (_T_vent_K)."""
    comps = json.loads((CASES / "vent_gas_compositions.json").read_text())
    out = []
    for name in names:
        T = comps["_T_vent_K"][name]
        for a in strains:
            c = dict(case_id=f"{name}_hot{T}_CO2_a{a}", fuel=comps[name],
                     T_fuel=T, T_ox=300, agent="CO2", a=a)
            if radiation:
                c["case_id"] += "_rad"
                c["radiation"] = True
            out.append(c)
    # slowest first (low strain needs most CO2 -> most steps)
    out.sort(key=lambda c: c["a"])
    return out


def nca100_strain_cfd():
    """Extinction strain of hot NCA100 at the CFD ambient compositions (mass
    fractions from CO2_sweep/*/0.org, 0 % and 45 % CO2), optically thin
    radiation. Gives chi_st,q at the CFD CO2 levels."""
    comps = json.loads((CASES / "vent_gas_compositions.json").read_text())
    T = comps["_T_vent_K"]["NCA100"]
    ambient = {"000": {"O2": 0.23, "N2": 0.77},
               "045": {"O2": 0.1036, "N2": 0.3412, "CO2": 0.5552}}
    a_start = {"000": 300.0, "045": 60.0}
    return [dict(case_id=f"NCA100_hot{T}_CO2{k}_cfd_rad", search="strain",
                 fuel=comps["NCA100"], T_fuel=T, T_ox=300, oxidizer_Y=Y,
                 agent="CO2", a_start=a_start[k], radiation=True)
            for k, Y in ambient.items()]


def nca100_strain_grid():
    """Grid sensitivity of the air case of nca100_strain_cfd:
    three refinement levels, bisection to 0.2 % so that small shifts show."""
    base = nca100_strain_cfd()[0]
    levels = {"g1": dict(slope=0.1, curve=0.2, prune=0.03),     # = baseline
              "g2": dict(slope=0.05, curve=0.1, prune=0.02),
              "g3": dict(slope=0.025, curve=0.05, prune=0.01)}
    out = []
    for g, ref in levels.items():
        c = dict(base, **ref, rtol_a=0.002, max_points=5000)
        c["case_id"] = base["case_id"] + f"_{g}"
        out.append(c)
    return out[::-1]          # finest (slowest) first



def nca100_strain_air021():
    """Air case of nca100_strain_cfd with Cantera's standard air (X_O2 = 0.21,
    extinction_lib.AIR) instead of the rounded CFD air (Y_O2 = 0.23 -> X_O2 =
    0.207); the CFD cases use 0.21 air. Grid level g2 and
    0.2 % bisection, as in nca100_strain_grid."""
    base = nca100_strain_cfd()[0]
    c = {k: v for k, v in base.items() if k != "oxidizer_Y"}
    c.update(case_id=base["case_id"].replace("_cfd_rad", "_air021_rad_g2"),
             X_agent=0.0, slope=0.05, curve=0.1, prune=0.02,
             rtol_a=0.002, max_points=5000)
    return [c]

SETS = {"ch4_n2_calibration": ch4_n2_calibration, "vent_gas": vent_gas,
        "vent_gas_hot": vent_gas_hot, "ch4_radiation": ch4_radiation,
        "vent_gas_rad": lambda: vent_gas(radiation=True),
        "vent_gas_hot_rad": lambda: vent_gas_hot(radiation=True),
        "nca100_strain_cfd": nca100_strain_cfd,
        "nca100_strain_grid": nca100_strain_grid,
        "nca100_strain_air021": nca100_strain_air021}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in SETS:
        raise SystemExit(f"usage: make_cases.py {{{'|'.join(SETS)}}}")
    name = sys.argv[1]
    cases = SETS[name]()
    CASES.mkdir(exist_ok=True)
    path = CASES / f"{name}.json"
    path.write_text(json.dumps(cases, indent=1))
    print(f"{len(cases)} cases -> {path}")
