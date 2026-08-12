## Disclaimer

These OpenFOAM simulation cases are provided "as is" for research and educational purposes only, based on referenced public data.

The author(s) disclaim all warranties, express or implied, regarding accuracy, reliability, or fitness for any purpose. Use at your own risk—the author(s) are not liable for any damages, losses, or consequences arising from their use.

Users bear full responsibility for compliance with laws, safety standards, and ethical guidelines. Validate results independently and consult experts before real-world application.

By using these cases, you accept this disclaimer and assume all risks.

# OpenFOAM 2-D Axisymmetric Lithium-Ion Battery Thermal Runaway Suite

This repository contains OpenFOAM case files used to simulate the CFD analysis described in the manuscript:

> **CFD Analysis of Lithium-Ion Battery Jet Fires in CO2-Enriched Environments: Influence of Cathode Chemistry and State of Charge**
> Chen Huang, Anna Karlsson — *under review, Fire Technology*

Six 2D axisymmetric 18650 cylindrical cell thermal-runaway + venting + combustion cases, varying cathode chemistry and state-of-charge (SOC).

All cases: OpenFOAM-v2406 | `reactingFoam` | 2-D axisymmetric wedge

---

### Repository layout

```
battery-flame-2D/
├── chemistry_SOC_sweep/   # parametric study: cathode chemistry & state of charge (0 % CO₂)
├── CO2_sweep/             # parametric study: CO₂ concentration (NCA 100 % SOC)
├── README.md
└── CLAUDE.md
```

---

### `chemistry_SOC_sweep/` — cathode chemistry & SOC cases

All cases run in ambient air (0 % CO₂).

| Folder | Cathode chemistry | SOC | Reference |
|--------|-------------------|-----|-----------|
| [`battery_flames_2D_LCO`](chemistry_SOC_sweep/battery_flames_2D_LCO) | LCO + NMC | 100 % | Golubkov 2014, 2015 |
| [`battery_flames_2D_NMC`](chemistry_SOC_sweep/battery_flames_2D_NMC) | NMC | 100 % | Golubkov 2014, 2015 |
| [`battery_flames_2D_LFP`](chemistry_SOC_sweep/battery_flames_2D_LFP) | LFP | 100 % | Golubkov 2014, 2015 |
| [`battery_flames_2D_NCA100`](chemistry_SOC_sweep/battery_flames_2D_NCA100) | NCA | 100 % | Golubkov 2015, Kim 2021 |
| [`battery_flames_2D_NCA50`](chemistry_SOC_sweep/battery_flames_2D_NCA50) | NCA | 50 % | Golubkov 2015, Kim 2021 |
| [`battery_flames_2D_NCA25`](chemistry_SOC_sweep/battery_flames_2D_NCA25) | NCA | 25 % | Golubkov 2015, Kim 2021 |

---

### `CO2_sweep/` — CO₂ concentration cases (NCA 100 % SOC)

Parametric study of ambient CO₂ concentration for NCA cells at 100 % SOC.

| Folder | CO₂ vol. % | Y_CO₂ | Y_N₂ | Y_O₂ |
|--------|-----------|-------|------|------|
| [`battery_flames_2D_NCA100_CO2_000`](CO2_sweep/battery_flames_2D_NCA100_CO2_000) | 0 % | 0.000 | 0.770 | 0.230 |
| [`battery_flames_2D_NCA100_CO2_015`](CO2_sweep/battery_flames_2D_NCA100_CO2_015) | 15 % | 0.212 | 0.604 | 0.184 |
| [`battery_flames_2D_NCA100_CO2_030`](CO2_sweep/battery_flames_2D_NCA100_CO2_030) | 30 % | 0.395 | 0.464 | 0.141 |
| [`battery_flames_2D_NCA100_CO2_045`](CO2_sweep/battery_flames_2D_NCA100_CO2_045) | 45 % | 0.555 | 0.341 | 0.104 |

---

### Case directory layout

Each case follows the standard OpenFOAM layout:

```
<case>/
├── 0.org/          # initial and boundary conditions
├── constant/       # thermophysical, combustion, and turbulence properties
├── system/         # mesh, solver, and post-processing settings
├── Allrun          # script to mesh and run the case
└── Allclean        # script to remove generated files
```

---

### Repositories

| Resource | Location |
|----------|----------|
| GitHub (source) | https://github.com/cenghuang-debug/battery-flame-2D |
| Zenodo (archival DOI) | https://doi.org/10.5281/zenodo.21902792 |

---

### Reference experimental and numerical studies

Golubkov et al. (2014) RSC Adv 4:3633–3642 – https://doi.org/10.1039/C3RA45748F  
Golubkov et al. (2015) RSC Adv 5:57171–57186 – https://doi.org/10.1039/C5RA05897J  
Kim et al. (2021) J Power Sources 489:229496 – https://doi.org/10.1016/j.jpowsour.2021.229496

---

### Citation

Until a Zenodo DOI is assigned, please cite the dataset as:

Chen Huang, Anna Karlsson (2026) "CFD Analysis of Lithium-Ion Battery Jet Fires in CO2-Enriched Environments: Influence of Cathode Chemistry and State of Charge"  
GitHub repository, https://github.com/cenghuang-debug/battery-flame-2D

---

### License

CC-BY-4.0 (you are free to use and modify the cases if you cite the repository and the reference papers).
