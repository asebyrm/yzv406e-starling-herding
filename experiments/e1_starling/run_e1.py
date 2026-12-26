"""Experiment E1 (owner: Ahmet Selim Bayram).

Part A (RQ1, RQ2): 2x2 design
    evaders: metric SAC | topological SAC (k = 7 nearest within R_e)
    herders: metric      | topological (k_h = 7 nearest within R_h)
    m in {2, 3, 4, 5} herders, n = 100 evaders, open space.
Part B (RQ3): topological evaders with k in {3, 7, 15}, metric herders, m = 4.

Every run is appended to a CSV as soon as it finishes, so an interrupted
sweep can be resumed: finished (part, setting, seed) rows are skipped.

Example:
    python experiments/e1_starling/run_e1.py --trials 50
"""
import argparse
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from herding_sim import Params, Simulation  # noqa: E402

FIELDS = ["part", "evaders", "herders_rule", "k", "k_h", "m", "seed",
          "success", "completion_time", "coverage_rate", "max_fragments",
          "mean_fragments", "max_fragments_2Re", "spread_100s", "spread_mean",
          "mean_distance_to_goal", "steps"]


def jobs(trials):
    out = []
    for ev in ("metric", "topological"):
        for hr in ("metric", "topological"):
            for m in (2, 3, 4, 5):
                for s in range(trials):
                    out.append(dict(part="A", evaders=ev, herders_rule=hr,
                                    k=7 if ev == "topological" else "",
                                    k_h=7 if hr == "topological" else "",
                                    m=m, seed=s))
    for k in (3, 7, 15):
        for s in range(trials):
            out.append(dict(part="B", evaders="topological",
                            herders_rule="metric", k=k, k_h="", m=4,
                            seed=s))  # same starts as part A
    return out


def key(j):
    return (j["part"], j["evaders"], j["herders_rule"], str(j["k"]),
            str(j["k_h"]), str(j["m"]), str(j["seed"]))


def run(j):
    p = Params(aggregation="SAC", n_herders=j["m"], seed=j["seed"],
               evader_k=j["k"] or None, herder_k=j["k_h"] or None)
    r = Simulation(p).run()
    row = dict(j)
    row.update({f: r[f] for f in FIELDS if f in r})
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=50)
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--out", default=os.path.join(HERE, "results", "e1_runs.csv"))
    ap.add_argument("--part", choices=["A", "B", "all"], default="all")
    a = ap.parse_args()

    todo = [j for j in jobs(a.trials) if a.part in ("all", j["part"])]
    done = set()
    if os.path.exists(a.out):
        with open(a.out) as f:
            done = {key(r) for r in csv.DictReader(f)}
    todo = [j for j in todo if key(j) not in done]
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    new = not os.path.exists(a.out)
    print(f"{len(todo)} runs to do ({len(done)} already in {a.out})", flush=True)

    with open(a.out, "a", newline="") as f, ProcessPoolExecutor(a.workers) as ex:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        futs = [ex.submit(run, j) for j in todo]
        for i, fu in enumerate(as_completed(futs), 1):
            w.writerow(fu.result())
            f.flush()
            if i % 25 == 0:
                print(f"{i}/{len(todo)}", flush=True)


if __name__ == "__main__":
    main()
