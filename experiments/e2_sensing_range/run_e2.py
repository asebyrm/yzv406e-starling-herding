"""Experiment E2 (owner: Mehmet Karakuzu), RQ4: sensitivity to the sensing range.

Main sweep:  R_e in {1.5, 2, 3, 4} m with R_h = 1.5 R_e.
Bound sweep: R_h in {2, 2.35, 3} m with R_e = 2 m (Proposition 3 of the paper
             asks for R_h >= 2.35 m). R_h = 3 m is the main sweep's R_e = 2 m
             setting, so it is run once and used in both.
Evaders: metric SAC | starling SAC (k = 7 nearest within R_e). Metric herders,
m = 4, n = 100, open space, seeds 0-49 for every setting.

Lost evaders: at the end of a run, evaders outside the goal and farther than
R_h from every herder.

Every run is appended to the CSV as soon as it finishes; finished rows are
skipped, so an interrupted sweep can be resumed.

    OMP_NUM_THREADS=1 python experiments/e2_sensing_range/run_e2.py --trials 50
"""
import argparse
import csv
import datetime
import os
import platform
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

os.environ.setdefault("OMP_NUM_THREADS", "1")  # one thread per worker process
import numpy as np  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from herding_sim import Params, Simulation  # noqa: E402

M = 4
STARLING_K = 7
# (R_e, R_h); the first four are the main sweep, (2, 3) belongs to both sweeps
MAIN = [(1.5, 2.25), (2.0, 3.0), (3.0, 4.5), (4.0, 6.0)]
BOUND = [(2.0, 2.0), (2.0, 2.35), (2.0, 3.0)]

FIELDS = ["R_e", "R_h", "evaders", "k", "m", "seed", "success",
          "completion_time", "coverage_rate", "outside", "lost", "spread_100s",
          "spread_mean", "max_fragments_2Re", "mean_distance_to_goal", "steps"]


def count_lost(sim):
    """(evaders outside the goal, those of them that no herder can see)."""
    outside = ~sim.in_goal()
    d = np.linalg.norm(sim.Y[:, None] - sim.X[None], axis=2).min(axis=1)
    return int(outside.sum()), int((outside & (d > sim.p.R_h)).sum())


def jobs(trials):
    settings = MAIN + [s for s in BOUND if s not in MAIN]
    return [dict(R_e=re, R_h=rh, evaders=ev,
                 k=STARLING_K if ev == "starling" else "", m=M, seed=s)
            for s in range(trials) for re, rh in settings
            for ev in ("metric", "starling")]


def key(j):
    return (float(j["R_e"]), float(j["R_h"]), j["evaders"], int(j["seed"]))


def run(j):
    sim = Simulation(Params(R_e=j["R_e"], R_h=j["R_h"], n_herders=j["m"],
                            evader_k=j["k"] or None, seed=j["seed"]))
    r = sim.run()
    row = dict(j)
    row.update({f: r[f] for f in FIELDS if f in r})
    row["outside"], row["lost"] = count_lost(sim)
    return row


def write_environment(path):
    import scipy
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=HERE,
                            capture_output=True, text=True).stdout.strip()
    with open(path, "w") as f:
        f.write(f"started: {datetime.datetime.now():%Y-%m-%d %H:%M}\n"
                f"base commit: {commit} + E2 files\n"
                f"machine: {platform.platform()}\n"
                f"python: {platform.python_version()}\n"
                f"numpy: {np.__version__}\nscipy: {scipy.__version__}\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=50)
    ap.add_argument("--workers", type=int, default=max(1, os.cpu_count() - 2))
    ap.add_argument("--out", default=os.path.join(HERE, "results", "e2_runs.csv"))
    a = ap.parse_args()

    done = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            done = {key(r) for r in csv.DictReader(f)}
    todo = [j for j in jobs(a.trials) if key(j) not in done]
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    print(f"{len(todo)} runs to do ({len(done)} already in {a.out})", flush=True)
    if not todo:
        return
    if not done:
        write_environment(os.path.join(os.path.dirname(a.out), "environment.txt"))
    with open(a.out, "a", newline="") as f, ProcessPoolExecutor(a.workers) as ex:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if not done:
            w.writeheader()
        for i, fu in enumerate(as_completed([ex.submit(run, j) for j in todo]), 1):
            w.writerow(fu.result())
            f.flush()
            if i % 50 == 0:
                print(f"{i}/{len(todo)}", flush=True)


if __name__ == "__main__":
    main()
