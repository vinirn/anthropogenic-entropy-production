# Anthropogenic entropy production: code and data

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25069020.svg)](https://doi.org/10.5281/zenodo.25069020)

Code and data behind the article *Gross and Net Anthropogenic Entropy
Production: An Accounting Framework for the Earth System* (M. V. C. Henriques).

| Folder | What it produces | Article |
|---|---|---|
| [`country_energy/`](country_energy) | Country-level gross energy-use dissipation ṡ_anth = p_anth/T (2023): map, top-20 table, continent totals, physical vs substitution accounting, coverage and temperature sensitivity. Cached Our World in Data series; sources and dates in [`DATA_SOURCES.md`](country_energy/DATA_SOURCES.md) | Section *Spatial Distribution*, country map, top-20 table |
| [`cmip6_hist_nat/`](cmip6_hist_nat) | Material entropy production in CMIP6 `historical` vs DAMIP `hist-nat` (15 models): ESMValTool/TheDiaTo recipes, corrected terms and the effect of each correction, annual global means, multimodel statistics, CMIP6 data citations and dataset versions | Section *Material Entropy Production in Paired CMIP6 Simulations*, CMIP6 figure and data table, Appendix A |
| [`ceres_entropy/`](ceres_entropy) | Energy imbalance and outgoing entropy flux from CERES EBAF-TOA Ed4.2.1 (2001–2025), storage rate N/T | Section *Entropy Storage Implied by the Energy Imbalance* |
| [`figure1/`](figure1) | TikZ source of the schematic (Figure 1) | Figure 1 |

Each folder has its own README or documentation with the steps to rebuild
its outputs.

## Requirements

Python 3.10+ with the packages in [`requirements.txt`](requirements.txt).
The CMIP6 analysis additionally needs [ESMValTool](https://www.esmvaltool.org/)
2.15 and access to ESGF; the full CERES file needs a NASA Earthdata login.
All outputs used in the article are included, so the figures and tables can be
checked without rerunning these steps.

## How to cite

Henriques, M. V. C. (2026). *Anthropogenic entropy production: code and data*. Zenodo. https://doi.org/10.5281/zenodo.25069020

This DOI always resolves to the latest version. The version-specific DOIs are listed on its Zenodo page.

## License

Code: MIT License. Text, figures and derived data: CC BY 4.0. Third-party data
(Our World in Data, CERES, CMIP6) keep their providers' terms. See [`LICENSE`](LICENSE).
