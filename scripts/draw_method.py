"""Method figure of the report, drawn from a real run (3 metric herders, seed 0).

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


s = Simulation(Params(n_herders=3, seed=0))
i, see, near, a, b = find(s)
fig, axes = plt.subplots(1, 4, figsize=(7.16, 2.05))


def panel(ax, centre, R, used, title, colour):
    ax.scatter(*s.Y.T, s=7, c=GY, lw=0)
    ax.scatter(*s.Y[used].T, s=11, c=GR, lw=0, zorder=3)
    ax.add_patch(plt.Circle(centre, R, fill=False, ls="--", lw=.9, color=colour))
    w = R * 1.16
    ax.set(xlim=(centre[0] - w, centre[0] + w), ylim=(centre[1] - w, centre[1] + w),
           aspect="equal", xticks=[], yticks=[])
    ax.set_title(title, fontsize=8)
    for sp in ax.spines.values():
        sp.set(color=GY, lw=.6)


x = s.X[i]
for ax, used, tgt, title in ((axes[0], see, a, "(a) Metric herder"),
                             (axes[1], near, b, "(b) Topological herder")):
    panel(ax, x, s.p.R_h, used, title, OR)
    y = s.Y[tgt]
    u = (y - s.c) / np.linalg.norm(y - s.c)
    steer = y + s.p.delta * s.p.R_e * u
    ax.scatter(*y, s=34, c=AM, lw=0, zorder=4)
    ax.scatter(*steer, s=22, c=OR, marker="x", lw=1.3, zorder=5)
    ax.annotate("", steer, x, arrowprops=dict(arrowstyle="->", color=OR, lw=1.1, shrinkA=4, shrinkB=2), zorder=4)
    ax.scatter(*x, s=42, facecolors="white", edgecolors=OR, marker="^", lw=1.3, zorder=5)
    g = (s.c - x) / np.linalg.norm(s.c - x)     # direction of the goal
    tail = x + np.array([2.9, 2.75])
    ax.annotate("", tail + 1.1 * g, tail, arrowprops=dict(arrowstyle="-|>", color=INK, lw=.9))
    ax.text(*(tail + .55 * g + np.array([0, .28])), "goal", fontsize=7, color=INK, ha="center", va="center")

E = np.linalg.norm(s.Y[:, None] - s.Y[None], axis=2)
np.fill_diagonal(E, np.inf)
j = int(np.argmax((E <= s.p.R_e).sum(1)))
nb = np.where(E[j] <= s.p.R_e)[0]
nk = nb[np.argsort(E[j][nb])[:K]]
for ax, used, title in ((axes[2], nb, "(c) Metric evader"), (axes[3], nk, "(d) Starling-like evader")):
    panel(ax, s.Y[j], s.p.R_e, used, title, INK)
    for n in used:
        ax.plot(*np.array([s.Y[j], s.Y[n]]).T, c=GR, lw=.8, zorder=2)
    ax.scatter(*s.Y[j], s=34, c=INK, lw=0, zorder=4)
fig.subplots_adjust(left=.005, right=.995, top=.9, bottom=.01, wspace=.05)
out = os.path.join(HERE, "..", "report", "figures", "method.pdf")
fig.savefig(out)
print("t =", s.t * .1, "herder", i, "in range", len(see), "evader", j, "neighbours", len(nb))
