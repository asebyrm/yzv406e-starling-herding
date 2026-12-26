"""Live demo: metric vs topological herders on the same starts (E1's main result).

Top row: the paper's herder (outmost evader among all evaders within R_h).
Bottom row: topological herder (outmost evader among the k_h = 7 nearest).
Each column is one seed: same evaders, same number of herders in both rows.

Seed rule, fixed before looking at any result: the first four seeds (0-3).
They are not chosen by outcome, so failures and deadlocks stay in the demo.
Below the panels the demo prints the outcome over all 50 E1 seeds, read from
experiments/e1_starling/results/e1_runs.csv, so the four columns can be seen
against the whole distribution.

Live window (for the presentation):
    python scripts/demo_side_by_side.py
Save a backup video instead (needs ffmpeg for .mp4; .gif works without it):
    python scripts/demo_side_by_side.py --steps-per-frame 20 --fps 25 \\
        --save presentation/demo_seeds0-3.mp4

The outcome of a seed can differ between machines (the model is chaotic);
the run prints how each panel ended.
"""
import argparse
import csv
import os
import sys

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
from herding_sim import Params, Simulation  # noqa: E402

RUNS = os.path.join(ROOT, "experiments", "e1_starling", "results", "e1_runs.csv")


def e1_summary(m):
    """Successes out of the E1 runs with metric evaders and m herders."""
    if not os.path.exists(RUNS):
        return ""
    rows = [r for r in csv.DictReader(open(RUNS))
            if r["part"] == "A" and r["evaders"] == "metric" and int(r["m"]) == m]
    out = []
    for rule in ("metric", "topological"):
        rs = [r for r in rows if r["herders_rule"] == rule]
        out.append(f"{rule} {sum(r['success'] == 'True' for r in rs)}/{len(rs)}")
    return f"All E1 seeds, {m} herders: succeeded " + ", ".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--herders", type=int, default=3)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3])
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

    sims, labels = [], []
    for seed in a.seeds:
        sims.append(Simulation(Params(n_herders=a.herders, seed=seed)))
        sims.append(Simulation(Params(n_herders=a.herders, seed=seed, herder_k=a.k_h)))
        labels += [f"seed {seed}, metric", f"seed {seed}, topological"]
    done = [None] * len(sims)

    # one view box for all panels; it only grows, so agents that wander
    # off (e.g. herders chasing a straggler) stay in sight
    box = [[-14.0, 22.0], [-16.0, 16.0]]
    fig, axes = plt.subplots(2, len(a.seeds), figsize=(12.8, 5.2), squeeze=False)
    axes = axes.T.ravel()              # metric, topological, metric, ...
    artists = []
    for ax, sim in zip(axes, sims):
        ax.add_patch(plt.Circle(sim.c, sim.p.goal_radius, color="#1D9E75", alpha=0.15, lw=0))
        # herders as open triangles under the evaders, so an evader next to
        # a herder stays visible
        he = ax.scatter(*sim.X.T, s=60, facecolors="none", edgecolors="#D85A30",
                        linewidths=1.4, marker="^", zorder=2)
        ev = ax.scatter(*sim.Y.T, s=6, c="#2C2C2A", zorder=3)
        txt = ax.text(0.02, 0.96, "", transform=ax.transAxes, va="top", fontsize=10)
        ax.set_aspect("equal"); ax.set_xlim(*box[0]); ax.set_ylim(*box[1])
        ax.set_xticks([]); ax.set_yticks([])
        artists.append((ev, he, txt))
    axes[0].set_ylabel("Metric (paper)", fontsize=12)
    axes[1].set_ylabel(f"Topological (k = {a.k_h})", fontsize=12)
    for r, seed in enumerate(a.seeds):
        axes[2 * r].set_title(f"seed {seed}", fontsize=11)
    seeds_txt = ", ".join(map(str, a.seeds))
    fig.suptitle(f"{a.herders} herders, 100 evaders; seeds {seeds_txt} "
                 f"(fixed in advance, not chosen by result)", fontsize=13)
    fig.text(0.5, 0.005, e1_summary(a.herders), ha="center", va="bottom", fontsize=12)
    fig.tight_layout(rect=(0, 0.05, 1, 0.97), h_pad=.6, w_pad=.6)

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
                for _ in range(min(a.steps_per_frame, round(a.max_time / sim.p.dt) - sim.t)):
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
        anim.save(a.save, fps=a.fps, dpi=150)
    else:
        plt.show()
    for lab, d in zip(labels, done):
        print(f"{lab}: " + (f"all evaders in the goal after {d:.0f} s" if d is not None else "not finished"))


if __name__ == "__main__":
    main()
