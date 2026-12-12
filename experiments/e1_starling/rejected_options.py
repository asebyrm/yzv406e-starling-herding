"""Baseline variants we rejected (see docs/NOTES.md, section 2).

The paper's setting (metric evaders, metric herders, SAC), m = 2-5 herders,
50 seeds (0-49, the same as E1 part A), with one change each:
  no_pen     goal_wall=False: evaders may leave the goal, herders may enter
  unit_coh   agg_unit=True: SAC cohesion as a unit vector instead of App. B

Example:
    python experiments/e1_starling/rejected_options.py --seeds 50
"""
import argparse
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from herding_sim import Params, Simulation  # noqa: E402

VARIANTS = {"no_pen": dict(goal_wall=False), "unit_coh": dict(agg_unit=True)}
FIELDS = ["variant", "m", "seed", "success", "completion_time", "coverage_rate"]


def one(job):
    variant, m, seed = job
    r = Simulation(Params(n_herders=m, seed=seed, **VARIANTS[variant])).run()
    return dict(variant=variant, m=m, seed=seed, success=r["success"],
                completion_time=r["completion_time"], coverage_rate=r["coverage_rate"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=50)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--out", default=os.path.join(HERE, "results", "rejected_options_runs.csv"))
    a = ap.parse_args()
    jobs = [(v, m, s) for v in VARIANTS for m in (2, 3, 4, 5) for s in range(a.seeds)]
    with ProcessPoolExecutor(a.workers) as ex:
        rows = list(ex.map(one, jobs))
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    for v in VARIANTS:
        for m in (2, 3, 4, 5):
            rs = [r for r in rows if r["variant"] == v and r["m"] == m]
            succ = sum(r["success"] for r in rs) / len(rs)
            cov = sum(r["coverage_rate"] for r in rs) / len(rs)
            print(f"{v:9s} m={m}: success {succ:.2f}, coverage {cov:.2f}")


if __name__ == "__main__":
    main()
