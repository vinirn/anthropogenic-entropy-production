"""
Figure 5 (Plotly version) — Anthropogenic entropy production rate
Three separate figures:
  fig5a — choropleth world map, country-level ṡ_anth
  fig5b — intensity bar chart by continent (mW m⁻² K⁻¹)
  fig5c — absolute contribution bar chart by continent (GW K⁻¹)

Data: Our World in Data / Energy Institute and EIA (2023), physical energy content
"""

import os
import plotly.graph_objects as go

from owid_data import area_by_code as load_area, energy_by_code, energy_by_entity, \
    temperature_by_code

os.chdir(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------------------
# 1. Data (Our World in Data; see owid_data.py and DATA_SOURCES.md)
#   - Energy: fixed year DATA_YEAR, the most recent with complete country
#     coverage; physical energy content (hydro, wind and solar counted as the
#     electricity they generate), see owid_data.energy_twh.
#   - Temperature: 1991-2020 climatological mean, not a single year.
# ---------------------------------------------------------------------------
DATA_YEAR = 2023
METHOD = "physical"

print("Loading energy, area and temperature data...")
total_by_code = energy_by_code(DATA_YEAR, METHOD)      # TWh/yr
area_by_code  = load_area()                            # km2
temp_by_code  = temperature_by_code()                  # K

# ---------------------------------------------------------------------------
# 2. Physical parameters
# ---------------------------------------------------------------------------

REGIONS = {"Africa", "Asia", "Europe", "North America", "South America", "Oceania"}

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
T_CONT = {
    "Africa": 298, "Asia": 284, "Europe": 283,
    "North America": 283, "South America": 298, "Oceania": 293,
}
EARTH_AREA_M2 = 5.101e14
T_GLOBAL      = 288.0
TWH_YR_TO_W   = 3.6e15 / (365.25 * 24 * 3600)

COLOR_TOTAL  = "#c0392b"
COLOR_FOSSIL = "#e67e22"

def s_intensity(twh, area_km2, T=T_GLOBAL):
    """mW m⁻² K⁻¹"""
    return twh * TWH_YR_TO_W / (area_km2 * 1e6) / T * 1e3

def s_absolute(twh, T=T_GLOBAL):
    """GW K⁻¹"""
    return twh * TWH_YR_TO_W / T / 1e9

# ---------------------------------------------------------------------------
# 3. Country-level ṡ_anth  (for the map)
#    Use T = T_GLOBAL for all countries (consistent with article's approach)
# ---------------------------------------------------------------------------

countries = []
missing_temp = 0
for code, (energy, name) in total_by_code.items():
    if code not in area_by_code:
        continue
    area_km2 = area_by_code[code][0]
    if area_km2 <= 0:
        continue
    # use country-specific T if available, else fall back to T_GLOBAL
    if code in temp_by_code:
        T_K = temp_by_code[code][0]
    else:
        T_K = T_GLOBAL
        missing_temp += 1
    si = s_intensity(energy, area_km2, T_K)
    countries.append({
        "code":        code,
        "name":        name,
        "energy_TWh":  energy,
        "area_km2":    area_km2,
        "T_K":         T_K,
        "s_intensity": si,
    })
print(f"Countries using T_GLOBAL fallback: {missing_temp}")

codes      = [c["code"]        for c in countries]
si_country = [c["s_intensity"] for c in countries]

print(f"Countries with data: {len(countries)}")

# ---------------------------------------------------------------------------
# 4. Continent-level quantities  (for bar charts)
# ---------------------------------------------------------------------------

total_TWh  = energy_by_entity(DATA_YEAR, REGIONS, METHOD)
fossil_TWh = energy_by_entity(DATA_YEAR, REGIONS, "fossil")

regions_by_intensity = sorted(REGIONS, key=lambda r: s_intensity(total_TWh[r], AREA_KM2[r], T_CONT[r]))
regions_by_absolute  = sorted(REGIONS, key=lambda r: s_absolute(total_TWh[r], T_CONT[r]))

si_total  = [s_intensity(total_TWh[r],  AREA_KM2[r], T_CONT[r]) for r in regions_by_intensity]
si_fossil = [s_intensity(fossil_TWh[r], AREA_KM2[r], T_CONT[r]) for r in regions_by_intensity]
sa_total  = [s_absolute(total_TWh[r],  T_CONT[r]) for r in regions_by_absolute]
sa_fossil = [s_absolute(fossil_TWh[r], T_CONT[r]) for r in regions_by_absolute]

s_global_intensity = (sum(total_TWh.values()) * TWH_YR_TO_W / EARTH_AREA_M2 / T_GLOBAL) * 1e3
LAND_AREA_M2 = sum(AREA_KM2.values()) * 1e6
s_land_intensity = (sum(total_TWh.values()) * TWH_YR_TO_W / LAND_AREA_M2 / T_GLOBAL) * 1e3
print(f"World total {DATA_YEAR}: {sum(total_TWh.values()):.0f} TWh = {sum(total_TWh.values())*3.6e-3:.0f} EJ")
print(f"Global mean (Earth surface): {s_global_intensity:.3f}; (continental area): {s_land_intensity:.3f} mW m-2 K-1")
s_global_absolute  = sum(s_absolute(total_TWh[r], T_CONT[r]) for r in REGIONS)

LAYOUT_BASE = dict(
    font=dict(family="Arial", size=12),
    paper_bgcolor="white",
    plot_bgcolor="#f9f9f9",
)

# ---------------------------------------------------------------------------
# 5a. Choropleth world map — country level
# ---------------------------------------------------------------------------

# clip colorscale using p95 of countries with area > 10 000 km²
# (excludes city-states like Singapore, Macao, Bahrain that distort the scale)
si_large = [c["s_intensity"] for c in countries if c["area_km2"] > 10_000]
si_large.sort()
zmax = si_large[int(len(si_large) * 0.95)]
print(f"Color scale max (p95, area > 10 000 km²): {zmax:.3f} mW m⁻² K⁻¹")

fig_map = go.Figure(go.Choropleth(
    locations=codes,
    z=si_country,
    text=[f"{c['name']}<br>ṡ<sub>anth</sub> = {c['s_intensity']:.3f} mW m⁻² K⁻¹"
          f"<br>T = {c['T_K']:.1f} K ({c['T_K']-273.15:.1f} °C)" for c in countries],
    colorscale=[
        [0.0,  "#fff5eb"],
        [0.1,  "#fdd0a2"],
        [0.25, "#fdae6b"],
        [0.45, "#f16913"],
        [0.70, "#d94801"],
        [1.0,  "#7f2704"],
    ],
    colorbar=dict(
        title=dict(text="mW m⁻² K⁻¹", font=dict(size=15)),
        tickfont=dict(size=14),
        thickness=16, len=0.75,
        x=0.90,
    ),
    zmin=0,
    zmax=zmax,
    marker_line_color="white",
    marker_line_width=0.3,
    hovertemplate="%{text}<extra></extra>",
))

fig_map.update_layout(
    **LAYOUT_BASE,
    height=480, width=1000,
    title=dict(
        text="Gross energy-use dissipation "
             "<i>ṡ</i><sub>anth</sub> = <i>p</i><sub>anth</sub> / <i>T</i> "
             f"— country level, {DATA_YEAR}",
        font=dict(size=18), x=0.5, xanchor="center",
    ),
    geo=dict(
        showframe=False,
        showcoastlines=True, coastlinecolor="white", coastlinewidth=0.4,
        showland=True, landcolor="#e0e0e0",
        showocean=True, oceancolor="#d0e8f5",
        showlakes=False,
        projection_type="natural earth",
        domain=dict(x=[0.0, 0.88], y=[0.0, 1.0]),
    ),
    margin=dict(t=40, b=0, l=0, r=0),
)

fig_map.write_html("fig5a_map.html")
fig_map.write_image("fig5a_map.pdf", width=1000, height=480)
fig_map.write_image("fig5a_map.png", width=1000, height=480, scale=2)
print("Saved: fig5a_map")

# ---------------------------------------------------------------------------
# 5b. Intensity bar chart
# ---------------------------------------------------------------------------

fig_int = go.Figure()

fig_int.add_trace(go.Bar(
    y=regions_by_intensity, x=si_total,
    orientation="h", name="All energy use",
    marker_color=COLOR_TOTAL, opacity=0.9,
    text=[f"{v:.3f}" for v in si_total],
    textposition="outside", textfont=dict(size=10),
    hovertemplate="%{y}: %{x:.3f} mW m⁻² K⁻¹<extra>Total</extra>",
))
fig_int.add_trace(go.Bar(
    y=regions_by_intensity, x=si_fossil,
    orientation="h", name="Fossil fuels only",
    marker_color=COLOR_FOSSIL, opacity=0.9,
    text=[f"{v:.3f}" for v in si_fossil],
    textposition="outside", textfont=dict(size=10),
    hovertemplate="%{y}: %{x:.3f} mW m⁻² K⁻¹<extra>Fossil</extra>",
))
fig_int.add_shape(
    type="line",
    x0=s_global_intensity, x1=s_global_intensity,
    y0=-0.5, y1=len(REGIONS) - 0.5,
    line=dict(dash="dash", color="black", width=1.5),
)
fig_int.add_annotation(
    x=s_global_intensity, y=len(REGIONS) - 0.5,
    text=f"global mean {s_global_intensity:.3f}",
    showarrow=False, xanchor="left", font=dict(size=9.5),
)

fig_int.update_layout(
    **LAYOUT_BASE,
    height=380, width=620,
    title=dict(
        text=f"Intensity — ṡ<sub>anth</sub> per unit area ({DATA_YEAR})",
        font=dict(size=13), x=0.5, xanchor="center",
    ),
    barmode="overlay",
    xaxis=dict(title="mW m⁻² K⁻¹", gridcolor="#e0e0e0", zeroline=False),
    yaxis=dict(tickfont=dict(size=11)),
    legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5),
    margin=dict(t=55, b=65, l=130, r=80),
)

fig_int.write_html("fig5b_intensity.html")
fig_int.write_image("fig5b_intensity.pdf", width=620, height=380)
fig_int.write_image("fig5b_intensity.png", width=620, height=380, scale=2)
print("Saved: fig5b_intensity")

# ---------------------------------------------------------------------------
# 5c. Absolute contribution bar chart
# ---------------------------------------------------------------------------

fig_abs = go.Figure()

fig_abs.add_trace(go.Bar(
    y=regions_by_absolute, x=sa_total,
    orientation="h", name="All energy use",
    marker_color=COLOR_TOTAL, opacity=0.9,
    text=[f"{v:.1f}" for v in sa_total],
    textposition="outside", textfont=dict(size=10),
    hovertemplate="%{y}: %{x:.1f} GW K⁻¹<extra>Total</extra>",
))
fig_abs.add_trace(go.Bar(
    y=regions_by_absolute, x=sa_fossil,
    orientation="h", name="Fossil fuels only",
    marker_color=COLOR_FOSSIL, opacity=0.9,
    text=[f"{v:.1f}" for v in sa_fossil],
    textposition="outside", textfont=dict(size=10),
    hovertemplate="%{y}: %{x:.1f} GW K⁻¹<extra>Fossil</extra>",
))
fig_abs.add_shape(
    type="line",
    x0=s_global_absolute, x1=s_global_absolute,
    y0=-0.5, y1=len(REGIONS) - 0.5,
    line=dict(dash="dash", color="black", width=1.5),
)
fig_abs.add_annotation(
    x=s_global_absolute, y=len(REGIONS) - 0.5,
    text=f"global total {s_global_absolute:.1f}",
    showarrow=False, xanchor="left", font=dict(size=9.5),
)

fig_abs.update_layout(
    **LAYOUT_BASE,
    height=380, width=620,
    title=dict(
        text=f"Absolute contribution — total ṡ<sub>anth</sub> per continent ({DATA_YEAR})",
        font=dict(size=13), x=0.5, xanchor="center",
    ),
    barmode="overlay",
    xaxis=dict(title="GW K⁻¹", gridcolor="#e0e0e0", zeroline=False),
    yaxis=dict(tickfont=dict(size=11)),
    legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5),
    margin=dict(t=55, b=65, l=130, r=80),
)

fig_abs.write_html("fig5c_absolute.html")
fig_abs.write_image("fig5c_absolute.pdf", width=620, height=380)
fig_abs.write_image("fig5c_absolute.png", width=620, height=380, scale=2)
print("Saved: fig5c_absolute")
