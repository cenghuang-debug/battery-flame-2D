# CLAUDE.md — battery-flame-2D

## Project overview

OpenFOAM CFD simulation suite accompanying the manuscript:

> **CFD Analysis of Lithium-Ion Battery Jet Fires in CO₂-Enriched Environments: Influence of Cathode Chemistry and State of Charge**
> Chen Huang, Anna Karlsson — *under review, Fire Technology*

2-D axisymmetric 18650 cylindrical-cell thermal-runaway + venting + combustion cases.
Solver: `reactingFoam` | Version: OpenFOAM-v2406 | Geometry: 2-D axisymmetric wedge.

---

## Repository layout

```
battery-flame-2D/
├── chemistry_SOC_sweep/          # original 6 published cases (ambient air, 0 % CO₂)
│   ├── battery_flames_2D_LCO/
│   ├── battery_flames_2D_NMC/
│   ├── battery_flames_2D_LFP/
│   ├── battery_flames_2D_NCA100/
│   ├── battery_flames_2D_NCA50/
│   └── battery_flames_2D_NCA25/
├── CO2_sweep/                    # revision round-02: CO₂ concentration sweep (NCA100)
│   ├── battery_flames_2D_NCA100_CO2_000/
│   ├── battery_flames_2D_NCA100_CO2_015/
│   ├── battery_flames_2D_NCA100_CO2_030/
│   └── battery_flames_2D_NCA100_CO2_045/
├── revisions/                    # local only — gitignored, not on GitHub
│   ├── round-01/                 # response letter + manuscript (submitted 2026-06-09)
│   └── round-02/                 # current revision (in progress)
├── CLAUDE.md
└── README.md
```

Each case follows the standard OpenFOAM layout:

```
<case>/
├── 0.org/      # initial and boundary conditions
├── constant/   # thermophysical, combustion, turbulence properties
├── system/     # mesh, solver, post-processing settings
├── Allrun      # mesh + run script
└── Allclean    # cleanup script
```

---

## chemistry_SOC_sweep — simulation cases

All run in ambient air (0 % CO₂). Vary cathode chemistry and state of charge.

| Folder | Cathode | SOC | Key references |
|--------|---------|-----|----------------|
| `battery_flames_2D_LCO` | LCO + NMC | 100 % | Golubkov 2014, 2015 |
| `battery_flames_2D_NMC` | NMC | 100 % | Golubkov 2014, 2015 |
| `battery_flames_2D_LFP` | LFP | 100 % | Golubkov 2014, 2015 |
| `battery_flames_2D_NCA100` | NCA | 100 % | Golubkov 2015, Kim 2021 |
| `battery_flames_2D_NCA50` | NCA | 50 % | Golubkov 2015, Kim 2021 |
| `battery_flames_2D_NCA25` | NCA | 25 % | Golubkov 2015, Kim 2021 |

---

## CO2_sweep — simulation cases

NCA 100 % SOC only. Vary ambient CO₂ volume fraction to study suppression effectiveness.
Added for revision round-02 in response to Reviewer 1 (intermediate CO₂ data points).

| Folder | CO₂ vol. % | Y_CO₂ | Y_N₂ | Y_O₂ |
|--------|-----------|-------|------|------|
| `battery_flames_2D_NCA100_CO2_000` | 0 % | 0.000 | 0.770 | 0.230 |
| `battery_flames_2D_NCA100_CO2_015` | 15 % | 0.212 | 0.604 | 0.184 |
| `battery_flames_2D_NCA100_CO2_030` | 30 % | 0.395 | 0.464 | 0.141 |
| `battery_flames_2D_NCA100_CO2_045` | 45 % | 0.555 | 0.341 | 0.104 |

Note: `CO2_000` matches `chemistry_SOC_sweep/battery_flames_2D_NCA100` (same boundary conditions).
The 45 % case corresponds to the SOLAS/IMO regulatory CO₂ discharge level for marine vehicle carriers.

---

## Revision status

| Round | Status | Key change |
|-------|--------|-----------|
| Round 01 | Complete | Improved introduction, literature review, discussion |
| Round 02 | In progress | Adding CO₂ sweep cases (Reviewer 1 request) |

Revision materials (response letters, manuscripts) are in `revisions/` — gitignored, local only.

---

## Key references

- Golubkov et al. (2014) RSC Adv 4:3633–3642 — https://doi.org/10.1039/C3RA45748F
- Golubkov et al. (2015) RSC Adv 5:57171–57186 — https://doi.org/10.1039/C5RA05897J
- Kim et al. (2021) J Power Sources 489:229496 — https://doi.org/10.1016/j.jpowsour.2021.229496

---

## Repositories

| Resource | Location |
|----------|----------|
| GitHub | https://github.com/cenghuang-debug/battery-flame-2D |
| Zenodo (DOI) | https://doi.org/10.5281/zenodo.21902792 |

---

## License

CC-BY-4.0 — free to use and modify if you cite the repository and reference papers.
