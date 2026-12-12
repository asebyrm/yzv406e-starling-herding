"""Live demo: metric vs topological herders on the same start (E1's main result).

Left: the paper's herder (outmost evader among all evaders within R_h).
Right: topological herder (outmost evader among the k_h = 7 nearest within R_h).
Same seed, same evaders, same number of herders.

Live window (for the presentation):
    python scripts/demo_side_by_side.py --herders 3 --seed 15
Save a backup video instead (needs ffmpeg for .mp4; .gif works without it):
    python scripts/demo_side_by_side.py --herders 3 --seed 15 --save demo.mp4

The outcome of a given seed can differ between machines (the model is
chaotic), so check the seed on the presentation laptop beforehand; the run
prints how each side ended.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from herding_sim import Params, Simulation  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--herders", type=int, default=3)
    ap.add_argument("--seed", type=int, default=15)
    ap.add_argument("--k-h", type=int, default=7, help="neighbours of the topological herder")
    ap.add_argument("--steps-per-frame", type=int, default=10, help="10 steps = 1 s of simulated time")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--max-time", type=float, default=1000.0, help="simulated seconds")
    ap.add_argument("--save", default="", help="write .mp4 or .gif instead of opening a window")
    a = ap.parse_args()

    import matplotlib
    if a.save:
        matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    sims = [Simulation(Params(n_herders=a.herders, seed=a.seed)),
            Simulation(Params(n_herders=a.herders, seed=a.seed, herder_k=a.k_h))]
    titles = ["Metric herders (paper)", f"Topological herders (k = {a.k_h})"]
    done = [None, None]

    # view box shared by both panels; it only grows, so agents that wander
    # off (e.g. herders chasing a straggler) stay in sight
    box = [[-14.0, 22.0], [-16.0, 16.0]]
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.6))
    artists = []
    for ax, sim, title in zip(axes, sims, titles):
        ax.add_patch(plt.Circle(sim.c, sim.p.goal_radius, color="#1D9E75", alpha=0.15, lw=0))
        # herders are drawn as open triangles under the evaders, so an evader
        # that a herder sits next to (e.g. a straggler) stays visible
        he = ax.scatter(*sim.X.T, s=80, facecolors="none", edgecolors="#D85A30",
                        linewidths=1.6, marker="^", zorder=2)
        ev = ax.scatter(*sim.Y.T, s=12, c="#2C2C2A", zorder=3)
        txt = ax.text(0.02, 0.97, "", transform=ax.transAxes, va="top", fontsize=11)
        ax.set_title(title, fontsize=12)
        ax.set_aspect("equal"); ax.set_xlim(*box[0]); ax.set_ylim(*box[1])
        ax.set_xticks([]); ax.set_yticks([])
        artists.append((ev, he, txt))
    fig.suptitle(f"{a.herders} herders, 100 evaders, same start (seed {a.seed})", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.93))

    n_frames = int(a.max_time / (sims[0].p.dt * a.steps_per_frame)) + 1

    def update(_):
        out = []
        pts = np.vstack([np.vstack([sim.Y, sim.X]) for sim in sims])
        lo, hi = pts.min(0) - 2, pts.max(0) + 2
        grown = False
        for d in range(2):
            if lo[d] < box[d][0]:
                box[d][0] = lo[d]; grown = True
            if hi[d] > box[d][1]:
                box[d][1] = hi[d]; grown = True
        if grown:
            for ax in axes:
                ax.set_xlim(*box[0]); ax.set_ylim(*box[1])
        for i, (sim, (ev, he, txt)) in enumerate(zip(sims, artists)):
            if done[i] is None:
                for _ in range(a.steps_per_frame):
                    sim.step()
                    if sim.in_goal().all():
                        done[i] = sim.t * sim.p.dt
                        break
            ev.set_offsets(sim.Y); he.set_offsets(sim.X)
            n_in = int(sim.in_goal().sum())
            state = f"done in {done[i]:.0f} s" if done[i] is not None else f"t = {sim.t * sim.p.dt:.0f} s"
            txt.set_text(f"{state}\nin goal: {n_in}/{len(sim.Y)}")
            txt.set_color("#0F6E56" if done[i] is not None else "black")
            out += [ev, he, txt]
        return out

    anim = FuncAnimation(fig, update, frames=n_frames, interval=1000 / a.fps, blit=False, repeat=False)
    if a.save:
        if a.save.endswith(".mp4"):
            try:
                import imageio_ffmpeg
                matplotlib.rcParams["animation.ffmpeg_path"] = imageio_ffmpeg.get_ffmpeg_exe()
            except ImportError:
                pass
        anim.save(a.save, fps=a.fps, dpi=100)
    else:
        plt.show()
    for t, d in zip(titles, done):
        print(f"{t}: " + (f"all evaders in the goal after {d:.0f} s" if d is not None else "not finished"))


if __name__ == "__main__":
    main()
