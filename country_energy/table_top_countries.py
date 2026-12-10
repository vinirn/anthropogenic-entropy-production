"""
Table — Top countries by anthropogenic entropy production intensity
ṡ_anth = p_anth / T  (mW m⁻² K⁻¹)

Outputs:
  table_top_countries.pdf   — figure-quality table for the article
  table_top_countries.tex   — LaTeX snippet (\\input{}-ready)
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from owid_data import TWH_YR_TO_W, area_by_code as load_area, energy_by_code, \
    temperature_by_code

os.chdir(os.path.dirname(os.path.abspath(__file__)))

T_GLOBAL  = 288.0
DATA_YEAR = 2023        # most recent year with complete country coverage

# ── 1. Load data (physical energy content; substitution kept for comparison) ──
print("Loading data (from cache if available)…")
total_by_code = energy_by_code(DATA_YEAR, "physical")
subst_by_code = energy_by_code(DATA_YEAR, "substitution")
area_by_code  = load_area()
temp_by_code  = temperature_by_code()

# ── 2. Compute ṡ_anth for every country ───────────────────────────────────────
records = []
for code, (energy_TWh, name) in total_by_code.items():
    if code not in area_by_code:
        continue
    area_km2 = area_by_code[code][0]
    if area_km2 <= 0:
        continue
    T_K = temp_by_code[code][0] if code in temp_by_code else T_GLOBAL
    p_anth = energy_TWh * TWH_YR_TO_W / (area_km2 * 1e6)
    s_anth = p_anth / T_K * 1e3
    records.append(dict(
        code=code, name=name,
        energy_TWh=energy_TWh,
        area_km2=area_km2,
        T_K=T_K,
        s_anth=s_anth,
        s_subst=subst_by_code[code][0] * TWH_YR_TO_W / (area_km2 * 1e6) / T_K * 1e3,
    ))

records.sort(key=lambda r: r["s_anth"], reverse=True)

TOP_N     = 20
large     = [r for r in records if r["area_km2"] > 10_000]
top_all   = records[:TOP_N]
top_large = large[:TOP_N]

print(f"Countries with data: {len(records)}")
print(f"Top-1 (all):   {top_all[0]['name']}  {top_all[0]['s_anth']:.3f} mW m⁻² K⁻¹")
print(f"Top-1 (large): {top_large[0]['name']}  {top_large[0]['s_anth']:.3f} mW m⁻² K⁻¹")

# ── 2b. Effect of the accounting method (physical vs substitution) ────────────
with open("country_method_comparison.csv", "w", encoding="utf-8") as f:
    f.write("code,country,energy_physical_TWh,energy_substitution_TWh,"
            "s_physical,s_substitution,ratio\n")
    for r in sorted(records, key=lambda r: r["s_anth"] / r["s_subst"] if r["s_subst"] else 1):
        e_sub = subst_by_code[r["code"]][0]
        f.write(f"{r['code']},\"{r['name']}\",{r['energy_TWh']:.1f},{e_sub:.1f},"
                f"{r['s_anth']:.4f},{r['s_subst']:.4f},"
                f"{r['s_anth'] / r['s_subst'] if r['s_subst'] else 1:.3f}\n")
print("Saved: country_method_comparison.csv")

# ── 2c. Coverage and sensitivity to T (country mean vs fixed 288 K) ───────────
n_no_area = sum(1 for c in total_by_code if c not in area_by_code)
n_no_T    = sum(1 for r in records if r["code"] not in temp_by_code)
fixed = sorted(large, key=lambda r: r["s_anth"] * r["T_K"], reverse=True)
rank_fixed = {r["code"]: i for i, r in enumerate(fixed, 1)}
shifts = [abs(i - rank_fixed[r["code"]]) for i, r in enumerate(top_large, 1)]
top_fixed = {r["code"] for r in fixed[:TOP_N]}
n = len(large)
rk = {r["code"]: i for i, r in enumerate(large, 1)}
rho = 1 - 6 * sum((rk[c] - rank_fixed[c]) ** 2 for c in rk) / (n * (n * n - 1))
ratios = [r["T_K"] / T_GLOBAL for r in records]
summary = (
    f"year {DATA_YEAR}\n"
    f"countries with energy data: {len(total_by_code)}\n"
    f"  without land area (dropped): {n_no_area}\n"
    f"  mapped: {len(records)}, of which without temperature (T = {T_GLOBAL:.0f} K): {n_no_T}\n"
    f"  land area > 10 000 km2: {n}\n"
    f"T / {T_GLOBAL:.0f} K across countries: {min(ratios):.3f} to {max(ratios):.3f}\n"
    f"fixed T = {T_GLOBAL:.0f} K vs country T, countries > 10 000 km2:\n"
    f"  Spearman rank correlation: {rho:.4f}\n"
    f"  top-{TOP_N} rank shifts: max {max(shifts)}, mean {sum(shifts)/len(shifts):.2f}\n"
    f"  top-{TOP_N} membership changes: {len({r['code'] for r in top_large} - top_fixed)}\n"
)
with open("country_coverage_sensitivity.txt", "w", encoding="utf-8") as f:
    f.write(summary)
print(summary + "Saved: country_coverage_sensitivity.txt")

def sig2(x):
    """Two significant figures for values between 1 and 100."""
    return f"{x:.0f}" if x >= 10 else f"{x:.1f}"

# ── 3. Helper to format area ──────────────────────────────────────────────────
def fmt_area(km2):
    if km2 >= 1e6:
        return f"{km2/1e6:.2f}M"
    if km2 >= 1e3:
        return f"{km2/1e3:.0f}k"
    return f"{km2:.0f}"

def make_rows(data):
    return [[str(i),
             r["name"],
             f"{r['energy_TWh']:,.0f}",
             fmt_area(r["area_km2"]),
             f"{r['T_K']:.0f}",
             sig2(r["s_anth"])]
            for i, r in enumerate(data, 1)]

HEADERS = ["Rank", "Country", "Energy\n(TWh yr⁻¹)",
           "Area (km²)", "T (K)", "ṡ_anth\n(mW m⁻² K⁻¹)"]
COL_W   = [0.06, 0.30, 0.16, 0.12, 0.10, 0.18]

# ── 4. PDF figure ─────────────────────────────────────────────────────────────
fig, axes = plt.subplots(1, 2, figsize=(14, 7.5))
fig.suptitle(
    "Top 20 countries by anthropogenic entropy production intensity\n"
    r"$\dot{s}_\mathrm{anth} = p_\mathrm{anth}/T$  (mW m$^{-2}$ K$^{-1}$),  " + str(DATA_YEAR),
    fontsize=12, fontweight="bold", y=0.98,
)

HEADER_COLOR = "#2c3e50"
ROW_COLORS   = ["#fdebd0", "#fef9e7", "#eafaf1"]  # top-3 highlight

for ax, subtitle, data in zip(
    axes,
    ["(a) All countries", "(b) Countries with area > 10 000 km²"],
    [top_all, top_large],
):
    ax.axis("off")
    ax.set_title(subtitle, fontsize=10, pad=6)
    tbl = ax.table(
        cellText=make_rows(data),
        colLabels=HEADERS,
        colWidths=COL_W,
        loc="center",
        cellLoc="center",
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8)
    tbl.scale(1, 1.35)
    for j in range(len(HEADERS)):
        cell = tbl[0, j]
        cell.set_facecolor(HEADER_COLOR)
        cell.set_text_props(color="white", fontweight="bold")
    for i in range(1, TOP_N + 1):
        fc = (ROW_COLORS[i - 1] if i <= 3
              else ("#f0f0f0" if i % 2 == 0 else "white"))
        for j in range(len(HEADERS)):
            tbl[i, j].set_facecolor(fc)

plt.tight_layout(rect=[0, 0, 1, 0.95])
fig.savefig("table_top_countries.pdf", bbox_inches="tight", dpi=150)
plt.close()
print("Saved: table_top_countries.pdf")

# ── 5. LaTeX snippet (large countries only) ───────────────────────────────────
def latex_esc(s):
    return (s.replace("&", r"\&").replace("%", r"\%")
             .replace("_", r"\_").replace("#", r"\#"))

lines = [
    r"\begin{table}[ht]",
    r"\centering",
    (r"\caption{Top 20 countries by anthropogenic entropy production intensity "
     r"$\dot{s}_\mathrm{anth} = p_\mathrm{anth}/T$ "
     r"(mW\,m$^{-2}$\,K$^{-1}$) for " + str(DATA_YEAR) + r", restricted to countries with land area "
     r"exceeding 10\,000\,km$^2$. "
     r"Energy use (physical energy content, with hydro, wind and solar "
     r"counted as the electricity they supply): \citet{energyinstitute2025}; "
     r"land area: \citet{worldbank_area}; "
     r"surface temperature, 1991--2020 mean: \citet{berkeleyearth_temp}. "
     r"Countries are ranked by unrounded values.}"),
    r"\label{tab:top_countries}",
    r"\begin{tabular}{rlrrrr}",
    r"\toprule",
    (r"Rank & Country & Energy (TWh\,yr$^{-1}$) & Area (km$^2$) "
     r"& $T$ (K) & $\dot{s}_\mathrm{anth}$ (mW\,m$^{-2}$\,K$^{-1}$) \\"),
    r"\midrule",
]
for i, r in enumerate(top_large, 1):
    area_str = f"{r['area_km2']:,.0f}".replace(",", "{,}")
    lines.append(
        f"{i} & {latex_esc(r['name'])} & "
        f"{r['energy_TWh']:,.0f} & "
        f"${area_str}$ & "
        f"{r['T_K']:.0f} & "
        f"{sig2(r['s_anth'])} \\\\"
    )
lines += [r"\bottomrule", r"\end{tabular}", r"\end{table}"]

with open("table_top_countries.tex", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("Saved: table_top_countries.tex")
