# CMIP6 `historical` vs. DAMIP `hist-nat` — material entropy production

Supporting code for issue #50 (Proposta A): estimate Δṡ_mat attributable to
industrialization with TheDiaTo (Lembo, Lunkeit & Lucarini, 2019, GMD), which
ships with ESMValTool as `recipe_thermodyn_diagtool.yml`.

## Files

| File | Content |
|---|---|
| `esgf_survey.py` | Queries ESGF for models with `hist-nat` and the variables each TheDiaTo method needs; counts realizations in `hist-nat` and `historical` |
| `cache/` | Raw ESGF facet responses (reruns are offline; delete a file to refresh it) |
| `esgf_availability.csv`, `.md` | Survey result |
| `make_recipe.py` | Writes one TheDiaTo recipe (indirect method) per experiment and realization into `recipes/` |
| `run_batch.sh` | For each `MODEL:MEMBER`: download, run ESMValTool for `hist-nat` and `historical`, collect, delete raw data |
| `collect_results.py` | Annual global means of TheDiaTo output plus corrected terms recomputed from the raw fields → `results/smat_annual.csv` |
| `analyze_results.py` | historical − hist-nat per model, multimodel statistics, CanESM5 noise → `results/summary.md`, `results/delta_*.csv`, `fig_delta_smat.pdf` |
| `correction_effects.py` | Effect of each correction to TheDiaTo and consistency checks → `results/correction_effects.md` |
| `cmip6_citations.py` | Data citations (DOI, creators) of each model's `historical` and `hist-nat` output from the DKRZ CMIP6 citation service → `results/cmip6_citations.json`, `results/cmip6_data.bib` (appended to `references.bib`), `results/cmip6_data_table.tex` (`tab:cmip6_data`) |
| `dataset_versions.py` | Version and grid of each CMIP6 dataset used, from the ESGF index → `results/cmip6_dataset_versions.csv`. The runs took the latest version but did not record it; the lookup was made on the same day (2026-12-10) |
| `results/done.txt` | Runs completed |

Run with `python3 esgf_survey.py` (standard library only). The S_mat
computation needs ESMValTool 2.15 in a micromamba env named `esmvaltool`
(with `prov` 3.2.3: 3.3.x breaks provenance); then
`./run_batch.sh MODEL:MEMBER ...` and `python analyze_results.py`.

## Corrected terms

TheDiaTo's indirect method has two artefacts in historical − hist-nat. Its
horizontal term subtracts the whole-period mean TOA budget, so changes in the
global imbalance N(t) leak in as −ΔN/T_E; its vertical term uses the surface
net radiation, which includes ocean heat uptake. `collect_results.py`
therefore also writes `s_hor_c` (each year's global-mean TOA budget
subtracted), `s_ver_turb` (turbulent fluxes `hfls + hfss`) and
`s_mat_c = s_ver_turb + s_hor_c`, the column used in the analysis.
`s_hor_c` is computed from annual means; TheDiaTo divides by T_E month by
month, which adds a nearly constant +1.2 to +2.0 mW m⁻² K⁻¹ (seasonal storage;
14 models) that cancels in the difference (−0.02 ± 0.03). In FGOALS-g3 N has an
offset of ~5 W m⁻², which shifts the published term by −11 mW m⁻² K⁻¹ in both runs.

## Variables per TheDiaTo method

Taken from the ESMValTool code; the documentation page swaps some variables
between methods.

- **Indirect** (`met: 1`): monthly `rsdt rsut rlut rsds rsus rlds rlus ts hfls hfss`
- **Direct** (`met: 2`): monthly `hfls hfss pr prsn ps ts rlut`, `hus` (plev), `uas vas`
- **Lorenz energy cycle** (kinetic-energy dissipation in the direct method):
  daily `ta ua va wap` (plev) and `tas uas vas`. Without it TheDiaTo sets the
  kinetic-energy entropy term to a constant 10 mW m⁻² K⁻¹, which cancels in
  historical − hist-nat.

## Caveats

- Pair each `hist-nat` member with `historical` of the same physics/forcing
  variant (CanESM5 has `p1`/`p2`; GISS-E2-1-G has `f1`–`f4`).
- The ESGF index is in migration; check availability again on the node used
  for download. Files that failed here: CESM2 hist-nat r1 `rlds` 1950–1999
  (bad checksum on every node; r2 used instead), NorESM2-LM (no realization
  complete in both experiments; left out), ACCESS-CM2 hist-nat `rsut`
  (checksum type `SHA256` in capitals breaks intake-esgf; file verified by hand).
