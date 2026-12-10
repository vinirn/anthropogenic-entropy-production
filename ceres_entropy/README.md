# CERES EBAF: energy imbalance and outgoing entropy flux (#51)

Lean observational check of the entropy storage constraint N/T
(section *Entropy Storage Implied by the Energy Imbalance* of the article).

| File | Content |
|---|---|
| `data/ceres_ebaf_toa_ed4.2.1_global_monthly.csv` | Global monthly means (W m⁻²) of incoming solar, reflected shortwave, outgoing longwave and net flux, 2000-03 to 2026-09, extracted from `CERES_EBAF-TOA_Edition4.2.1_200003-202609.nc` (doi:10.5067/TERRA-AQUA-NOAA20/CERES/EBAF-TOA_L3B004.2.1), downloaded 2026-12-10 |
| `ceres_entropy.py` | Annual means 2001–2025, N/T for 275–295 K, N/T_e, outgoing entropy flux J = (4/3) OLR/T_e and trends → `results.md`, `fig_ceres_entropy.pdf/png` |

The full NetCDF file (946 MB) is not versioned. It needs a NASA Earthdata
login (`~/.netrc`):

```
curl -n -L -c cookies -b cookies -O https://data.asdc.earthdata.nasa.gov/asdc-prod-protected/CERES/CERES_EBAF-TOA_Edition4.2.1/CERES_EBAF-TOA_Edition4.2.1_200003-202609.nc
python3 ceres_entropy.py --from-netcdf CERES_EBAF-TOA_Edition4.2.1_200003-202609.nc
```

Caveats: the EBAF net flux is anchored to in-situ ocean heat uptake, so its
mean is not independent of ocean-based imbalance estimates (its trend is).
J uses the blackbody approximation; a spectral calculation (Kato & Rose 2020)
is the natural next step.
