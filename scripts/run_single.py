"""Run one herding episode and save an animation (GIF) and final metrics.

Example:
    python scripts/run_single.py --herders 5 --rule SAC --seed 0 --out results/run.gif
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from herding_sim import Params, Simulation  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--herders", type=int, default=5)
    ap.add_argument("--evaders", type=int, default=100)
    ap.add_argument("--rule", default="SAC")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--kd", type=float, default=1.0)
    ap.add_argument("--max-steps", type=int, default=6000)
    ap.add_argument("--every", type=int, default=20, help="record every N steps")
    ap.add_argument("--out", default="results/run.gif")
    a = ap.parse_args()

    p = Params(n_herders=a.herders, n_evaders=a.evaders, aggregation=a.rule,
               seed=a.seed, k_d=a.kd, max_steps=a.max_steps)
    sim = Simulation(p)
    res = sim.run(record_every=a.every, stop_when_done=True)
    frames = res.pop("frames")
    print({k: v for k, v in res.items()})

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter

    fig, ax = plt.subplots(figsize=(5, 5))
    allY = np.concatenate([f[0] for f in frames])
    lo, hi = allY.min(0) - 3, allY.max(0) + 3
    ax.set(xlim=(lo[0], hi[0]), ylim=(lo[1], hi[1]), aspect="equal",
           xlabel="x [m]", ylabel="y [m]")
    ax.add_patch(plt.Circle(p.goal_center, p.goal_radius, fill=False, ls="--"))
    ev = ax.scatter([], [], s=8, c="tab:green")
    he = ax.scatter([], [], s=40, c="tab:red", marker="^")
    title = ax.set_title("")

    def update(i):
        Y, X = frames[i]
        ev.set_offsets(Y)
        he.set_offsets(X)
        title.set_text(f"t = {(i + 1) * a.every * p.dt:.0f} s")
        return ev, he, title

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    FuncAnimation(fig, update, frames=len(frames)).save(
        a.out, writer=PillowWriter(fps=15))
    print("saved", a.out)


if __name__ == "__main__":
    main()
