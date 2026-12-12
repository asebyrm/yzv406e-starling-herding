"""Reproduce the trend of Fig. 9 of the primary paper: success rate and
completion time versus number of herders (n = 100 evaders, obstacle-free).

Example:
    python scripts/reproduce_fig9.py --rules SAC HA --herders 2 3 4 5 --trials 20
Writes results/fig9.csv and results/fig9.png.
"""
import argparse
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from herding_sim import Params, Simulation, summarize  # noqa: E402


def one_run(args):
    rule, m, seed, max_steps, k_d = args
    p = Params(aggregation=rule, n_herders=m, seed=seed, max_steps=max_steps,
               k_d=k_d)
    r = Simulation(p).run()
    r.update(rule=rule, herders=m, seed=seed)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules", nargs="+", default=["NN", "HA", "LCH", "NLA", "SAC"])
    ap.add_argument("--herders", nargs="+", type=int, default=[2, 3, 4, 5])
    ap.add_argument("--trials", type=int, default=20)
    ap.add_argument("--max-steps", type=int, default=10_000)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--out", default="results")
    ap.add_argument("--kd", type=float, default=1.0,
                    help="dispersion strength; 1.0 = paper's Table II, "
                         "0.3 = an earlier setting, no longer used (see docs/NOTES.md)")
    a = ap.parse_args()

    jobs = [(r, m, s, a.max_steps, a.kd) for r in a.rules for m in a.herders
            for s in range(a.trials)]
    with ProcessPoolExecutor(a.workers) as ex:
        runs = list(ex.map(one_run, jobs))

    os.makedirs(a.out, exist_ok=True)
    rows = []
    for rule in a.rules:
        for m in a.herders:
            sel = [r for r in runs if r["rule"] == rule and r["herders"] == m]
            s = summarize(sel)
            s.update(rule=rule, herders=m)
            rows.append(s)
            print(f"{rule:4s} m={m}  success={s['success_rate']:.2f}  "
                  f"time={s['completion_time_mean']:.0f}s  "
                  f"coverage={s['coverage_rate_mean']:.2f}")
    with open(os.path.join(a.out, "fig9.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(9, 3.5))
    for rule in a.rules:
        rs = [r for r in rows if r["rule"] == rule]
        ms = [r["herders"] for r in rs]
        # failed runs count as the full budget, as in the paper
        t = [np.nanmean([x["completion_time"] if x["success"] else a.max_steps * 0.1
                         for x in runs if x["rule"] == rule and x["herders"] == m])
             for m in ms]
        ax[0].plot(ms, t, "o-", label=rule)
        ax[1].plot(ms, [r["success_rate"] for r in rs], "o-", label=rule)
    ax[0].set(xlabel="Number of herders", ylabel="Completion time [s]")
    ax[1].set(xlabel="Number of herders", ylabel="Success rate", ylim=(-0.05, 1.05))
    ax[1].legend()
    fig.tight_layout()
    fig.savefig(os.path.join(a.out, "fig9.png"), dpi=150)


if __name__ == "__main__":
    main()
