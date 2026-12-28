"""Video clip of E3 embedded in the slides (needs ffmpeg).

obstacle.mp4: a tight herd (NLA) and a loose herd (SAC, k = 7) at the solid
wall, 5 herders, the first 200 s, played faster and faster.
Seed 47, chosen for clarity: of the seeds 0-49 in which some loose rule
succeeds, the one with the smallest gap between the first stuck herder in the
NLA run (209 s) and the end of the loose run (390 s, SAC k = 7). In every
5-herder tight run some herder ends up standing at the wall; this clip stops
before that happens.

    python presentation/build/make_clips.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "experiments", "e3_concave_obstacle"))
from make_story_clips import FIG, GREEN, INK, RED, encoder, scene  # noqa: E402
from run_e3 import RULES  # noqa: E402
from solid_wall import CORNERS, SolidWallSimulation  # noqa: E402
from herding_sim import PAPER_START_DISTANCE, Params, concave_obstacle  # noqa: E402

FPS, SECONDS, END = 25, 20, 2000   # END: last step shown (200 s)
idx = (np.linspace(0, 1, FPS * SECONDS) ** 1.5 * END).astype(int)
fig = plt.figure(figsize=(15.4, 8), dpi=100)
panels = []
for i, (rule, name, col) in enumerate((("NLA", "Tight herd (NLA)", RED), ("SAC k=7", "Loose herd (SAC)", GREEN))):
    s = SolidWallSimulation(Params(n_herders=5, seed=47, obstacles=concave_obstacle(0.1),
                                   init_distance=PAPER_START_DISTANCE, **RULES[rule]))
    ax = fig.add_axes([i * .5 + .004, .006, .492, .90])
    ev, he = scene(ax, s, .75)
    ax.plot(*CORNERS.T, color=INK, lw=4, solid_capstyle="round", solid_joinstyle="round", zorder=2)
    he.set_zorder(6)   # herders behind the wall stay visible
    frames = [(s.Y.copy(), s.X.copy(), 0)]
    while not s.in_goal().all() and s.t < END:
        s.step()
        frames.append((s.Y.copy(), s.X.copy(), int(s.in_goal().sum())))
    done = s.t * .1 if s.in_goal().all() else None
    P = np.concatenate([np.concatenate(f[:2]) for f in frames])
    print(rule, "finished at", done, "in goal", frames[-1][2], "extent", P.min(0).round(1), P.max(0).round(1))
    ax.axis("on")
    for sp in ax.spines.values():
        sp.set(color="#C9D3D7", lw=1.5)
    ax.set(xlim=(-8, 20), ylim=(-13.3, 13.3))
    fig.text(i * .5 + .25, .952, name, fontsize=28, weight="bold", color=col, ha="center", va="center")
    text = ax.text(.02, .97, "", transform=ax.transAxes, fontsize=25, va="top", color=INK, linespacing=1.35, zorder=9,
                   bbox=dict(fc="white", ec="none", alpha=.85, pad=3))
    panels.append((frames, done, ev, he, text))

out = encoder("obstacle", 1540, 800, FPS)
for i in list(idx) + [END] * FPS:
    for frames, done, ev, he, text in panels:
        Y, X, n = frames[min(i, len(frames) - 1)]
        ev.set_offsets(Y)
        he.set_offsets(X)
        over = done is not None and i >= len(frames) - 1
        text.set_text(f"all in after {done:.0f} s" if over else
                      f"{n} of 100 in the goal\n{i * .1:.0f} s")
    fig.canvas.draw()
    out.stdin.write(np.asarray(fig.canvas.buffer_rgba())[..., :3].tobytes())
fig.savefig(os.path.join(FIG, "obstacle_poster.png"))
out.stdin.close()
out.wait()
