"""Follow-up (27 Dec 2026): herders that get stuck at the goal border.

With the paper's rule a herder also targets evaders that are already in the
goal. It cannot enter the goal, so it can stand at the border for good.
Two optional rules of `Params` change this:
    skip_penned  ignore evaders that are already in the goal
    search       with no evader to push, spiral around the goal

Part 1: the Gazebo settings as point masses (5 herders, 20 evaders, seeds
        0-19) with the paper's rule, skip_penned alone, and both.
Part 2: do the main results depend on it? 100 evaders, seeds 0-49, metric
        evaders, paper's rule against both rules.
"Stuck" is the share of herder time spent within 1 cm of the border, slower
than 0.05 m/s, with a target that is already inside.

    OMP_NUM_THREADS=1 python experiments/e2_sensing_range/pen_fix.py
"""
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path[:0] = [os.path.join(ROOT, "scripts"), ROOT,
                os.path.join(ROOT, "ros2_ws", "src", "herding_ros")]
from herding_ros.robots import spaced_start  # noqa: E402
from herding_sim import Params, Simulation  # noqa: E402
from stats import ci95, times_with_failures, wilson  # noqa: E402

RULES = {"paper": {}, "skip only": dict(skip_penned=True),
         "skip + search": dict(skip_penned=True, search=True)}
SMALL = {"worst (R_e 1.5)": dict(R_e=1.5, R_h=2.25), "paper (R_e 2)": dict(),
         "best (R_e 4)": dict(R_e=4.0, R_h=6.0)}
LARGE = {"R_e 1.5, m 4": dict(n_herders=4, R_e=1.5, R_h=2.25),
         "R_e 2, m 4": dict(n_herders=4), "R_e 2, m 3": dict(n_herders=3),
         "R_e 2, m 3, k_h 7": dict(n_herders=3, herder_k=7)}


def run(job):
    n, name, rule, seed = job
    if n == 20:
        sim = spaced_start(Params(n_evaders=20, n_herders=5, seed=seed,
                                  **SMALL[name], **RULES[rule]))
    else:
        sim = Simulation(Params(seed=seed, **LARGE[name], **RULES[rule]))
    p, stuck, done = sim.p, 0, False
    while sim.t < p.max_steps and not done:
        X0, inside = sim.X, sim.in_goal()
        sim.step()
        v = np.linalg.norm(sim.X - X0, axis=1) / p.dt
        r = np.linalg.norm(sim.X - sim.c, axis=1)
        stuck += int(((v < 0.05) & (r < p.goal_radius + 0.01) & (sim.outmost >= 0)
                      & inside[sim.outmost]).sum())
        done = bool(sim.in_goal().all())
    return dict(evaders=n, setting=name, herder=rule, seed=seed, success=done,
                completion_time=round(sim.t * p.dt, 1) if done else "nan",
                coverage_rate=float(sim.in_goal().mean()),
                stuck_share=round(stuck / (sim.t * p.n_herders), 4))


def main():
    jobs = [(20, s, r, i) for s in SMALL for r in RULES for i in range(20)]
    jobs += [(100, s, r, i) for s in LARGE for r in ("paper", "skip + search")
             for i in range(50)]
    with ProcessPoolExecutor(max(1, os.cpu_count() - 2)) as ex:
        R = list(ex.map(run, jobs))
    with open(os.path.join(HERE, "results", "pen_fix_runs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(R[0]))
        w.writeheader()
        w.writerows(R)
    for key in dict.fromkeys((r["evaders"], r["setting"], r["herder"]) for r in R):
        q = [r for r in R if (r["evaders"], r["setting"], r["herder"]) == key]
        ok = np.array([r["success"] for r in q])
        t = times_with_failures(ok, [float(r["completion_time"]) for r in q])
        lo, hi = wilson(ok.sum(), len(ok))
        print(f"{key[0]:3d} {key[1]:18s} {key[2]:14s} succ={ok.mean():.2f} [{lo:.2f},{hi:.2f}] "
              f"time={t.mean():.0f}±{ci95(t):.0f} stuck={np.mean([r['stuck_share'] for r in q]):.3f} n={len(q)}")


if __name__ == "__main__":
    main()
