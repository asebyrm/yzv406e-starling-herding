"""Summarise E2 (results/e2_runs.csv): e2_summary.csv and e2_range.png.

    python experiments/e2_sensing_range/analyze_e2.py
"""
import csv
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
from stats import ci95, times_with_failures, wilson  # noqa: E402

MAIN = [(1.5, 2.25), (2.0, 3.0), (3.0, 4.5), (4.0, 6.0)]
BOUND = [(2.0, 2.0), (2.0, 2.35), (2.0, 3.0)]
STYLE = {"metric": ("#5f5e5a", "o", "-", "Metric evaders (paper)"),
         "starling": ("#d85a30", "s", "--", "Starling evaders, k = 7")}


def summarise(rows):
    ok = np.array([r["success"] == "True" for r in rows])
    t = times_with_failures(ok, [float(r["completion_time"]) for r in rows])
    col = lambda f: np.array([float(r[f]) for r in rows])  # noqa: E731
    lost, sp = col("lost"), col("spread_100s")
    lo, hi = wilson(ok.sum(), len(ok))
    return dict(n=len(rows), success=ok.mean(), success_lo=lo, success_hi=hi,
                time=t.mean(), time_ci=ci95(t),
                coverage=col("coverage_rate").mean(),
                outside=col("outside").mean(), lost=lost.mean(), lost_ci=ci95(lost),
                runs_with_lost=int((lost > 0).sum()),
                spread100=sp.mean(), spread100_ci=ci95(sp))


def main():
    cells = defaultdict(list)
    with open(os.path.join(HERE, "results", "e2_runs.csv")) as f:
        for r in csv.DictReader(f):
            cells[(float(r["R_e"]), float(r["R_h"]), r["evaders"])].append(r)
    S = {k: summarise(v) for k, v in cells.items()}

    with open(os.path.join(HERE, "results", "e2_summary.csv"), "w", newline="") as f:
        w = None
        for (re, rh, ev), s in sorted(S.items()):
            row = dict(R_e=re, R_h=rh, evaders=ev,
                       sweep="+".join(n for n, c in (("main", MAIN), ("bound", BOUND))
                                      if (re, rh) in c))
            row.update({k: round(v, 4) if isinstance(v, float) else v
                        for k, v in s.items()})
            if w is None:
                w = csv.DictWriter(f, fieldnames=list(row))
                w.writeheader()
            w.writerow(row)
            print(f"R_e={re:<4} R_h={rh:<5} {ev:9s} succ={s['success']:.2f} "
                  f"[{s['success_lo']:.2f},{s['success_hi']:.2f}] "
                  f"time={s['time']:.0f}±{s['time_ci']:.0f} "
                  f"out={s['outside']:.1f} lost={s['lost']:.2f}±{s['lost_ci']:.2f} "
                  f"runs_lost={s['runs_with_lost']} spread={s['spread100']:.2f} n={s['n']}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False,
                         "axes.spines.right": False})
    fig, ax = plt.subplots(2, 3, figsize=(10, 5.4))
    for row, (sweep, i, xlab) in enumerate(
            ((MAIN, 0, "Evader range $R_e$ [m]  ($R_h=1.5R_e$)"),
             (BOUND, 1, "Herder range $R_h$ [m]  ($R_e=2$ m)"))):
        for ev, (c, mk, ls, lab) in STYLE.items():
            s = [S[k + (ev,)] for k in sweep]
            shift = 0.012 * (sweep[-1][i] - sweep[0][i]) * (1 if ev == "starling" else -1)
            x = np.array([k[i] for k in sweep]) + shift
            y = np.array([v["success"] for v in s])
            kw = dict(color=c, marker=mk, ls=ls, capsize=3, ms=5)
            ax[row, 0].errorbar(x, y, yerr=[y - [v["success_lo"] for v in s],
                                            [v["success_hi"] for v in s] - y],
                                label=lab, **kw)
            ax[row, 1].errorbar(x, [v["time"] for v in s],
                                yerr=[v["time_ci"] for v in s], **kw)
            ax[row, 2].errorbar(x, [v["lost"] for v in s],
                                yerr=[v["lost_ci"] for v in s], **kw)
        for a in ax[row]:
            a.set(xlabel=xlab, xticks=[k[i] for k in sweep])
            a.grid(axis="y", color="#e5e5e5", lw=.7)
            a.set_axisbelow(True)
            if row == 1:
                a.axvline(2.35, color="#999999", lw=.8, ls=":")
    for r in range(2):
        ax[r, 0].set(ylabel="Success rate", ylim=(-0.03, 1.05))
        ax[r, 1].set(ylabel="Time [s] (fail = 1000 s)", ylim=(-30, 1050))
        ax[r, 2].set(ylabel="Lost evaders per run", ylim=(-0.5, None))
    ax[1, 0].text(2.36, 0.02, "bound of Prop. 3", fontsize=7, color="#777777")
    h, lab = ax[0, 0].get_legend_handles_labels()
    fig.legend(h, lab, loc="upper center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(HERE, "results", "e2_range.png"), dpi=200)


if __name__ == "__main__":
    main()
