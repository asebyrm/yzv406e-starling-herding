"""Summarise E3 runs (results/e3_runs.csv) into a table and a figure.

Outputs (in results/): e3_summary.csv, e3_obstacle.png (3 and 5 herders),
e3_obstacle_m5.png (5 herders, for the report)
"""
import csv
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
sys.path.insert(0, os.path.join(HERE, "..", "..", "scripts"))
from stats import ci95, times_with_failures, wilson  # noqa: E402

RULES = ["HA", "SAC k=3", "SAC k=7", "SAC k=15", "SAC metric", "LCH", "NLA"]
STUCK_S = 100          # [s] fixed before the runs, see run_e3.py
MEANS = ["pocket_end", "crossings", "groups_max", "spread_max", "spread_100s", "stuck_s"]


def summarise(rs):
    ok = np.array([r["success"] == "True" for r in rs])
    t = times_with_failures(ok, [float(r["completion_time"]) for r in rs])
    stuck = np.array([float(r["stuck_s"]) >= STUCK_S for r in rs])
    out = dict(n=len(rs), success=ok.mean(), time=t.mean(), time_ci=ci95(t),
               coverage=np.mean([float(r["coverage_rate"]) for r in rs]), stuck=stuck.mean())
    out["success_lo"], out["success_hi"] = wilson(ok.sum(), len(ok))
    out["stuck_lo"], out["stuck_hi"] = wilson(stuck.sum(), len(ok))
    for c in MEANS:
        x = [float(r[c]) for r in rs]
        out[c], out[c + "_ci"] = np.mean(x), ci95(x)
    return out


def main():
    rows = list(csv.DictReader(open(os.path.join(RES, "e3_runs.csv"))))
    table = {(e, m, r): summarise([x for x in rows if x["env"] == e and int(x["m"]) == m
                                   and x["rule"] == r])
             for e in ("obstacle", "control") for m in (3, 5) for r in RULES}
    with open(os.path.join(RES, "e3_summary.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        cols = list(next(iter(table.values())))
        w.writerow(["env", "m", "rule"] + cols)
        for k, s in table.items():
            w.writerow(list(k) + [round(float(s[c]), 4) for c in cols])
    for (e, m, r), s in table.items():
        print(f"{e:8s} m={m} {r:10s} succ {s['success']:.2f} [{s['success_lo']:.2f},{s['success_hi']:.2f}]"
              f" time {s['time']:4.0f}±{s['time_ci']:3.0f} stuck {s['stuck']:.2f} [{s['stuck_lo']:.2f},{s['stuck_hi']:.2f}]"
              f" pocket {s['pocket_end']:4.1f} cross {s['crossings']:4.1f} groups {s['groups_max']:.1f}"
              f" spreadmax {s['spread_max']:.1f} sp100 {s['spread_100s']:.2f} cov {s['coverage']:.2f}")

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    x = np.arange(len(RULES))
    panels = (("success", "Success rate"), ("time", "Completion time [s]\n(fail = 1000 s)"),
              ("stuck", "Share of stuck runs"))

    def draw(ax, c, m):
        for e, dx, col, face, name in (("control", -.12, "#5f5e5a", "white", "No obstacle"),
                                       ("obstacle", .12, "#d85a30", "#d85a30", "Concave obstacle")):
            S = [table[e, m, r] for r in RULES]
            v = np.array([s[c] for s in S])
            err = [s["time_ci"] for s in S] if c == "time" else np.abs(np.array(
                [[s[c + "_lo"] for s in S], [s[c + "_hi"] for s in S]]) - v)
            ax.errorbar(x + dx, v, yerr=err, fmt="o", ms=7, color=col, mfc=face,
                        capsize=2, lw=1.4, label=name)
        ax.axvline(4.5, color="#c9c8c2", lw=1)
        ax.grid(axis="y", color="#e8e7e2", lw=.8)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_ylim((0, 1050) if c == "time" else (-.05, 1.05))
        ax.set_xticks(x, [r.replace(" ", "\n") for r in RULES])

    # full figure: 3 and 5 herders
    fig, axes = plt.subplots(3, 2, figsize=(9, 7.6), sharex=True, sharey="row")
    for j, m in enumerate((3, 5)):
        for i, (c, lab) in enumerate(panels):
            draw(axes[i, j], c, m)
            if j == 0:
                axes[i, j].set_ylabel(lab)
        axes[0, j].set_title(f"{m} herders", fontsize=11)
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, .04, 1, 1))
    fig.savefig(os.path.join(RES, "e3_obstacle.png"), dpi=150)

    # report figure: 5 herders only, one row
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.3))
    for ax, (c, lab) in zip(axes, panels):
        draw(ax, c, 5)
        ax.set_ylabel(lab)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=2, frameon=False)
    fig.tight_layout(rect=(0, .08, 1, 1))
    fig.savefig(os.path.join(RES, "e3_obstacle_m5.png"), dpi=200)


if __name__ == "__main__":
    main()
