"""Report figure: metric SAC and NLA herds at the obstacle, 5 herders, seed 0
(the first seed of the experiment, not chosen by its result).

Example:
    python experiments/e3_concave_obstacle/snapshots.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from run_e3 import HERE, RULES
from solid_wall import SolidWallSimulation
from herding_sim import PAPER_START_DISTANCE, Params, concave_obstacle

TIMES = [5, 20, 200]     # [s]
fig, axes = plt.subplots(2, 3, figsize=(5.4, 3.65), sharex=True, sharey=True)
wall = np.array(concave_obstacle(0.1))
for row, rule in zip(axes, ("SAC metric", "NLA")):
    s = SolidWallSimulation(Params(n_herders=5, seed=0, obstacles=concave_obstacle(0.1),
                                   init_distance=PAPER_START_DISTANCE, **RULES[rule]))
    for ax, t in zip(row, TIMES):
        while s.t < t * 10:
            s.step()
        ax.add_patch(plt.Circle(s.c, s.p.goal_radius, color="#1d9e75", alpha=.15, lw=0))
        ax.plot(*wall.T, color="black", lw=1.5, zorder=1)
        ax.scatter(*s.X.T, s=34, facecolors="none", edgecolors="#d85a30", marker="^", lw=1.2, zorder=4)
        ax.scatter(*s.Y.T, s=4, c="#2c2c2a", zorder=3)
        ax.set(xlim=(-5.5, 19), ylim=(-10.5, 10.5), aspect="equal", xticks=[], yticks=[])
        ax.set_title(f"{rule}, t = {t} s", fontsize=9)
fig.tight_layout(pad=.4, h_pad=1.2)
fig.savefig(os.path.join(HERE, "results", "e3_snapshots.png"), dpi=220)
