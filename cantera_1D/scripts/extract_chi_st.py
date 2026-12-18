#!/usr/bin/env python3
"""
Scalar dissipation rate at stoichiometric mixture fraction of the last burning
counterflow flame of each extinction search: chi_st,q.

For each case the extinction search saved its last burning flame
(results/<set>/case_<id>_solution.yaml, entry "last_burning"), i.e. the flame at
X_last_burning, 0.0003 below X_crit. From it:

    Z      Bilger mixture fraction (Cantera), fuel = fuel inlet, oxidizer =
           oxidizer inlet of that flame; CO2 is neutral in Bilger's beta
    Z_st   stoichiometric mixture fraction (beta = 0)
    chi    = 2 D |dZ/dx|^2, D = lambda / (rho cp) (unity Lewis number, Peters)
    chi_st,q = chi interpolated at Z = Z_st

Sanity column: chi_st from the constant-density counterflow solution,
    chi_st = (a_s / pi) exp(-2 [erfc^-1(2 Z_st)]^2),
with a_s = Cantera's potential-flow oxidizer strain rate of the same flame.

Usage (from cantera_1D/):  python scripts/extract_chi_st.py
Output: results/chi_st_q.csv
"""

import csv
import logging
import warnings
from pathlib import Path

import numpy as np
import cantera as ct
from scipy.special import erfcinv

warnings.filterwarnings("ignore", message=r"(?s).*discontinuity")
logging.getLogger().setLevel(logging.ERROR)

ROOT = Path(__file__).resolve().parent.parent
MECH = ROOT / "mechanisms" / "sandiego20161214" / "sandiego20161214.yaml"
RES = ROOT / "results"

# (result set, folder, rerun set overriding cases by case_id)
SETS = [
    ("vent_gas", "vent_gas", None),
    ("vent_gas_hot", "vent_gas_hot", "vent_gas_hot_rerun"),
    ("vent_gas_rad", "vent_gas_rad", None),
    ("vent_gas_hot_rad", "vent_gas_hot_rad", None),
    ("nca100_strain_cfd", "nca100_strain_cfd", None),   # strain search (skipped if absent)
    ("nca100_strain_grid", "nca100_strain_grid", None), # grid sensitivity (skipped if absent)
    ("nca100_strain_air021", "nca100_strain_air021", None), # 0.21 air, g2 (skipped if absent)
    ("nca100_strain_soret", "nca100_strain_soret", None),   # transport check (skipped if absent)
]


def read_csv(name):
    with open(RES / f"{name}.csv") as fh:
        return {r["case_id"]: r for r in csv.DictReader(fh)}


def chi_at_zst(gas, path, radiation, transport="mixture-averaged", soret=False):
    f = ct.CounterflowDiffusionFlame(gas, width=0.02)
    f.transport_model = "mixture-averaged"
    f.restore(str(path), name="last_burning")
    # transport of the run itself; lambda, rho, cp for D are then evaluated with it
    f.transport_model = transport
    f.soret_enabled = soret
    fuel_Y = f.fuel_inlet.Y
    ox_Y = f.oxidizer_inlet.Y

    arr = f.to_array()
    x = f.grid
    Z = np.empty(len(x))
    for k in range(len(x)):
        gas.TPY = f.T[k], ct.one_atm, f.Y[:, k]
        Z[k] = gas.mixture_fraction(fuel_Y, ox_Y, basis="mass")
    gas.TPY = 300.0, ct.one_atm, fuel_Y
    gas.set_equivalence_ratio(1.0, fuel_Y, ox_Y, basis="mass")
    Zst = gas.mixture_fraction(fuel_Y, ox_Y, basis="mass")
    D = arr.thermal_conductivity / (arr.density * arr.cp_mass)
    chi = 2.0 * D * np.gradient(Z, x) ** 2

    # Z falls from fuel (x = 0) to oxidizer side; take the crossing of Z_st
    # closest to the temperature peak (Bilger Z need not be monotonic with
    # differential diffusion; count crossings as a check).
    s = np.sign(Z - Zst)
    idx = np.where(s[:-1] * s[1:] < 0)[0]
    i_T = int(np.argmax(f.T))
    i = idx[np.argmin(np.abs(idx - i_T))]
    w = (Zst - Z[i]) / (Z[i + 1] - Z[i])
    chi_st = chi[i] + w * (chi[i + 1] - chi[i])
    T_st = f.T[i] + w * (f.T[i + 1] - f.T[i])

    a_s = f.strain_rate("potential_flow_oxidizer")
    chi_an = a_s / np.pi * np.exp(-2.0 * erfcinv(2.0 * Zst) ** 2)
    return dict(Z_st=Zst, chi_st_q=chi_st, T_at_Zst=T_st, Tmax=float(f.T[i_T]),
                Z_at_Tmax=float(Z[i_T]), n_Zst_crossings=len(idx),
                a_pot_ox=a_s, chi_st_analytic=chi_an)


def main():
    gas = ct.Solution(str(MECH))
    rows = []
    for name, folder, rerun in SETS:
        if not (RES / f"{name}.csv").exists():
            print(f"skip {name}: no results/{name}.csv")
            continue
        cases = read_csv(name)
        src = {cid: RES / folder for cid in cases}
        if rerun:
            for cid, r in read_csv(rerun).items():
                cases[cid] = r
                src[cid] = RES / rerun
        for cid, r in sorted(cases.items()):
            path = src[cid] / f"case_{cid}_solution.yaml"
            if r.get("status", "ok") != "ok":
                print(f"skip {cid}: {r['status']}")
                continue
            rad = str(r.get("radiation", "False")) == "True"
            out = chi_at_zst(gas, path, rad, r.get("transport") or "mixture-averaged",
                             str(r.get("soret", "False")) == "True")
            strain = r.get("search") == "strain"      # strain search: a varies, CO2 fixed
            rows.append(dict(set=name, case_id=cid, gas=cid.split("_")[0],
                             T_fuel=float(r["T_fuel"]),
                             a=float(r["a_last_burning"] if strain else r["a"]),
                             radiation=rad,
                             X_CO2_last_burning=float(r["X_CO2_ox"] if strain else r["X_last_burning"]),
                             X_crit=float(r["X_CO2_ox"] if strain else r["X_crit"]),
                             **{k: (round(v, 4) if isinstance(v, float) else v)
                                for k, v in out.items()}))
            print(f"{name:17s} {cid:30s} Zst={out['Z_st']:.4f} "
                  f"chi_st,q={out['chi_st_q']:8.3f} 1/s  T(Zst)={out['T_at_Zst']:6.0f} K  "
                  f"crossings={out['n_Zst_crossings']}  analytic={out['chi_st_analytic']:.3f}")
    out = RES / "chi_st_q.csv"
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} cases -> {out}")


if __name__ == "__main__":
    main()
