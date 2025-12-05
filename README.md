## Disclaimer

These OpenFOAM simulation cases are provided "as is" for research and educational purposes only, based on referenced public data.

The author(s) disclaim all warranties, express or implied, regarding accuracy, reliability, or fitness for any purpose. Use at your own risk—the author(s) are not liable for any damages, losses, or consequences arising from their use.

Users bear full responsibility for compliance with laws, safety standards, and ethical guidelines. Validate results independently and consult experts before real-world application.

By using these cases, you accept this disclaimer and assume all risks.

# OpenFOAM 2-D Axisymmetric Lithium-Ion Battery Thermal Runaway Suite
**Six Cylindircal 18650 thermal-runaway + venting + combustion cases**  
(LCO · NMC · LFP · NCA at 100 %, NCA at 50 % and 25 % SOC)

All cases: OpenFOAM-v2406 | `reactingFoam` | 2-D axisymmetric wedge

### Reference experimental and numerical studies
Golubkov et al. (2014) RSC Adv 4:3633–3642 – https://doi.org/10.1039/C3RA45748F  
Golubkov et al. (2015) RSC Adv 5:57171–57186 – https://doi.org/10.1039/C5RA05897J  
Kim et al. (2021) J Power Sources 489:229496 – https://doi.org/10.1016/j.jpowsour.2021.229496

### Available simulation cases

| Folder                                                   | Cathode chemistry       | SOC   | Reference               |
|----------------------------------------------------------|-------------------------|-------|-------------------------|
| [`battery_flames_2D_LCO`](battery_flames_2D_LCO)         | LCO + NMC               | 100 % | Golubkov 2014, 2015     |
| [`battery_flames_2D_NMC`](battery_flames_2D_NMC)         | NMC                     | 100 % | Golubkov 2014, 2015     |
| [`battery_flames_2D_LFP`](battery_flames_2D_LFP)         | LFP                     | 100 % | Golubkov 2014, 2015     |
| [`battery_flames_2D_NCA100`](battery_flames_2D_NCA100)   | NCA                     | 100 % | Golubkov 2015, Kim 2021 |
| [`battery_flames_2D_NCA050`](battery_flames_2D_NCA050)   | NCA                     |  50 % | Golubkov 2015, Kim 2021 |
| [`battery_flames_2D_NCA025`](battery_flames_2D_NCA025)   | NCA                     |  25 % | Golubkov 2015, Kim 2021 |

### Code availability (pre-print stage)
The complete simulation cases accompanying the manuscript  
“**CFD Analysis of Battery Chemistry, State-of-Charge and CO2 Environment on Lithium-Ion Battery Fire Characteristics**”  
(by Chen Huang, in review)  
are publicly available in this repository:  
https://github.com/cenghuang-debug/battery-flame-2D

→ A permanent DOI will be created via Zenodo upon paper acceptance and will be added here and in the final published article.

Until then, please cite the dataset as:  
Chen Huang (2025) “CFD Analysis of Battery Chemistry, State-of-Charge and CO2 Environment on Lithium-Ion Battery Fire Characteristics”  
GitHub repository, https://github.com/cenghuang-debug/battery-flame-2D

### License
CC-BY-4.0 (you are free to use and modify the cases if you cite the repository and thereference papers).
