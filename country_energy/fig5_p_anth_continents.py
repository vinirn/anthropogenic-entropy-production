"""
Figure 5 — Anthropogenic entropy production rate (ds_anth/dt) by continent

Two panels:
  Left:  intensity  — ṡ_anth per unit area (mW m⁻² K⁻¹)
  Right: absolute   — total ṡ_anth integrated over continental area (GW K⁻¹)

Data sources:
  - Energy: Our World in Data / Energy Institute and EIA (2023), physical energy content
  - Continental temperatures: mean annual surface air temperature

Usage: python fig5_p_anth_continents.py
"""

import os

import matplotlib.pyplot as plt
import numpy as np

from owid_data import energy_by_entity

os.chdir(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# 1. Energy data (Our World in Data, cached; see owid_data.py)
# ---------------------------------------------------------------------------

DATA_YEAR = 2023
REGIONS = {"Africa", "Asia", "Europe", "North America", "South America", "Oceania"}

total_TWh  = energy_by_entity(DATA_YEAR, REGIONS, "physical")
fossil_TWh = energy_by_entity(DATA_YEAR, REGIONS, "fossil")

# ---------------------------------------------------------------------------
# 2. Physical constants and continental parameters
# ---------------------------------------------------------------------------

AREA_KM2 = {
    "Africa":        30_370_000,
    # OWID assigns all of Russia to Europe; its Asian part (~13.1 Mkm2)
    # is therefore moved from Asia to Europe so energy and area match.
    "Asia":          44_580_000 - 13_100_000,
    "Europe":        10_530_000 + 13_100_000,
    "North America": 24_710_000,
    "South America": 17_840_000,
    "Oceania":        8_530_000,
}

# Mean annual surface air temperature by continent (K)
# Sources: standard climatological values
T_CONT = {
    "Africa":        298,   # ~25°C
    "Asia":          284,   # ~11°C
    "Europe":        283,   # ~10°C
    "North America": 283,   # ~10°C
    "South America": 298,   # ~25°C
    "Oceania":       293,   # ~20°C
}

EARTH_AREA_M2 = 5.101e14        # total Earth surface (land + ocean), m²
T_GLOBAL      = 288.0           # global mean surface temperature, K
TWH_YR_TO_W   = 3.6e15 / (365.25 * 24 * 3600)

def s_anth(twh_yr, area_km2, T_K):
    """Entropy production rate in mW m⁻² K⁻¹."""
    p = twh_yr * TWH_YR_TO_W / (area_km2 * 1e6)   # W/m²
    return (p / T_K) * 1e3                          # mW/m²/K


# ---------------------------------------------------------------------------
# 4. Compute and print table
# ---------------------------------------------------------------------------

regions_sorted = sorted(REGIONS,
                        key=lambda r: s_anth(total_TWh[r], AREA_KM2[r], T_CONT[r]))

world_total_TWh = sum(total_TWh.values())
s_global_total  = (world_total_TWh * TWH_YR_TO_W / EARTH_AREA_M2 / T_GLOBAL) * 1e3
s_global_fossil = (sum(fossil_TWh.values()) * TWH_YR_TO_W / EARTH_AREA_M2 / T_GLOBAL) * 1e3

print(f"\n{'Region':<18} {'T (K)':>6} {'ṡ_anth total':>14} {'ṡ_anth fossil':>14}")
print("-" * 58)
for r in reversed(regions_sorted):
    st = s_anth(total_TWh[r],  AREA_KM2[r], T_CONT[r])
    sf = s_anth(fossil_TWh[r], AREA_KM2[r], T_CONT[r])
    print(f"{r:<18} {T_CONT[r]:>6}  {st:>12.4f}  {sf:>12.4f}  mW m⁻² K⁻¹")
print("-" * 58)
print(f"{'Global mean':<18} {T_GLOBAL:>6.0f}  {s_global_total:>12.4f}  "
      f"{s_global_fossil:>12.4f}  mW m⁻² K⁻¹")

# ---------------------------------------------------------------------------
# 5. Absolute entropy production per continent (GW K⁻¹)
#    = ṡ_anth (mW m⁻² K⁻¹) × area (m²)  →  convert to GW/K
# ---------------------------------------------------------------------------

def s_abs_GW(twh_yr, area_km2, T_K):
    """Total entropy production integrated over continental area, in GW K⁻¹."""
    watts = twh_yr * TWH_YR_TO_W           # total power (W)
    return (watts / T_K) / 1e9             # W/K → GW/K

# sort left panel by intensity (per area)
regions_sorted_intensity = sorted(
    REGIONS, key=lambda r: s_anth(total_TWh[r], AREA_KM2[r], T_CONT[r])
)

# sort right panel by absolute contribution
regions_sorted_absolute = sorted(
    REGIONS, key=lambda r: s_abs_GW(total_TWh[r], AREA_KM2[r], T_CONT[r])
)

s_total_int  = [s_anth(total_TWh[r],  AREA_KM2[r], T_CONT[r]) for r in regions_sorted_intensity]
s_fossil_int = [s_anth(fossil_TWh[r], AREA_KM2[r], T_CONT[r]) for r in regions_sorted_intensity]

s_total_abs  = [s_abs_GW(total_TWh[r],  AREA_KM2[r], T_CONT[r]) for r in regions_sorted_absolute]
s_fossil_abs = [s_abs_GW(fossil_TWh[r], AREA_KM2[r], T_CONT[r]) for r in regions_sorted_absolute]

world_total_TWh = sum(total_TWh.values())
s_global_mean_intensity = (world_total_TWh * TWH_YR_TO_W / EARTH_AREA_M2 / T_GLOBAL) * 1e3
s_global_abs = sum(s_abs_GW(total_TWh[r], AREA_KM2[r], T_CONT[r]) for r in REGIONS)

# ---------------------------------------------------------------------------
# 6. Figure
# ---------------------------------------------------------------------------

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.5))

bar_h = 0.38

# --- Left panel: intensity (mW m⁻² K⁻¹) ---
y1 = np.arange(len(regions_sorted_intensity))

ax1.barh(y1 + bar_h/2, s_total_int,  height=bar_h, color="#c0392b",
         label="All energy use")
ax1.barh(y1 - bar_h/2, s_fossil_int, height=bar_h, color="#e67e22",
         label="Fossil fuels only")
ax1.axvline(s_global_mean_intensity, color="black", linestyle="--", linewidth=1.3,
            label=f"Global mean ({s_global_mean_intensity:.3f})")

ax1.set_yticks(y1)
ax1.set_yticklabels(regions_sorted_intensity, fontsize=11)
ax1.set_xlabel(r"$\dot{s}_\mathrm{anth}$ (mW m$^{-2}$ K$^{-1}$)", fontsize=12)
ax1.set_title(f"Intensity — entropy production\nper unit area ({DATA_YEAR})", fontsize=11)
ax1.legend(fontsize=9, loc="lower right")
ax1.grid(axis="x", linestyle=":", alpha=0.5)

for i, (st, sf) in enumerate(zip(s_total_int, s_fossil_int)):
    ax1.text(st + 0.01, i + bar_h/2, f"{st:.3f}", va="center", fontsize=8.5)

# --- Right panel: absolute (GW K⁻¹) ---
y2 = np.arange(len(regions_sorted_absolute))

ax2.barh(y2 + bar_h/2, s_total_abs,  height=bar_h, color="#c0392b",
         label="All energy use")
ax2.barh(y2 - bar_h/2, s_fossil_abs, height=bar_h, color="#e67e22",
         label="Fossil fuels only")
ax2.axvline(s_global_abs, color="black", linestyle="--", linewidth=1.3,
            label=f"Global total ({s_global_abs:.1f} GW K⁻¹)")

ax2.set_yticks(y2)
ax2.set_yticklabels(regions_sorted_absolute, fontsize=11)
ax2.set_xlabel(r"$\dot{S}_\mathrm{anth}$ (GW K$^{-1}$)", fontsize=12)
ax2.set_title(f"Absolute — total entropy production\nper continent ({DATA_YEAR})", fontsize=11)
ax2.legend(fontsize=9, loc="lower right")
ax2.grid(axis="x", linestyle=":", alpha=0.5)

for i, (st, sf) in enumerate(zip(s_total_abs, s_fossil_abs)):
    ax2.text(st + 0.3, i + bar_h/2, f"{st:.1f}", va="center", fontsize=8.5)

plt.tight_layout()
plt.savefig("fig5_entropy_production_continents.pdf", dpi=150)
plt.savefig("fig5_entropy_production_continents.png", dpi=150)
print("\nFigure saved: fig5_entropy_production_continents.pdf / .png")
