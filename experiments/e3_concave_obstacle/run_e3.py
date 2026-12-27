"""Experiment E3 (RQ5): herding past the paper's concave obstacle.

Evader rules from loose to compact: HA, SAC with the k = 3, 7, 15 nearest
neighbours, metric SAC. LCH and NLA, two averaging rules that get stuck in
the paper, are added as a check that the obstacle can trap a compact herd.
Metric herders, m in {3, 5}, n = 100 evaders. The
start is 15 m from the goal, as in the paper's obstacle runs (Fig. 10); at
our usual 12 m the start square would lie on the obstacle.
`control` is the same setting without the obstacle.

The wall: the paper draws nine points 0.79 m apart, but in our model evaders
slip between them (a whole LCH or NLA herd walks through), so we fill the
same outline with points 0.1 m apart. That still leaks, for herders too, so
since 27 Dec 2026 the wall is also solid (solid_wall.py): the part of a step
that goes through the outline is removed. `--wall leaky` gives the first
version; its runs are in results/e3_runs_leaky_wall.csv. The change was made
after seeing the first results, because of the leak.

Fixed before the main runs: a run is stuck if stuck_s >= 100 (see below).
The design was tried on seeds 100-109; the experiment uses seeds 0-49.

Per run, besides the usual metrics:
  stuck_s    longest time in a row in which the herd centre got no closer to
             the goal (record distance improved by < 0.1 m) while it was still
             outside the goal circle [s]
  pocket_end evaders inside the obstacle's mouth (triangle) at the end
  crossings  evader steps that passed through the wall (0 with the solid wall)
  herder_crossings  the same for herders
  groups_max, spread_max  largest number of groups (2 R_e links) and largest
             herd spread while the herd centre was still outside the goal
The centre distance is saved once per second in <out>_centre.npz.

Example:
    python experiments/e3_concave_obstacle/run_e3.py --seeds 50
"""
import argparse
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from herding_sim import (PAPER_START_DISTANCE, Params, Simulation,  # noqa: E402
                         concave_obstacle, count_components, herd_spread)
from solid_wall import SolidWallSimulation, cross  # noqa: E402

RULES = {"HA": dict(aggregation="HA"),
         "SAC k=3": dict(evader_k=3), "SAC k=7": dict(evader_k=7),
         "SAC k=15": dict(evader_k=15), "SAC metric": dict(),
         "LCH": dict(aggregation="LCH"), "NLA": dict(aggregation="NLA")}
EPS = 0.1            # [m] smallest progress of the herd centre that counts


def crossings(Y0, Y1, corners):
    """Number of evader steps Y0 -> Y1 that cut the obstacle's outline."""
    n = 0
    for a, b in zip(corners[:-1], corners[1:]):
        s0, s1 = cross(b - a, Y0 - a), cross(b - a, Y1 - a)
        step = Y1 - Y0
        ta, tb = cross(step, a - Y0), cross(step, b - Y0)
        n += int(((s0 * s1 < 0) & (ta * tb < 0)).sum())
    return n


def in_pocket(Y, corners):
    a, b, c = corners
    s = np.stack([cross(b - a, Y - a), cross(c - b, Y - b), cross(a - c, Y - c)])
    return (s > 0).all(0) | (s < 0).all(0)


def longest_stall(dist, radius, eps=EPS):
    """Longest run of seconds without a new record of the centre distance."""
    best, since, longest = dist[0], 0, 0
    for i, d in enumerate(dist):
        if d < best - eps:
            best, since = d, i
        if d > radius:
            longest = max(longest, i - since)
        else:
            since = i
    return longest


def one(job):
    env, rule, m, seed, spacing, wall = job
    obs = concave_obstacle(spacing) if env == "obstacle" else []
    p = Params(n_herders=m, seed=seed, obstacles=obs,
               init_distance=PAPER_START_DISTANCE, **RULES[rule])
    s = (SolidWallSimulation if env == "obstacle" and wall == "solid" else Simulation)(p)
    P = np.array(concave_obstacle())
    corners = P[[0, 4, 8]]
    dist = [np.linalg.norm(s.Y.mean(0) - s.c)]
    ncross, nherder, groups, spread, early, done = 0, 0, 1, 0.0, [], None
    while s.t < p.max_steps:
        Y0, X0 = s.Y, s.X
        s.step()
        if env == "obstacle":
            ncross += crossings(Y0, s.Y, corners)
            nherder += crossings(X0, s.X, corners)
        if s.t % 10 == 0:
            dist.append(np.linalg.norm(s.Y.mean(0) - s.c))
        if s.t % 50 == 0:
            sp = herd_spread(s.Y)
            if s.t * p.dt <= 100:
                early.append(sp)
            if dist[-1] > p.goal_radius:
                groups = max(groups, count_components(s.Y, 2 * p.R_e))
                spread = max(spread, sp)
        if s.in_goal().all():
            done = s.t * p.dt
            break
    row = dict(env=env, rule=rule, m=m, seed=seed, spacing=spacing,
               success=done is not None, completion_time=done if done else np.nan,
               coverage_rate=float(s.in_goal().mean()),
               stuck_s=longest_stall(dist, p.goal_radius),
               pocket_end=int(in_pocket(s.Y, corners).sum()),
               centre_end=float(np.linalg.norm(s.Y.mean(0) - s.c)),
               crossings=ncross, herder_crossings=nherder, groups_max=groups, spread_max=spread,
               spread_100s=float(np.mean(early)))
    return row, np.array(dist, np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=50)
    ap.add_argument("--first-seed", type=int, default=0)
    ap.add_argument("--m", type=int, nargs="+", default=[3, 5])
    ap.add_argument("--env", nargs="+", default=["obstacle", "control"])
    ap.add_argument("--spacing", type=float, default=0.1, help="point spacing [m]; 0.8 = the paper's nine points")
    ap.add_argument("--wall", choices=["solid", "leaky"], default="solid")
    ap.add_argument("--workers", type=int, default=os.cpu_count())
    ap.add_argument("--out", default=os.path.join(HERE, "results", "e3_runs.csv"))
    a = ap.parse_args()
    jobs = [(e, r, m, s, a.spacing, a.wall) for e in a.env for r in RULES for m in a.m
            for s in range(a.first_seed, a.first_seed + a.seeds)]
    print(f"{len(jobs)} runs", flush=True)
    with ProcessPoolExecutor(a.workers) as ex:
        res = list(ex.map(one, jobs))
    rows = [r for r, _ in res]
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    np.savez_compressed(a.out.replace(".csv", "_centre.npz"),
                        **{f"{r['env']}|{r['rule']}|{r['m']}|{r['seed']}": d for r, d in res})


if __name__ == "__main__":
    main()
