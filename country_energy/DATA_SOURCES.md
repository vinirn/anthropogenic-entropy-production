# Data sources

Data behind the country map (`fig5a_map`), the country table
(`table_top_countries`) and the continent charts. All series come from Our
World in Data (OWID) and are cached in `cache/`, which is versioned with the
repository so the figures can be rebuilt offline. `cache/downloads.txt` records
the date and URL of each download; delete a cache file to download it again.

| Cache file | Content | Original source | Downloaded |
|---|---|---|---|
| `owid-energy-data.csv` | Primary energy, fossil fuels, and hydro, wind and solar (consumption and electricity), TWh/yr; only these columns are kept | Energy Institute *Statistical Review of World Energy* and US EIA, via [owid/energy-data](https://github.com/owid/energy-data) | 2026-12-10 |
| `land-area-km.csv` | Land area, km² | World Bank, via OWID | 2026-12-10 |
| `average-annual-surface-temperature.csv` | Annual mean surface temperature, °C (1991–2020 mean used) | Berkeley Earth, via OWID | 2026-12-10 |

## Choices

- **Year**: 2023, the most recent with complete country coverage (218
  countries). In the download of 2026-12-10, 2024 had data for 79 countries and
  2025 for none.
- **Accounting method** (`owid_data.energy_twh`): the published series uses the
  substitution method, which counts electricity from hydro, wind and solar as
  the fossil input needed to generate it. The map and table use the physical
  energy content instead: those sources count as the electricity they supply
  (the substituted value times the year's conversion efficiency, 0.409 in
  2023), and nuclear as the heat released in the reactor (as published). World
  total 2023: 620 EJ (substitution) → 577 EJ (physical).
  `country_method_comparison.csv` lists the effect per country.
- **Coverage and temperature**: 218 countries have energy data in 2023; 14
  without land area are dropped, and 19 without temperature records use
  T = 288 K. Using 288 K for every country barely changes the ranking (rank
  correlation 0.9998 among countries larger than 10 000 km²); see
  `country_coverage_sensitivity.txt`, written by `table_top_countries.py`.
- **Precision**: the table gives ṡ_anth to two significant figures and T to 1 K.
- **Countries without a breakdown by source**: 139 of 218 countries in 2023
  (3 % of world energy use, mostly EIA-only data) have total primary energy
  only; no correction can be applied and their values are upper bounds (e.g.
  Paraguay).
- **Not included**: traditional biomass, which the Energy Institute series does
  not cover.

## Rebuilding

```
python3 table_top_countries.py      # table + country_method_comparison.csv
python3 fig5_map_plotly.py          # map and continent bar charts (needs plotly<6, kaleido==0.2.1)
python3 fig5_p_anth_continents.py   # continent chart (matplotlib)
```

`table_top_countries.tex` holds the rows of the country table of the article.

## Other numbers in the manuscript

| Quantity | Value | Source |
|---|---|---|
| Effective radiative forcing 1750–2025: total, CO₂, aerosols | 3.10 [2.35–3.83], 2.37, −0.96 W m⁻² (AR6, 1750–2019: 2.72) | Forster et al. (2026), IGCC 2025, Table 3 |
| Earth energy imbalance 2013–2025 | 1.12 [0.78–1.46] W m⁻² (90 % range; 2006–2018: 0.87) | Forster et al. (2026), Table 4 |
| Ocean share of heat uptake | 89 % (IGCC 2025: ~91 % for 1971–2018) | von Schuckmann et al. (2023) |
| Dietary energy supply | ~3000 kcal/day per capita (2023) | FAOSTAT food balances, via OWID `daily-per-capita-caloric-supply` (2026-12-10) |
| World population | 8.09 × 10⁹ (2023) | UN WPP 2024, via OWID energy dataset |
| Data-centre electricity | ~485 TWh (2025), ~1.5 % of electricity | IEA (2026), *Key Questions on Energy and AI*; checked against the report (2026-12-10) |
| Traditional biomass | ~40 EJ/yr (11 111 TWh in 2023, held constant by OWID after 2015; 1995–2014: 11 220–12 500 TWh) | Smil (2017), via OWID `global-energy-substitution` (2026-12-10) |
| Primary energy growth since 1900 | ×14 incl. traditional biomass (1900: 12 100 TWh; 2023: 172 100 TWh) | Smil (2017) + Energy Institute, via OWID `global-energy-substitution` |
| CMIP6 historical − hist-nat | see `cmip6_hist_nat/README.md` | ESGF |
