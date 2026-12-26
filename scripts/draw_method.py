"""Method figure of the report and of slide 5, from a real run (3 metric herders, seed 0).

Herder panels: the first moment after 5 s at which the metric and the
topological rule pick evaders more than 2.5 m apart for the same herder.
Evader panels: at that moment, the evader with the most neighbours in range.

Example:
    python scripts/draw_method.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
from herding_sim import Params, Simulation  # noqa: E402

INK, OR, GR, GY, AM = "#2c2c2a", "#d85a30", "#1d9e75", "#b8b6ae", "#e0a000"
K = 7
plt.rcParams.update({"font.size": 8})


def find(s):
    while True:
        s.step()
        if s.t < 50:
            continue
        D = np.linalg.norm(s.X[:, None] - s.Y[None], axis=2)
        dg = np.linalg.norm(s.Y - s.c, axis=1)
        for i in range(len(s.X)):
            see = np.where(D[i] <= s.p.R_h)[0]
            if len(see) <= K:
                continue
            near = see[np.argsort(D[i][see])[:K]]
            a, b = see[np.argmax(dg[see])], near[np.argmax(dg[near])]
            if np.linalg.norm(s.Y[a] - s.Y[b]) > 2.5:
                return i, see, near, a, b


def panel(ax, s, centre, R, used, title, colour, wide, z):
    ax.scatter(*s.Y.T, s=7 * z, c=GY, lw=0)
    ax.scatter(*s.Y[used].T, s=11 * z, c=GR, lw=0, zorder=3)
    ax.add_patch(plt.Circle(centre, R, fill=False, ls="--", lw=.9 * z ** .5, color=colour))
    w = R * 1.16
    ax.set(xlim=(centre[0] - w * wide, centre[0] + w * wide), ylim=(centre[1] - w, centre[1] + w),
           aspect="equal", xticks=[], yticks=[])
    if title:
        ax.set_title(title, fontsize=8)
    for sp in ax.spines.values():
        sp.set(color=GY, lw=.6 * z ** .5)


def herders(axes, s, i, picks, titles, wide=1, z=1):
    """picks: for each panel the evaders considered and the chosen one."""
    x, q = s.X[i], z ** .5
    for ax, (used, tgt), title in zip(axes, picks, titles):
        panel(ax, s, x, s.p.R_h, used, title, OR, wide, z)
        y = s.Y[tgt]
        u = (y - s.c) / np.linalg.norm(y - s.c)
        steer = y + s.p.delta * s.p.R_e * u
        ax.scatter(*y, s=34 * z, c=AM, lw=0, zorder=4)
        ax.scatter(*steer, s=22 * z, c=OR, marker="x", lw=1.3 * q, zorder=5)
        ax.annotate("", steer, x, arrowprops=dict(arrowstyle="->", color=OR, lw=1.1 * q, shrinkA=4 * q, shrinkB=2 * q,
                                                  mutation_scale=10 * q), zorder=4)
        ax.scatter(*x, s=42 * z, facecolors="white", edgecolors=OR, marker="^", lw=1.3 * q, zorder=5)
        g = (s.c - x) / np.linalg.norm(s.c - x)     # direction of the goal
        tail = x + np.array([2.9 * wide, 2.75])
        ax.annotate("", tail + 1.1 * g, tail, arrowprops=dict(arrowstyle="-|>", color=INK, lw=.9 * q, mutation_scale=10 * q))
        ax.text(*(tail + .55 * g + np.array([0, .28 if z == 1 else -.62])), "goal", fontsize=7 * q, color=INK, ha="center", va="center")


def evaders(axes, s, titles, wide=1, z=1):
    E = np.linalg.norm(s.Y[:, None] - s.Y[None], axis=2)
    np.fill_diagonal(E, np.inf)
    j = int(np.argmax((E <= s.p.R_e).sum(1)))
    nb = np.where(E[j] <= s.p.R_e)[0]
    nk = nb[np.argsort(E[j][nb])[:K]]
    for ax, used, title in zip(axes, (nb, nk), titles):
        panel(ax, s, s.Y[j], s.p.R_e, used, title, INK, wide, z)
        for n in used:
            ax.plot(*np.array([s.Y[j], s.Y[n]]).T, c=GR, lw=.8 * z ** .5, zorder=2)
        ax.scatter(*s.Y[j], s=34 * z, c=INK, lw=0, zorder=4)


s = Simulation(Params(n_herders=3, seed=0))
i, see, near, a, b = find(s)
picks = ((see, a), (near, b))

fig, axes = plt.subplots(1, 4, figsize=(7.16, 2.05))
herders(axes[:2], s, i, picks, ("(a) Metric herder", "(b) Topological herder"))
evaders(axes[2:], s, ("(c) Metric evader", "(d) Starling-like evader"))
fig.subplots_adjust(left=.005, right=.995, top=.9, bottom=.01, wspace=.05)
fig.savefig(os.path.join(HERE, "..", "report", "figures", "method.pdf"))

# slide 5: one image per rule, metric on the left
for name, draw in (("method_evader.png", lambda ax: evaders(ax, s, ("", ""), 1.45, 2.6)),
                   ("method_herder.png", lambda ax: herders(ax, s, i, picks, ("", ""), 1.45, 2.6))):
    fig, axes = plt.subplots(1, 2, figsize=(6.9, 2.3))
    draw(axes)
    fig.subplots_adjust(left=.003, right=.997, top=.99, bottom=.01, wspace=.04)
    fig.savefig(os.path.join(HERE, "..", "presentation", "build", "figures", name), dpi=220)
print("t =", s.t * .1, "herder", i, "in range", len(see))
