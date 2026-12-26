"""Video clips embedded in the slides (needs ffmpeg).

obstacle.mp4: E3's two example herds side by side, 5 herders, seed 0 (the
first seed of the experiment), first 40 s at twice real time.

    python presentation/build/make_clips.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "experiments", "e3_concave_obstacle"))
from run_e3 import RULES  # noqa: E402
from herding_sim import PAPER_START_DISTANCE, Params, Simulation, concave_obstacle  # noqa: E402

wall = np.array(concave_obstacle(0.1))
fig, axes = plt.subplots(1, 2, figsize=(9.5, 5.4))
panels = []
for ax, rule, name in zip(axes, ("SAC metric", "NLA"), ("SAC: flows around", "NLA (more compact): gets stuck")):
    s = Simulation(Params(n_herders=5, seed=0, obstacles=concave_obstacle(0.1),
                          init_distance=PAPER_START_DISTANCE, **RULES[rule]))
    ax.add_patch(plt.Circle(s.c, s.p.goal_radius, color="#2E8B7A", alpha=.15, lw=0))
    ax.plot(*wall.T, color="#1B2430", lw=4)
    he = ax.scatter(*s.X.T, s=70, facecolors="none", edgecolors="#C8553D", marker="^", lw=1.8, zorder=2)
    ev = ax.scatter(*s.Y.T, s=11, c="#1B2430", zorder=3)
    ax.set(xlim=(-6, 19), ylim=(-14, 14), aspect="equal", xticks=[], yticks=[])
    ax.set_title(name, fontsize=15)
    panels.append((s, ev, he))
label = fig.text(.5, .015, "", ha="center", fontsize=15)
fig.tight_layout(rect=(0, .06, 1, .97))


def update(i):
    for s, ev, he in panels:
        if i:
            s.step()
        ev.set_offsets(s.Y)
        he.set_offsets(s.X)
    label.set_text(f"t = {panels[0][0].t * .1:.0f} s")


FuncAnimation(fig, update, frames=401, init_func=lambda: []).save(
    os.path.join(HERE, "figures", "obstacle.mp4"), fps=20, dpi=120,
    extra_args=["-pix_fmt", "yuv420p", "-crf", "22"])
