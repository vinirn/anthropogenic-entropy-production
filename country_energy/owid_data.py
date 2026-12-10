"""
Shared data access for the country and continent estimates of s_anth.

All series come from Our World in Data (OWID) and are cached in cache/ with
readable names; cache/downloads.txt records when and from where each file was
downloaded. Delete a cache file to download it again. The cached files are
versioned with the repository, so the figures can be rebuilt offline.

Energy (owid-energy-data.csv, Energy Institute and EIA via OWID), TWh per year:
  method="substitution"  primary energy as published: non-fossil electricity
                         counted as the fossil input needed to generate it
  method="physical"      physical energy content: hydro, wind and solar counted
                         as the electricity they supply rather than its fossil
                         equivalent; fossil fuels, biofuels, other renewables
                         and nuclear (heat released in the reactor) as in the
                         substitution series. The substituted hydro, wind and
                         solar consumption of each country is multiplied by the
                         year's conversion efficiency (world electricity over
                         world substituted consumption, ~0.4), so exported
                         electricity is not counted twice (e.g. Itaipu).
  method="fossil"        fossil fuels only
"""

import csv
import datetime
import io
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")

URL_ENERGY = "https://raw.githubusercontent.com/owid/energy-data/master/owid-energy-data.csv"
URL_AREA = ("https://ourworldindata.org/grapher/land-area-km.csv"
            "?v=1&csvType=full&useColumnShortNames=false")
URL_TEMP = ("https://ourworldindata.org/grapher/average-annual-surface-temperature.csv"
            "?v=1&csvType=full&useColumnShortNames=false")

ENERGY_COLS = ["country", "year", "iso_code", "primary_energy_consumption",
               "fossil_fuel_consumption"] + [
    f"{s}_{k}" for s in ("hydro", "wind", "solar") for k in ("consumption", "electricity")]

RENEWABLE_ELECTRIC = ("hydro", "wind", "solar")
TWH_YR_TO_W = 3.6e15 / (365.25 * 24 * 3600)


def _download(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req) as r:
        return r.read().decode("utf-8")


def fetch(name, url, keep=None):
    """Rows of cache/<name>.csv, downloading it first if absent.

    keep: optional list of columns to store (the full file is not cached).
    """
    path = os.path.join(CACHE, name + ".csv")
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        rows = list(csv.DictReader(io.StringIO(_download(url))))
        cols = keep or list(rows[0].keys())
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)
        with open(os.path.join(CACHE, "downloads.txt"), "a", encoding="utf-8") as f:
            f.write(f"{datetime.date.today().isoformat()}  {name}.csv  {url}\n")
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _num(row, col):
    try:
        return float(row[col])
    except (KeyError, ValueError):
        return 0.0


_EFFICIENCY = {}


def conversion_efficiency(year):
    """Ratio of electricity to substituted primary energy for hydro, wind and
    solar at world level in `year` (the substitution method's efficiency)."""
    year = str(year)
    if year not in _EFFICIENCY:
        w = next(r for r in energy_rows() if r["country"] == "World" and r["year"] == year)
        _EFFICIENCY[year] = (sum(_num(w, f"{s}_electricity") for s in RENEWABLE_ELECTRIC)
                             / sum(_num(w, f"{s}_consumption") for s in RENEWABLE_ELECTRIC))
    return _EFFICIENCY[year]


def energy_twh(row, method):
    """Energy use of one row (TWh/yr) under the given accounting method."""
    if method == "fossil":
        return _num(row, "fossil_fuel_consumption")
    total = _num(row, "primary_energy_consumption")
    if method == "substitution":
        return total
    if method == "physical":
        substituted = sum(_num(row, f"{s}_consumption") for s in RENEWABLE_ELECTRIC)
        return total - substituted * (1 - conversion_efficiency(row["year"]))
    raise ValueError(method)


_ROWS = None


def energy_rows():
    global _ROWS
    if _ROWS is None:
        _ROWS = fetch("owid-energy-data", URL_ENERGY, keep=ENERGY_COLS)
    return _ROWS


def energy_by_code(year, method="physical"):
    """{iso3: (TWh/yr, name)} for countries with primary energy in `year`."""
    out = {}
    for r in energy_rows():
        code = r["iso_code"].strip()
        if len(code) != 3 or r["year"] != str(year) or not r["primary_energy_consumption"]:
            continue
        out[code] = (energy_twh(r, method), r["country"])
    return out


def energy_by_entity(year, entities, method="physical"):
    """{entity: TWh/yr} for named aggregates such as continents or World."""
    return {r["country"]: energy_twh(r, method) for r in energy_rows()
            if r["country"] in entities and r["year"] == str(year)
            and r["primary_energy_consumption"]}


def _value_col(rows):
    return next(c for c in rows[0] if c not in ("Entity", "Code", "Year"))


def area_by_code():
    """{iso3: (land area km2, name)}, most recent year per country."""
    rows = fetch("land-area-km", URL_AREA)
    col, best = _value_col(rows), {}
    for r in rows:
        code = r.get("Code", "").strip()
        if len(code) != 3:
            continue
        try:
            year, val = int(r["Year"]), float(r[col])
        except ValueError:
            continue
        if code not in best or year > best[code][0]:
            best[code] = (year, val, r["Entity"])
    return {k: (v[1], v[2]) for k, v in best.items()}


def temperature_by_code(y0=1991, y1=2020):
    """{iso3: (mean surface temperature in K over y0..y1, name)}."""
    rows = fetch("average-annual-surface-temperature", URL_TEMP)
    col, acc = _value_col(rows), {}
    for r in rows:
        code = r.get("Code", "").strip()
        if len(code) != 3:
            continue
        try:
            year, val = int(r["Year"]), float(r[col])
        except ValueError:
            continue
        if y0 <= year <= y1:
            s, n, name = acc.get(code, (0.0, 0, r["Entity"]))
            acc[code] = (s + val, n + 1, name)
    return {k: (s / n + 273.15, name) for k, (s, n, name) in acc.items() if n}
