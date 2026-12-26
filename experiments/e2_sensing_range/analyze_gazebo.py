"""Summarise the Gazebo test (results/gazebo_runs.csv): gazebo_summary.csv
and gazebo_vs_points.png.

    python experiments/e2_sensing_range/analyze_gazebo.py
"""
import csv
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
from stats import ci95, times_with_failures, wilson  # noqa: E402

ORDER = ["worst", "paper", "best"]
RE = {"worst": 1.5, "paper": 2.0, "best": 4.0}
STYLE = {"point mass": ("#5f5e5a", "o", "Point-mass model"),
         "gazebo": ("#534ab7", "D", "Two-wheeled robots (Gazebo)")}


def main():
    cells = defaultdict(list)
    with open(os.path.join(HERE, "results", "gazebo_runs.csv")) as f:
        for r in csv.DictReader(f):
            cells[(r["model"], r["setting"])].append(r)
    rows = []
    for model in STYLE:
        for s in ORDER:
            rs = cells[(model, s)]
            ok = np.array([r["success"] == "True" for r in rs])
            t = times_with_failures(ok, [float(r["completion_time"]) for r in rs])
            lost = np.array([float(r["lost"]) for r in rs])
            lo, hi = wilson(ok.sum(), len(ok))
            row = dict(model=model, setting=s, R_e=RE[s], n=len(rs), success=ok.mean(),
                       success_lo=lo, success_hi=hi, time=t.mean(), time_ci=ci95(t),
                       time_median=np.median(t), lost=lost.mean(), lost_ci=ci95(lost),
                       control_dt_max=max((float(r["control_dt_max"]) for r in rs
                                           if r["control_dt_max"]), default=np.nan),
                       cmd_delay_max=max((float(r["cmd_delay_max"]) for r in rs
                                          if r["cmd_delay_max"]), default=np.nan))
            rows.append(row)
            print(f"{model:10s} {s:5s} R_e={RE[s]} succ={ok.mean():.2f} [{lo:.2f},{hi:.2f}] "
                  f"time={t.mean():.0f}±{ci95(t):.0f} median={np.median(t):.0f} "
                  f"lost={lost.mean():.2f}±{ci95(lost):.2f} dt_max={row['control_dt_max']:.3f} "
                  f"delay_max={row['cmd_delay_max']:.3f} n={len(rs)}")
    with open(os.path.join(HERE, "results", "gazebo_summary.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: round(float(v), 4) if isinstance(v, float) else v
                        for k, v in r.items()})

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False,
                         "axes.spines.right": False})
    fig, ax = plt.subplots(1, 2, figsize=(7, 2.9))
    for j, (model, (c, mk, lab)) in enumerate(STYLE.items()):
        rs = [r for r in rows if r["model"] == model]
        x = np.arange(3) + (j - .5) * .12
        y = np.array([r["success"] for r in rs])
        kw = dict(color=c, marker=mk, ls="-" if j == 0 else "--", capsize=3, ms=5)
        ax[0].errorbar(x, y, yerr=[y - [r["success_lo"] for r in rs],
                                   [r["success_hi"] for r in rs] - y], label=lab, **kw)
        ax[1].errorbar(x, [r["time"] for r in rs], yerr=[r["time_ci"] for r in rs], **kw)
    for a in ax:
        a.set(xticks=range(3), xticklabels=[f"$R_e$ = {RE[s]:g} m\n({s})" for s in ORDER])
        a.grid(axis="y", color="#e5e5e5", lw=.7)
        a.set_axisbelow(True)
    ax[0].set(ylabel="Success rate", ylim=(-0.03, 1.05))
    ax[1].set(ylabel="Time [s] (fail = 1000 s)", ylim=(-30, None))
    fig.legend(*ax[0].get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, 0, 1, .92))
    fig.savefig(os.path.join(HERE, "results", "gazebo_vs_points.png"), dpi=200)


if __name__ == "__main__":
    main()
