"""Side check of E3: what if the wall also blocks sight?

In E3 agents cannot walk through the wall but still sense, and push, each
other through it. Here agents on opposite sides of the wall ignore each other.
5 herders, design seeds 100-109, not the seeds of the experiment. Run after
E3; it does not replace the E3 results.

    python experiments/e3_concave_obstacle/occlusion_trial.py
"""
import csv
import os
from multiprocessing import Pool

import numpy as np

import herding_sim.simulation as simulation
from herding_sim import PAPER_START_DISTANCE, Params, concave_obstacle
from run_e3 import HERE, RULES
from solid_wall import CORNERS, SolidWallSimulation, cross

RULE_NAMES = ("NLA", "LCH", "SAC metric")
pairwise = simulation._pairwise


def hidden(A, B):
    """True where the wall lies between A[i] and B[j]."""
    step = B[None] - A[:, None]
    out = np.zeros(step.shape[:2], bool)
    for a, b in zip(CORNERS[:-1], CORNERS[1:]):
        out |= ((cross(b - a, A[:, None] - a) * cross(b - a, B[None] - a) < 0)
                & (cross(step, a - A[:, None]) * cross(step, b - A[:, None]) < 0))
    return out


def run(job):
    rule, seed, blocks_sight = job
    s = SolidWallSimulation(Params(n_herders=5, seed=seed, obstacles=concave_obstacle(0.1),
                                   init_distance=PAPER_START_DISTANCE, **RULES[rule]))

    def seen_pairwise(A, B):
        diff, dist = pairwise(A, B)
        if blocks_sight and B is not s.obs:
            dist = np.where(hidden(A, B), 1e6, dist)
        return diff, dist

    simulation._pairwise = seen_pairwise
    best, last, stuck = np.inf, 0, False
    while s.t < 10000 and not s.in_goal().all():
        s.step()
        d = np.linalg.norm(s.Y.mean(0) - s.c)
        if d < best - .1:
            best, last = d, s.t
        stuck |= bool(d > s.p.goal_radius and s.t - last >= 1000)   # 100 s, as in E3
    return rule, seed, int(blocks_sight), int(s.in_goal().all()), round(s.t * .1, 1), int(stuck), int(s.in_goal().sum())


if __name__ == "__main__":
    jobs = [(r, seed, b) for r in RULE_NAMES for b in (False, True) for seed in range(100, 110)]
    with Pool(10) as pool:
        rows = pool.map(run, jobs, 1)
    with open(os.path.join(HERE, "results", "e3_occlusion_trial.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow("rule seed wall_blocks_sight success time_s stuck in_goal_at_end".split())
        w.writerows(rows)
    for r in RULE_NAMES:
        for b in (0, 1):
            q = np.array([x[3:] for x in rows if x[0] == r and x[2] == b])
            print(f"{r:11s} blocks sight {b}: success {q[:, 0].sum():.0f}/10, stuck {q[:, 2].sum():.0f}/10, "
                  f"mean in goal at the end {q[:, 3].mean():.1f}")
