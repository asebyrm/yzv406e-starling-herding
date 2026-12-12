"""E1 follow-up: why does the topological herder do better? (m = 3 herders)

For each seed, runs metric evaders with metric herders and with topological
herders (k_h = 7) and records, per run:
  speed             mean herder speed = path length / run time [m/s]
  switches_per100s  times a herder moves to the opposite side of the herd
                    (angle around the herd centre changes > 120 deg within
                    20 s, herder > 2 m from the centre at both ends)
  idle_share        share of time a herder sees no evader within R_h

Example:
    python experiments/e1_starling/herder_mechanism.py --seeds 50
"""
import argparse
import os
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from herding_sim import Params, Simulation  # noqa: E402


def one(args):
    rule, seed = args
    p = Params(n_herders=3, seed=seed, herder_k=(7 if rule == "topological" else None))
    s = Simulation(p)
    path = np.zeros(3); idle = np.zeros(3); n = 0
    angs, rads = [], []
    done = False
    while n < p.max_steps:
        X, Y = s.X.copy(), s.Y
        d = np.linalg.norm(Y[None] - X[:, None], axis=2)
        idle += (d.min(1) > p.R_h)
        if n % 10 == 0:
            rel = X - Y.mean(0)
            angs.append(np.degrees(np.arctan2(rel[:, 1], rel[:, 0])))
            rads.append(np.linalg.norm(rel, axis=1))
        if s.in_goal().all():
            done = True
            break
        s.step(); n += 1
        path += np.linalg.norm(s.X - X, axis=1)
    T = max(n, 1) * p.dt
    A, R = np.array(angs), np.array(rads)
    sw = 0
    for h in range(3):
        k = 0
        while k + 20 < len(A):
            da = abs((A[k + 20, h] - A[k, h] + 180) % 360 - 180)
            if da > 120 and R[k, h] > 2 and R[k + 20, h] > 2:
                sw += 1; k += 20
            else:
                k += 1
    return dict(rule=rule, seed=seed, success=done, time=T,
                speed=path.mean() / T, switches_per100s=sw / 3 / T * 100,
                idle_share=idle.mean() / max(n, 1), path_total=path.mean())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=50)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--out", default=os.path.join(HERE, "results", "herder_mechanism_m3_runs.csv"))
    a = ap.parse_args()
    import pandas as pd
    jobs = [(r, s) for s in range(a.seeds) for r in ("metric", "topological")]
    with Pool(a.workers) as pool:
        rows = pool.map(one, jobs)
    df = pd.DataFrame(rows)
    df.to_csv(a.out, index=False)
    print(df.groupby("rule")[["success", "time", "speed", "switches_per100s", "idle_share"]].mean().round(3))


if __name__ == "__main__":
    main()
