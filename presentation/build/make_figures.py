"""Charts and stills for the slides, read from the experiments' result files.

    python presentation/build/make_figures.py
(scene.png and outmost.png are the drawings of the first slide draft; the
method_*.png files of slide 5 come from scripts/draw_method.py.)
"""
import csv
import os
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
OUT = os.path.join(HERE, "figures")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from stats import ci95, times_with_failures, wilson  # noqa: E402

INK, GREEN, RED, GREY, PURPLE, LINE = "#1B2430", "#2E8B7A", "#C8553D", "#7A8B94", "#5B4B8A", "#DDE4E6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 16, "text.color": INK,
                     "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                     "axes.edgecolor": GREY, "axes.spines.top": False, "axes.spines.right": False})


def rows(path):
    with open(os.path.join(ROOT, "experiments", path)) as f:
        return list(csv.DictReader(f))


def stat(rs):
    ok = [r["success"] == "True" for r in rs]
    t = times_with_failures(ok, [float(r["completion_time"]) for r in rs])
    lo, hi = wilson(sum(ok), len(ok))
    return np.mean(ok), np.mean(ok) - lo, hi - np.mean(ok), t.mean(), ci95(t)


def two_panels(series, xlabel, xticks, name, size=(9.2, 4.3)):
    """series: (label, color, marker, linestyle, width, x values, stats)."""
    fig, ax = plt.subplots(1, 2, figsize=size)
    for label, col, mk, ls, lw, x, st in series:
        s = np.array(st)
        ax[0].errorbar(x, s[:, 0], yerr=s[:, 1:3].T, color=col, marker=mk, ls=ls, lw=lw,
                       ms=8, capsize=3, elinewidth=1.4, label=label)
        ax[1].errorbar(x, s[:, 3], yerr=s[:, 4], color=col, marker=mk, ls=ls, lw=lw,
                       ms=8, capsize=3, elinewidth=1.4)
    ax[0].set(title="Success rate", ylim=(-.04, 1.06), xlabel=xlabel, xticks=xticks)
    ax[1].set(title="Time [s], failure = 1000 s", ylim=(0, 1060), xlabel=xlabel, xticks=xticks)
    for a in ax:
        a.grid(axis="y", color=LINE)
        a.set_axisbelow(True)
        a.title.set_size(17)
    fig.legend(loc="lower center", ncol=2, frameon=False, fontsize=16)
    fig.tight_layout(rect=(0, .07 * -(-len(series) // 2) + .02, 1, 1), w_pad=2)
    fig.savefig(os.path.join(OUT, name), dpi=200)


e1 = [r for r in rows("e1_starling/results/e1_runs.csv") if r["part"] == "A"]
M = [2, 3, 4, 5]
two_panels([(lab, c, mk, ls, lw, M, [stat([r for r in e1 if (r["evaders"], r["herders_rule"], int(r["m"])) == (ev, he, m)]) for m in M])
            for lab, c, mk, ls, lw, ev, he in (
                ("Paper: metric / metric", GREY, "o", "-", 2.6, "metric", "metric"),
                ("Topological herders", RED, "^", "-", 3.4, "metric", "topological"),
                ("Starling-like evaders", GREEN, "s", "--", 2.2, "topological", "metric"),
                ("Both", PURPLE, "D", ":", 2.2, "topological", "topological"))],
           "Number of herders", M, "e1.png")

e2 = rows("e2_sensing_range/results/e2_runs.csv")
RE = [1.5, 2.0, 3.0, 4.0]
two_panels([(lab, c, mk, ls, 2.8, RE, [stat([r for r in e2 if r["evaders"] == ev and float(r["R_e"]) == x
                                            and abs(float(r["R_h"]) - 1.5 * x) < 1e-9]) for x in RE])
            for lab, c, mk, ls, ev in (("Metric evaders", GREY, "o", "-", "metric"),
                                       ("Starling-like evaders", GREEN, "s", "--", "starling"))],
           "Evader range $R_e$ [m]", [1.5, 2, 3, 4], "e2.png", (8.2, 3.9))

# one-panel charts of the story slides
fig, ax = plt.subplots(figsize=(6.6, 4.6))
for dx, lab, col, he in ((-.19, "Paper's herder", GREY, "metric"), (.19, "Our herder (7 nearest)", RED, "topological")):
    s = np.array([stat([r for r in e1 if (r["evaders"], r["herders_rule"], int(r["m"])) == ("metric", he, m)]) for m in M])
    ax.bar(np.array(M) + dx, 100 * s[:, 0], .36, color=col, label=lab, yerr=100 * s[:, 1:3].T, capsize=4, ecolor=INK, error_kw=dict(lw=1.3))
ax.set(xlabel="Number of herders", xticks=M, ylim=(0, 105), yticks=[0, 50, 100], yticklabels=["0%", "50%", "100%"])
ax.set_title("Runs that succeed", size=17)
fig.legend(frameon=False, loc="lower center", ncol=2, fontsize=15)
fig.tight_layout(rect=(0, .08, 1, 1))
fig.savefig(os.path.join(OUT, "e1_story.png"), dpi=200)

fig, ax = plt.subplots(figsize=(5.6, 4.2))
for dx, lab, c, ev in ((-.19, "Paper's evaders", GREY, "metric"), (.19, "Starling-like evaders", GREEN, "starling")):
    s = np.array([stat([r for r in e2 if r["evaders"] == ev and float(r["R_e"]) == x
                        and abs(float(r["R_h"]) - 1.5 * x) < 1e-9]) for x in RE])[:, 3:]
    ax.bar(np.arange(1, 4) + dx, s[1:, 0], .36, color=c, label=lab, yerr=s[1:, 1], capsize=4, ecolor=INK, error_kw=dict(lw=1.3))
    for i in (1, 2, 3):
        ax.text(i + dx, s[i].sum() + 18, f"{s[i, 0]:.0f}", ha="center", size=13)
    print("e2_story", lab, s.round(1).tolist())
ax.text(0, 30, "nobody\nfinishes", ha="center", color=RED, size=14)      # 0 of 50 runs at 1.5 m
ax.set(xlabel="How far an evader sees [m]", xticks=range(4), xticklabels=["1.5", "2", "3", "4"], xlim=(-.55, 3.5),
       ylim=(0, 780), yticks=[0, 300, 600], yticklabels=["0", "300 s", "600 s"])
ax.set_title("Time to bring the herd in", size=17)
fig.legend(frameon=False, loc="lower center", ncol=2, fontsize=13.5, columnspacing=1)
fig.tight_layout(rect=(0, .08, 1, 1))
fig.savefig(os.path.join(OUT, "e2_story.png"), dpi=200)

# last frame of the demo video
subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.1", "-i",
                os.path.join(HERE, "..", "demo_seeds0-3.mp4"),
                "-frames:v", "1", os.path.join(OUT, "demo_end.png")], check=True)
# posters of the embedded videos (shown in the PDF)
for video, t, name in (("../gazebo_best_paper_worst_seed0.mp4", 24, "gazebo_poster.png"),):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", os.path.join(HERE, video),
                    "-frames:v", "1", os.path.join(OUT, name)], check=True)
