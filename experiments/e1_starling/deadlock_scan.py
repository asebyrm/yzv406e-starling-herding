"""E1 follow-up: how often do two herders get stuck on one straggler?

The paper reports this failure as a local minimum / pursuit-evasion pattern
(Sec. VI-D, Figs. 11(d) and 12). A run counts as deadlocked if, for at least
60 s in a row, two herders stay within 1.5 m of each other, each sees at most
two evaders, and they are more than 10 m from the herd centre (our definition;
checked once per simulated second).

Example:
    python experiments/e1_starling/deadlock_scan.py --seeds 50
"""
import argparse
import os
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from herding_sim import Params, Simulation  # noqa: E402


def one(a):
    rule, m, seed = a
    p = Params(n_herders=m, seed=seed, herder_k=(7 if rule == "topological" else None))
    s = Simulation(p); n = 0; done = None
    run_len = 0; longest = 0; total = 0
    while n < p.max_steps:
        s.step(); n += 1
        if s.in_goal().all():
            done = n * p.dt
            break
        if n % 10 == 0:
            X, Y = s.X, s.Y
            dhh = np.linalg.norm(X[:, None] - X[None], axis=2)
            np.fill_diagonal(dhh, np.inf)
            seen = (np.linalg.norm(Y[None] - X[:, None], axis=2) <= p.R_h).sum(1)
            c = Y.mean(0)
            stuck = any(dhh[i, j] < 1.5 and seen[i] <= 2 and seen[j] <= 2
                        and np.linalg.norm(X[i] - c) > 10
                        for i in range(m) for j in range(i + 1, m))
            if stuck:
                run_len += 1; total += 1; longest = max(longest, run_len)
            else:
                run_len = 0
    return dict(rule=rule, m=m, seed=seed, success=done is not None,
                time=done if done else 1000.0,
                deadlock_longest_s=float(longest), deadlock_total_s=float(total))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=50)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--out", default=os.path.join(HERE, "results", "deadlock_scan_m3_m4.csv"))
    a = ap.parse_args()
    import pandas as pd
    jobs = [(r, m, s) for m in (3, 4) for s in range(a.seeds) for r in ("metric", "topological")]
    with Pool(a.workers) as pool:
        df = pd.DataFrame(pool.map(one, jobs))
    df.to_csv(a.out, index=False)
    df["deadlocked"] = df.deadlock_longest_s >= 60
    print(df.groupby(["m", "rule"]).agg(success=("success", "mean"),
                                        deadlocked=("deadlocked", "mean")).round(2))


if __name__ == "__main__":
    main()
