"""Summarise E1 runs (results/e1_runs.csv) into tables and figures.

Outputs (in --outdir):
  e1_summary_A.csv   success / time / coverage / fragmentation / spread per cell
  e1_summary_B.csv   same for the k sweep
  e1_success_time.png  2x2 design: success rate and completion time vs m
  e1_k_sweep.png       k sweep vs metric baseline (m = 4)
"""
import argparse
import csv
import os
from collections import defaultdict

import numpy as np

LABEL = {("metric", "metric"): "Metric evaders, metric herders (paper)",
         ("topological", "metric"): "Starling evaders, metric herders",
         ("metric", "topological"): "Metric evaders, topological herders",
         ("topological", "topological"): "Starling evaders, topological herders"}
BUDGET = 1000.0


def wilson(s, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = s / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def ci95(x):
    x = np.asarray(x, float)
    if len(x) < 2:
        return np.nan
    return 1.96 * x.std(ddof=1) / np.sqrt(len(x))


def summarise(rows):
    succ = np.array([r["success"] == "True" for r in rows])
    # failed runs count as the full budget, as in the paper (Sec. VI-C)
    t = np.array([float(r["completion_time"]) if r["success"] == "True"
                  else BUDGET for r in rows])
    cov = np.array([float(r["coverage_rate"]) for r in rows])
    fr = np.array([float(r["max_fragments_2Re"]) for r in rows])
    out = {}
    if rows and "spread_100s" in rows[0]:
        # cohesion (RQ3): mean distance to the herd centre in the first 100 s
        sp = np.array([float(r["spread_100s"]) for r in rows])
        out = dict(spread100=sp.mean(), spread100_ci=ci95(sp))
    lo, hi = wilson(succ.sum(), len(succ))
    return dict(n=len(rows), success=succ.mean(), success_lo=lo, success_hi=hi,
                time=t.mean(), time_ci=ci95(t), coverage=cov.mean(),
                coverage_ci=ci95(cov), frag2=fr.mean(), frag2_ci=ci95(fr), **out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "e1_runs.csv"))
    ap.add_argument("--outdir", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"))
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.runs)))

    A = defaultdict(list)
    B = defaultdict(list)
    for r in rows:
        if r["part"] == "A":
            A[(r["evaders"], r["herders_rule"], int(r["m"]))].append(r)
        else:
            B[int(r["k"])].append(r)

    sumA = []
    for (ev, hr, m), rs in sorted(A.items()):
        s = summarise(rs)
        s.update(evaders=ev, herders=hr, m=m)
        sumA.append(s)
    sumB = []
    for k, rs in sorted(B.items()):
        s = summarise(rs)
        s.update(k=k)
        sumB.append(s)

    for name, data in (("e1_summary_A.csv", sumA), ("e1_summary_B.csv", sumB)):
        if data:
            with open(os.path.join(a.outdir, name), "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(data[0].keys()))
                w.writeheader()
                w.writerows(data)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    styles = {("metric", "metric"): ("#5f5e5a", "o", "-"),
              ("topological", "metric"): ("#d85a30", "s", "-"),
              ("metric", "topological"): ("#534ab7", "^", "--"),
              ("topological", "topological"): ("#1d9e75", "D", "--")}
    for key, (c, mk, ls) in styles.items():
        rs = [s for s in sumA if (s["evaders"], s["herders"]) == key]
        if not rs:
            continue
        m = np.array([s["m"] for s in rs])
        sr = np.array([s["success"] for s in rs])
        lo = np.array([s["success_lo"] for s in rs])
        hi = np.array([s["success_hi"] for s in rs])
        ax[0].errorbar(m, sr, yerr=[sr - lo, hi - sr], color=c, marker=mk,
                       ls=ls, capsize=3, label=LABEL[key])
        ax[1].errorbar(m, [s["time"] for s in rs],
                       yerr=[s["time_ci"] for s in rs], color=c, marker=mk,
                       ls=ls, capsize=3)
    ax[0].set(xlabel="Number of herders", ylabel="Success rate",
              ylim=(-0.05, 1.05), xticks=[2, 3, 4, 5])
    ax[1].set(xlabel="Number of herders",
              ylabel="Completion time [s] (fail = 1000 s)", xticks=[2, 3, 4, 5])
    fig.legend(loc="lower center", ncol=2, frameon=False, fontsize=8)
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    fig.savefig(os.path.join(a.outdir, "e1_success_time.png"), dpi=150)

    if sumB:
        base = [s for s in sumA if s["evaders"] == "metric"
                and s["herders"] == "metric" and s["m"] == 4]
        labels = [f"k={s['k']}" for s in sumB] + (["metric\n(all in $R_e$)"] if base else [])
        data = sumB + base
        x = np.arange(len(data))
        fig, ax = plt.subplots(1, 3, figsize=(11, 3.3))
        third = (("spread100", "Herd spread, first 100 s [m]")
                 if "spread100" in data[0] else ("frag2", "Max. fragments (2·Re)"))
        for i, (fld, lab) in enumerate((("success", "Success rate"),
                                        ("time", "Completion time [s]"),
                                        third)):
            vals = [d[fld] for d in data]
            if fld == "success":
                err = [[d["success"] - d["success_lo"] for d in data],
                       [d["success_hi"] - d["success"] for d in data]]
            else:
                err = [d[fld + "_ci"] for d in data]
            colors = ["#d85a30"] * len(sumB) + ["#5f5e5a"] * len(base)
            if fld == "spread100":
                # points, not bars: the axis does not start at zero
                for xi, v, e, c in zip(x, vals, err, colors):
                    ax[i].errorbar(xi, v, yerr=e, color=c, marker="o", capsize=3)
                ax[i].set_xlim(-0.6, len(data) - 0.4)
            else:
                ax[i].bar(x, vals, yerr=err, capsize=3, color=colors)
            ax[i].set(xticks=x, xticklabels=labels, ylabel=lab)
        ax[0].set_ylim(0, 1.05)
        fig.suptitle("E1-B: starling evaders with k nearest neighbours (m = 4 herders)",
                     fontsize=10)
        fig.tight_layout()
        fig.savefig(os.path.join(a.outdir, "e1_k_sweep.png"), dpi=150)

    for s in sumA:
        print(f"A {s['evaders']:11s} {s['herders']:11s} m={s['m']} "
              f"succ={s['success']:.2f} [{s['success_lo']:.2f},{s['success_hi']:.2f}] "
              f"time={s['time']:.0f}±{s['time_ci']:.0f} cov={s['coverage']:.2f} "
              f"frag2={s['frag2']:.1f} spread100={s.get('spread100', float('nan')):.2f} n={s['n']}")
    for s in sumB:
        print(f"B k={s['k']:2d} succ={s['success']:.2f} "
              f"[{s['success_lo']:.2f},{s['success_hi']:.2f}] "
              f"time={s['time']:.0f}±{s['time_ci']:.0f} cov={s['coverage']:.2f} "
              f"frag2={s['frag2']:.1f} spread100={s.get('spread100', float('nan')):.2f} n={s['n']}")


if __name__ == "__main__":
    main()
