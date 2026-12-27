"""E3 follow-up: which part of SAC keeps the herd out of the obstacle?

Metric SAC = separation + alignment + cohesion, and its cohesion term is the
NLA rule. We switch off one term at a time and look at the first 60 s with
5 herders: herd spread and evaders in the obstacle's mouth at t = 10 s, and
the most evaders in the mouth at once after t = 10 s. Diagnostic only;
seeds 100-119 (not the experiment's 0-49).

Example:
    python experiments/e3_concave_obstacle/sac_ablation.py
"""
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from run_e3 import in_pocket
from solid_wall import SolidWallSimulation
from herding_sim import PAPER_START_DISTANCE, Params, concave_obstacle, herd_spread

VARIANTS = {"SAC (all terms)": (1, 1, 1), "no separation": (0, 1, 1),
            "no alignment": (1, 0, 1), "cohesion only": (0, 0, 1)}


def one(job):
    name, seed = job
    s = SolidWallSimulation(Params(n_herders=5, seed=seed, sac_weights=VARIANTS[name],
                          init_distance=PAPER_START_DISTANCE, obstacles=concave_obstacle(0.1)))
    corners = np.array(concave_obstacle())[[0, 4, 8]]
    top = 0
    while s.t < 600:
        s.step()
        if s.t == 100:
            sp, n10 = herd_spread(s.Y), in_pocket(s.Y, corners).sum()
        if s.t >= 100:
            top = max(top, in_pocket(s.Y, corners).sum())
    return sp, n10, top


if __name__ == "__main__":
    jobs = [(v, s) for v in VARIANTS for s in range(100, 120)]
    with ProcessPoolExecutor(os.cpu_count()) as ex:
        res = np.array(list(ex.map(one, jobs)), float).reshape(len(VARIANTS), 20, 3)
    se = 1.96 * res.std(1, ddof=1) / np.sqrt(20)
    for v, m, e in zip(VARIANTS, res.mean(1), se):
        print(f"{v:16s} spread at 10 s {m[0]:.2f}±{e[0]:.2f} m, in mouth at 10 s "
              f"{m[1]:.1f}±{e[1]:.1f}, most in mouth after 10 s {m[2]:.1f}±{e[2]:.1f}")
