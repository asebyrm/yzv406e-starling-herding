"""Slide 11: two stills of real E3 runs with the solid wall, 5 herders.
Left a tight herd (NLA), right a loose herd (SAC, k = 7), same start (seed 47),
same moment. Seed and moment were chosen for clarity.

    python presentation/build/make_wall_stills.py [seconds]
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "experiments", "e3_concave_obstacle"))
from run_e3 import RULES  # noqa: E402
from solid_wall import CORNERS, SolidWallSimulation  # noqa: E402
from herding_sim import PAPER_START_DISTANCE, Params, concave_obstacle  # noqa: E402

INK, GREEN, RED = "#1B2430", "#2E8B7A", "#C8553D"
SECONDS = int(sys.argv[1]) if len(sys.argv) > 1 else 100

for rule, name in (("NLA", "wall_tight"), ("SAC k=7", "wall_loose")):
    s = SolidWallSimulation(Params(n_herders=5, seed=47, obstacles=concave_obstacle(0.1),
                                   init_distance=PAPER_START_DISTANCE, **RULES[rule]))
    while s.t < SECONDS * 10:
        s.step()
    fig = plt.figure(figsize=(3.3, 3.75), dpi=300)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.add_patch(plt.Circle(s.c, s.p.goal_radius, fc="#D5E8E3", ec=GREEN, lw=2.5))
    ax.text(*s.c, "goal", ha="center", va="center", size=17, color=GREEN)
    ax.plot(*CORNERS.T, color="#8FA0A8", lw=4, solid_capstyle="round", solid_joinstyle="round", zorder=2)
    ax.scatter(*s.Y.T, s=5, color=INK, zorder=3)
    ax.scatter(*s.X.T, s=42, marker="^", color=RED, ec="white", lw=.4, zorder=4)
    ax.set(xlim=(-6, 18.64), ylim=(-14, 14), aspect="equal")
    ax.axis("off")
    out = int(((abs(s.Y[:, 1]) > 14) | (s.Y[:, 0] > 18.64) | (s.Y[:, 0] < -6)).sum())
    print(rule, f"{s.t * .1:.0f} s, in goal {s.in_goal().sum()}, evaders outside the picture {out}, herders {s.X.round(1).tolist()}")
    fig.savefig(os.path.join(HERE, "figures", name + ".png"), transparent=True)
