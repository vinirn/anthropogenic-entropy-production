"""Fetch the data citations (DOI, creators, title, year) of the CMIP6 datasets
used in the historical vs hist-nat comparison, as required by the CMIP6 terms
of use, and write BibTeX entries and a LaTeX table.

Source: ESGF search (dataset citation_url) -> DKRZ CMIP6 citation service.
Outputs: results/cmip6_citations.json (cache), results/cmip6_data.bib,
results/cmip6_data_table.tex
"""
import csv
import json
import os
import re
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
SEARCH = "https://esgf-node.ornl.gov/esgf-1-5-bridge"
CACHE = os.path.join(RES, "cmip6_citations.json")
CITE = "https://cera-www.dkrz.de/WDCC/meta/CMIP6"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "cmip6-citations/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def used_runs():
    """(model, member) pairs from delta_summary.csv, primary members only."""
    with open(os.path.join(RES, "delta_summary.csv")) as f:
        return [(r["model"], r["member"]) for r in csv.DictReader(f)
                if r["primary"] == "True"]


def citation(model, member, exp):
    q = dict(project="CMIP6", source_id=model, experiment_id=exp,
             member_id=member, variable_id="tas", table_id="Amon",
             type="Dataset", format="application/solr+json", limit=1)
    docs = get(SEARCH + "?" + urllib.parse.urlencode(q))["response"]["docs"]
    if not docs:
        raise RuntimeError(f"no dataset for {model} {member} {exp}")
    act, inst = docs[0]["activity_id"][0], docs[0]["institution_id"][0]
    # Experiment-level record (the granularity the CMIP6 terms of use ask to cite);
    # dataset-level citation_url links are stale for some models.
    rec = get(f"{CITE}/CMIP6.{act}.{inst}.{model}.{exp}.json")
    return dict(
        model=model, member=member, experiment=exp,
        activity=act, institution=inst,
        doi=rec["identifier"]["id"],
        year=rec["publicationYear"],
        title=rec["titles"][0],
        creators=[c["creatorName"] for c in rec["creators"]],
    )


def main():
    cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
    for model, member in used_runs():
        for exp in ("historical", "hist-nat"):
            key = f"{model}|{exp}"
            if key not in cache:
                print("fetching", key)
                cache[key] = citation(model, member, exp)
    json.dump(cache, open(CACHE, "w"), indent=1, ensure_ascii=False)

    bib, rows = [], {}
    for key, c in sorted(cache.items()):
        k = "cmip6_" + re.sub(r"[^a-z0-9]", "", (c["model"] + c["experiment"]).lower())
        c["key"] = k
        # Institutional creators in braces; use their acronym, e.g. "... (NASA/GISS)"
        names = [n if "," in n else "{" + (re.findall(r"\((.+)\)", n) or [n])[-1] + "}"
                 for n in c["creators"]]
        authors = " and ".join(names[:5]) + (" and others" if len(names) > 5 else "")
        bib.append(
            f"@misc{{{k},\n  author = {{{authors}}},\n  title = {{{{{c['title']}}}}},\n"
            f"  publisher = {{Earth System Grid Federation}},\n  year = {{{c['year']}}},\n"
            f"  doi = {{{c['doi']}}}\n}}\n")
        rows.setdefault(c["model"], {})[c["experiment"]] = c
    open(os.path.join(RES, "cmip6_data.bib"), "w").write("\n".join(bib))

    lines = [r"\begin{tabular}{llll}", r"\toprule",
             r"Model & Member & \texttt{historical} & \texttt{hist-nat} \\", r"\midrule"]
    for model in sorted(rows, key=str.lower):
        h, n = rows[model]["historical"], rows[model]["hist-nat"]
        lines.append(f"{model} & {h['member']} & \\citet{{{h['key']}}} & \\citet{{{n['key']}}} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    open(os.path.join(RES, "cmip6_data_table.tex"), "w").write("\n".join(lines) + "\n")
    print(f"{len(cache)} citations; wrote cmip6_data.bib and cmip6_data_table.tex")


if __name__ == "__main__":
    main()
