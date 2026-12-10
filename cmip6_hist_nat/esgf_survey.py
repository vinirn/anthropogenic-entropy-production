"""
ESGF survey — CMIP6 models with DAMIP `hist-nat` and the variables required
by TheDiaTo (Lembo, Lunkeit & Lucarini, 2019, GMD) to compute the material
entropy production (issue #50, task 2).

Variable lists follow the ESMValTool code (diag_scripts/thermodyn_diagtool),
not its documentation page, which swaps some variables between methods:
  indirect (met: 1)  monthly 2D radiative + turbulent fluxes, ts
  direct   (met: 2)  monthly hfls hfss pr prsn ps ts rlut, hus (plev), uas vas
  Lorenz cycle       daily ta ua va wap (plev) + tas uas vas — needed for the
                     kinetic-energy dissipation term of the direct method;
                     without it TheDiaTo uses a constant 2.0 W m-2.

Queries go to the ESGF 1.5 bridge at ORNL (Solr-style API). Each response is
cached in cache/ so reruns are offline; delete a file to refresh it.

Outputs:
  esgf_availability.csv  — realizations per model and method
  esgf_availability.md   — same table in Markdown
"""

import csv, json, os, re, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

os.chdir(os.path.dirname(os.path.abspath(__file__)))
os.makedirs("cache", exist_ok=True)

ESGF_URL = "https://esgf-node.ornl.gov/esgf-1-5-bridge"

INDIRECT = ["rsdt", "rsut", "rlut", "rsds", "rsus", "rlds", "rlus", "ts", "hfls", "hfss"]
DIRECT   = ["hfls", "hfss", "pr", "prsn", "ps", "ts", "rlut", "hus", "uas", "vas"]
LEC_DAY  = ["ta", "ua", "va", "wap", "tas", "uas", "vas"]


# ── ESGF query with cache and retry on rate limiting ─────────────────────────
def esgf_facets(cache_name, facet, **filters):
    path = os.path.join("cache", cache_name + ".json")
    if os.path.exists(path):
        with open(path) as f:
            data = json.load(f)
    else:
        params = {"project": "CMIP6", "type": "Dataset", "latest": "true",
                  "limit": 0, "format": "application/solr+json",
                  "facets": facet, **filters}
        url = ESGF_URL + "?" + urllib.parse.urlencode(params)
        for attempt in range(6):
            try:
                with urllib.request.urlopen(url, timeout=300) as r:
                    data = json.load(r)
                if "facet_counts" in data:
                    break
            except Exception as exc:  # HTTP 429 and timeouts
                print(f"  retry {cache_name}: {exc}")
            time.sleep(10 * (attempt + 1))
        else:
            raise RuntimeError(f"ESGF query failed: {cache_name}")
        with open(path, "w") as f:
            json.dump(data, f)
    fc = data["facet_counts"]["facet_fields"][facet]
    return dict(zip(fc[::2], fc[1::2]))


def by_model(table, var, exp="hist-nat"):
    """Datasets per source_id (original copies only)."""
    return esgf_facets(f"src_{exp}_{table}_{var}", "source_id",
                       experiment_id=exp, table_id=table, variable_id=var,
                       replica="false")


def members(exp, table, var, model):
    """Distinct member_ids (realizations) of one model."""
    return list(esgf_facets(f"mem_{exp}_{table}_{var}_{model}", "member_id",
                            experiment_id=exp, table_id=table,
                            variable_id=var, source_id=model))


def run(jobs, workers=4):
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(lambda j: j[0](*j[1:]), jobs))


# ── 1. which models have each variable in hist-nat ───────────────────────────
amon_vars = sorted(set(INDIRECT + DIRECT))
res = run([(by_model, "Amon", v) for v in amon_vars] +
          [(by_model, "day", v) for v in LEC_DAY])
amon = dict(zip(amon_vars, res[:len(amon_vars)]))
day = dict(zip(LEC_DAY, res[len(amon_vars):]))

models = sorted(set().union(*amon.values()))
has = lambda src, vs, m: all(src[v].get(m, 0) > 0 for v in vs)
ok_ind = {m: has(amon, INDIRECT, m) for m in models}
ok_dir = {m: has(amon, DIRECT, m) for m in models}
ok_lec = {m: ok_dir[m] and has(day, LEC_DAY, m) for m in models}

# ── 2. realizations per model (rlut / hus / daily ta as proxies) ─────────────
jobs = []
for m in models:
    jobs += [(members, "hist-nat", "Amon", "rlut", m),
             (members, "historical", "Amon", "rlut", m),
             (members, "hist-nat", "Amon", "hus", m)]
    if ok_lec[m]:
        jobs += [(members, "hist-nat", "day", "ta", m),
                 (members, "historical", "day", "ta", m)]
run(jobs)  # fills the cache; the reads below are local

rows = []
for m in models:
    hn = members("hist-nat", "Amon", "rlut", m)
    hn_hus = members("hist-nat", "Amon", "hus", m)
    hist = members("historical", "Amon", "rlut", m)
    hn_day = members("hist-nat", "day", "ta", m) if ok_lec[m] else []
    hist_day = members("historical", "day", "ta", m) if ok_lec[m] else []
    missing = sorted([v for v in amon_vars if amon[v].get(m, 0) == 0] +
                     ["day." + v for v in LEC_DAY if day[v].get(m, 0) == 0])
    rows.append({
        "model": m,
        "hist_nat_indirect": len(hn) if ok_ind[m] else 0,
        "hist_nat_direct": len(hn_hus) if ok_dir[m] else 0,
        "hist_nat_direct_lec": len(hn_day),
        "historical_monthly": len(hist),
        "historical_daily3d": len(hist_day),
        "hist_nat_variants": ",".join(sorted({re.sub(r"^r\d+", "", x) for x in hn})),
        "missing_hist_nat": " ".join(missing),
    })

rows.sort(key=lambda r: (-r["hist_nat_direct_lec"], -r["hist_nat_direct"],
                         -r["hist_nat_indirect"], r["model"]))

# ── outputs ──────────────────────────────────────────────────────────────────
with open("esgf_availability.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)

hdr = ["Model", "Indirect", "Direct", "Direct + LEC",
       "historical (monthly / daily 3D)", "Variants", "Missing in hist-nat"]
with open("esgf_availability.md", "w") as f:
    f.write("Realizations of `hist-nat` per TheDiaTo method "
            f"(ESGF ORNL bridge, {time.strftime('%Y-%m-%d')}).\n\n")
    f.write("| " + " | ".join(hdr) + " |\n|" + "---|" * len(hdr) + "\n")
    for r in rows:
        f.write(f"| {r['model']} | {r['hist_nat_indirect']} | {r['hist_nat_direct']} "
                f"| {r['hist_nat_direct_lec']} | {r['historical_monthly']} / "
                f"{r['historical_daily3d']} | {r['hist_nat_variants']} "
                f"| {r['missing_hist_nat']} |\n")

print(f"{'model':16} {'ind':>4} {'dir':>4} {'lec':>4} {'hist':>5} {'hist3d':>6}")
for r in rows:
    print(f"{r['model']:16} {r['hist_nat_indirect']:4} {r['hist_nat_direct']:4} "
          f"{r['hist_nat_direct_lec']:4} {r['historical_monthly']:5} "
          f"{r['historical_daily3d']:6}")
