"""
Version and grid of every CMIP6 dataset used, from the ESGF index.

For each run in results/done.txt, both experiments and the ten Amon variables
of the indirect method, looks up the latest dataset version that ESGF lists.
Writes results/cmip6_dataset_versions.csv. Standard library only.

The runs (9-10 December 2026) downloaded the latest version but did not
record it; this lookup was made on the date in the file, right after them.
"""
import csv, datetime, json, os, time, urllib.parse, urllib.request
os.chdir(os.path.dirname(os.path.abspath(__file__)))
URL = "https://esgf-node.ornl.gov/esgf-1-5-bridge"
VARS = "rsdt rsut rlut rsds rsus rlds rlus ts hfls hfss".split()

def query(**kw):
    q = [("project", "CMIP6"), ("type", "Dataset"), ("limit", "200"),
         ("format", "application/solr+json")] + list(kw.items())
    for k in range(4):
        try:
            with urllib.request.urlopen(URL + "?" + urllib.parse.urlencode(q), timeout=90) as f:
                return json.load(f)["response"]
        except Exception:
            time.sleep(5 * (k + 1))
    raise SystemExit(f"ESGF query failed: {kw}")

one = lambda v: v[0] if isinstance(v, list) else v
today = datetime.date.today().isoformat()
rows, missing = [], []
for run in open("results/done.txt").read().split():
    model, member = run.rsplit("_", 1)
    for exp in ("historical", "hist-nat"):
        r = query(source_id=model, variant_label=member, experiment_id=exp,
                  table_id="Amon", variable_id=",".join(VARS))
        if r["numFound"] > 200:
            raise SystemExit("truncated result")
        best = {}
        for d in r["docs"]:
            k = one(d["variable_id"]), one(d["grid_label"])
            best[k] = max(best.get(k, ""), str(one(d["version"])))
        for v in VARS:
            hit = sorted((g, ver) for (vv, g), ver in best.items() if vv == v)
            if not hit:
                missing.append((model, member, exp, v))
            for g, ver in hit:
                rows.append([model, member, exp, "Amon", v, g, "v" + ver.lstrip("v"), today])
with open("results/cmip6_dataset_versions.csv", "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("model member experiment table variable grid version checked".split())
    w.writerows(rows)
print(len(rows), "rows; missing:", missing)
grids = {}
for r in rows: grids.setdefault(tuple(r[:5]), []).append(r[5])
print("more than one grid:", [k for k, g in grids.items() if len(g) > 1])
