"""Observed energy imbalance and outgoing entropy flux from CERES EBAF-TOA (#51).

Lean version of the observational check of the entropy storage constraint
N/T (Section "Entropy Storage Implied by the Energy Imbalance"):

* annual global means 2001-2025 of absorbed solar radiation (ASR), outgoing
  longwave radiation (OLR) and net flux N;
* storage rate N/T for storage temperatures of 275-295 K, and N/T_e;
* outgoing entropy flux in the blackbody approximation,
  J = (4/3) OLR / T_e with T_e = (OLR / sigma)^(1/4), and its trend.

Input: data/ceres_ebaf_toa_ed4.2.1_global_monthly.csv (global monthly means
extracted from CERES_EBAF-TOA_Edition4.2.1_200003-202609.nc; to rebuild it,
run with --from-netcdf PATH). Outputs: results.md, fig_ceres_entropy.pdf/png.

Note: the EBAF net flux is anchored to in-situ ocean heat uptake for
2005-2015 (energy balanced), so its mean is not independent of the
ocean-based imbalance estimates; its interannual variability and trend come
from CERES.
"""
import csv
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
CSV = os.path.join(HERE, "data", "ceres_ebaf_toa_ed4.2.1_global_monthly.csv")
SIGMA = 5.670374419e-8
T_STORE = (275.0, 285.0, 295.0)
PERIODS = [(2001, 2025), (2001, 2012), (2006, 2018), (2013, 2025)]


def extract(nc_path):
    import netCDF4 as nc
    d = nc.Dataset(nc_path)
    t = nc.num2date(d["time"][:], d["time"].units, only_use_cftime_datetimes=False)
    with open(CSV, "w") as f:
        f.write(f"# CERES EBAF-TOA {d.version}, global monthly means (W m-2), "
                f"from {os.path.basename(nc_path)}\n# doi:{d.DOI}\n")
        f.write("year,month,solar,sw_up,lw_up,net\n")
        for i, x in enumerate(t):
            f.write(f"{x.year},{x.month},{d['gsolar_mon'][i]:.4f},{d['gtoa_sw_all_mon'][i]:.4f},"
                    f"{d['gtoa_lw_all_mon'][i]:.4f},{d['gtoa_net_all_mon'][i]:.4f}\n")


def annual():
    rows = list(csv.DictReader(l for l in open(CSV) if not l.startswith("#")))
    by_year = {}
    for r in rows:
        by_year.setdefault(int(r["year"]), []).append(r)
    out = {}
    for y, v in sorted(by_year.items()):
        if len(v) < 12:
            continue
        m = lambda k: sum(float(x[k]) for x in v) / 12
        olr = m("lw_up")
        te = (olr / SIGMA) ** 0.25
        out[y] = dict(asr=m("solar") - m("sw_up"), olr=olr, N=m("net"), Te=te,
                      J=4 / 3 * olr / te * 1e3)          # mW m-2 K-1
    return out


def mean(a, k, y0, y1):
    v = [a[y][k] for y in range(y0, y1 + 1)]
    return sum(v) / len(v)


def trend(a, k, y0, y1):
    """OLS trend per decade."""
    ys = list(range(y0, y1 + 1))
    x = [a[y][k] for y in ys]
    yb, xb = sum(ys) / len(ys), sum(x) / len(x)
    return 10 * sum((p - yb) * (q - xb) for p, q in zip(ys, x)) / sum((p - yb) ** 2 for p in ys)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--from-netcdf":
        extract(sys.argv[2])
    a = annual()
    y0, y1 = min(a), max(a)
    L = [f"# CERES EBAF-TOA Ed4.2.1: energy imbalance and outgoing entropy flux ({y0}-{y1})", "",
         "| Period | N (W m⁻²) | ASR | OLR | T_e (K) | N/T, 275–295 K | N/T_e | J_out |",
         "|---|---|---|---|---|---|---|---|"]
    for p in PERIODS:
        n, te = mean(a, "N", *p), mean(a, "Te", *p)
        L.append(f"| {p[0]}–{p[1]} | {n:.2f} | {mean(a,'asr',*p):.2f} | {mean(a,'olr',*p):.2f} | "
                 f"{te:.2f} | {n/T_STORE[1]*1e3:.1f} ({n/T_STORE[2]*1e3:.1f}–{n/T_STORE[0]*1e3:.1f}) | "
                 f"{n/te*1e3:.1f} | {mean(a,'J',*p):.1f} |")
    L += ["", "N/T, N/T_e and J_out in mW m⁻² K⁻¹.", "",
          f"Trends {y0}–{y1} (OLS, per decade): "
          + ", ".join(f"{k} {trend(a,k,y0,y1):+.2f}" for k in ("N", "asr", "olr", "Te", "J"))
          + " (W m⁻², K, mW m⁻² K⁻¹).",
          f"δOLR/T_e = {trend(a,'olr',y0,y1)/mean(a,'Te',y0,y1)*1e3:.2f} mW m⁻² K⁻¹ per decade "
          "(marginal blackbody relation, equal to the J_out trend)."]
    open(os.path.join(HERE, "results.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))

    ys = sorted(a)
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    ax[0].bar(ys, [a[y]["N"] for y in ys], color="#4a7fb5", width=0.8)
    for (p0, p1), v, lab in [((2006, 2018), 0.87, "IGCC 2006–2018"), ((2013, 2025), 1.12, "IGCC 2013–2025")]:
        ax[0].hlines(v, p0 - 0.4, p1 + 0.4, color="#333333", lw=2)
        ax[0].text(p1 + 0.5, v, lab, va="center", fontsize=8)
    ax[0].set(ylabel="N (W m$^{-2}$)", title="(a) Energy imbalance, CERES EBAF", xlim=(2000, 2031))
    jm = mean(a, "J", y0, y1)
    ax[1].plot(ys, [a[y]["J"] - jm for y in ys], color="#c0392b", lw=2, label=r"$J_\mathrm{out}$ anomaly")
    ax[1].plot(ys, [a[y]["N"] / T_STORE[1] * 1e3 for y in ys], color="#4a7fb5", lw=2,
               label=r"storage $N/T$ ($T$ = 285 K)")
    ax[1].axhline(0, color="#999999", lw=0.8)
    ax[1].set(ylabel="mW m$^{-2}$ K$^{-1}$", title="(b) Outgoing entropy flux and storage rate")
    ax[1].legend(frameon=False, fontsize=8)
    for x in ax:
        x.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(os.path.join(HERE, f"fig_ceres_entropy.{ext}"), dpi=150)


if __name__ == "__main__":
    main()
