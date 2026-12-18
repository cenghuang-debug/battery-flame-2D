# battery-flame-2D

Simulation cases, scripts and results for the manuscript:

> **Extinction of Lithium-Ion Battery Vent Gas Flames by CO₂: Counterflow Limits and CFD Extinction-Index Mapping**
> Chen Huang, Anna Karlsson. Submitted to *Fire* (MDPI).

The study combines 1-D counterflow flame calculations (Cantera) of the extinction limits of
lithium-ion battery vent gases with 2-D axisymmetric CFD (OpenFOAM, `reactingFoam`) of a venting
18650 cell.

## Repository layout

```
battery-flame-2D/
├── CO2_sweep/                    # CFD cases of the paper (NCA, 100 % SOC)
│   ├── battery_flames_2D_NCA100_CO2_000/    # air
│   └── battery_flames_2D_NCA100_CO2_045/    # 45 % CO₂ by volume
├── cantera_1D/                   # counterflow extinction calculations
│   ├── cases/                    # case definitions (JSON) and vent gas compositions
│   ├── mechanisms/               # how to obtain the San Diego mechanism
│   ├── results/                  # result tables (CSV)
│   └── scripts/
└── analysis/
    ├── plot_vent_mass_flow.py
    └── extinction_check/         # extinction index from the CFD fields (+ output/, CSV)
```

## Where the figures and tables come from

| Item | Data | Script |
|---|---|---|
| Table 1 (vent gas compositions) | `cantera_1D/cases/vent_gas_compositions.json` | |
| Table 3 (extinction limits, CFD atmospheres) | `cantera_1D/results/nca100_strain_air021.csv`, `nca100_strain_cfd.csv`, `chi_st_q.csv` | `run_case.py`, `extract_chi_st.py` |
| Figure 2 (vent mass flow rate) | `CO2_sweep/battery_flames_2D_NCA100_CO2_045/0.org/mfr_NCA100.dat`, based on Kim et al. (2021) | `analysis/plot_vent_mass_flow.py` |
| Figure 3 (methane) | `cantera_1D/results/ch4_validation.csv`, `ch4_n2_calibration.csv`, `ch4_radiation.csv` | `plot_ch4_validation.py --single` |
| Table 4, Figure 4 (critical CO₂ fraction) | `cantera_1D/results/vent_gas_rad.csv`, `vent_gas_hot_rad.csv` | `plot_vent_gas.py rad --single` |
| Figure 5 (extinction index) | `analysis/extinction_check/output/` | `risk_map.py`, `overview.py` |

The CFD fields are not included because of their size. Figure 5a,b needs them, so the CFD cases
have to be run first.

## Running the Cantera calculations

Requires Python with Cantera 3.2.0, NumPy, SciPy and Matplotlib, and the
[San Diego mechanism](https://web.eng.ucsd.edu/mae/groups/combustion/mechanism.html), release 2016-12-14, which
is not included here (see `cantera_1D/mechanisms/README.md`). From `cantera_1D/scripts/`:

```
python ch4_validation.py                                      # methane, 50, 100 and 300 1/s
python run_case.py --cases ../cases/vent_gas_rad.json --index all
python merge_results.py vent_gas_rad                          # -> results/vent_gas_rad.csv
python extract_chi_st.py                                      # needs the saved flames of run_case.py
```

Running these overwrites the tables in `results/`. On a Slurm cluster, `run_case.py` takes the case
index from `SLURM_ARRAY_TASK_ID`.

## Running the CFD cases

The results in the paper were computed with OpenFOAM v2506. In a case folder:

```
./Allrun                          # mesh, initial fields, potentialFoam
decomposePar                      # set numberOfSubdomains in system/decomposeParDict
mpirun -np <N> reactingFoam -parallel
reconstructPar -fields '(Z chi T)'
postProcess -func writeCellCentres -time 0
```

`system/mixtureFraction` is a coded function object (needs a compiler) that writes the mixture
fraction `Z` and the scalar dissipation rate `chi` at every write time. The extinction index then
follows from `analysis/extinction_check/`:

```
python risk_map.py ../../CO2_sweep/battery_flames_2D_NCA100_CO2_045
python risk_map.py --selftest     # check without CFD data
```

`overview.py` (Figure 5) reads the cases from `analysis/extinction_check/data/`; copy or link the
two case folders there.

| Case | CO₂ (vol. %) | $Y_{\mathrm{CO_2}}$ | $Y_{\mathrm{N_2}}$ | $Y_{\mathrm{O_2}}$ |
|---|---|---|---|---|
| `battery_flames_2D_NCA100_CO2_000` | 0 | 0 | 0.7671 | 0.2329 |
| `battery_flames_2D_NCA100_CO2_045` | 45 | 0.5552 | 0.3412 | 0.1036 |

## Earlier version

Version 1.0.1 contains six earlier OpenFOAM cases in air with different cathode chemistry and state
of charge (LCO, NMC, LFP, and NCA at 100, 50 and 25 % SOC). They are not used in the paper above and
remain available under the tag
[`v1.0.1`](https://github.com/cenghuang-debug/battery-flame-2D/tree/v1.0.1).

## References

- Golubkov et al. (2014) RSC Adv 4:3633–3642, https://doi.org/10.1039/C3RA45748F
- Golubkov et al. (2015) RSC Adv 5:57171–57186, https://doi.org/10.1039/C5RA05897J
- Kim et al. (2021) J Power Sources 489:229496, https://doi.org/10.1016/j.jpowsour.2021.229496

## Citation

See `CITATION.cff`. The version belonging to the paper will be archived in Zenodo upon acceptance of
the article. An earlier version is archived at https://doi.org/10.5281/zenodo.21902792.

## Licence and disclaimer

CC-BY-4.0: free to use and modify if you cite the repository and the reference papers.

The cases are provided "as is" for research and educational purposes. The authors give no warranty
regarding accuracy, reliability or fitness for any purpose, and are not liable for any damages or
losses arising from their use. Validate results independently before any real-world application.
