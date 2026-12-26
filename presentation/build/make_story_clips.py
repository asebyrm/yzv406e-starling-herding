"""Clips and stills for the story slides (needs ffmpeg and Pillow).

    python presentation/build/make_story_clips.py open|close|run|duel|scope   (one each)

open, close: slow zoom over a starling photo, darkened at the bottom for text.
  starlings_open.jpg   "Studland starlings", Tanya Hart, CC BY-SA 2.0
  starlings_close.jpg  "Sort sol ved Ornso 2007", Christoffer A. Rasmussen, public domain
  (both from Wikimedia Commons, scaled down)
run:   the paper's method, 4 herders, seed 0, one whole run sped up.
scope: the start of a run with its sizes.
"""
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
sys.path.insert(0, os.path.join(HERE, "..", ".."))
INK, GREEN, RED, GREY = "#1B2430", "#2E8B7A", "#C8553D", "#7A8B94"


def encoder(name, w, h, fps):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}",
                             "-r", str(fps), "-i", "-", "-pix_fmt", "yuv420p", "-crf", "23",
                             os.path.join(FIG, name + ".mp4")], stdin=subprocess.PIPE)


def zoom(name, box0, box1, dark, seconds=26, fps=25, W=1920, H=1080):
    """box: (centre x, centre y, width) as fractions of the photo; from box0 to box1."""
    from PIL import Image
    im = Image.open(os.path.join(FIG, f"starlings_{name}.jpg")).convert("RGB")
    y = np.linspace(0, 1, H)[:, None, None]
    shade = 1 - dark * np.clip((y - .45) / .4, 0, 1)
    out = encoder(f"starlings_{name}", W, H, fps)
    n = seconds * fps
    for i in range(n):
        a = i / (n - 1)
        cx, cy, bw = ((1 - a) * np.array(box0) + a * np.array(box1)) * (im.width, im.height, im.width)
        s = bw / W
        f = im.transform((W, H), Image.AFFINE, (s, 0, cx - bw / 2, 0, s, cy - bw * H / W / 2), Image.BICUBIC)
        f = (np.asarray(f) * shade).astype(np.uint8)
        out.stdin.write(f.tobytes())
        if i == n // 2:
            Image.fromarray(f).save(os.path.join(FIG, f"starlings_{name}_poster.jpg"), quality=88)
    out.stdin.close()
    out.wait()


def scene(ax, s, size=1):
    import matplotlib.pyplot as plt
    ax.add_patch(plt.Circle(s.c, s.p.goal_radius, color=GREEN, alpha=.16, lw=0))
    ax.add_patch(plt.Circle(s.c, s.p.goal_radius, fill=False, color=GREEN, lw=2 * size))
    ev = ax.scatter(*s.Y.T, s=26 * size, c=INK, lw=0, zorder=3)
    he = ax.scatter(*s.X.T, s=130 * size, facecolors="white", edgecolors=RED, marker="^", lw=2.4 * size, zorder=4)
    ax.set(aspect="equal", xticks=[], yticks=[])
    ax.axis("off")
    return ev, he


def run():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from herding_sim import Params, Simulation
    s = Simulation(Params(n_herders=4, seed=0))
    frames = [(s.Y.copy(), s.X.copy())]
    while not s.in_goal().all() and s.t < 10000:
        s.step()
        frames.append((s.Y.copy(), s.X.copy()))
    print("run finished:", bool(s.in_goal().all()), "after", s.t * .1, "s")
    fps, seconds = 25, 24
    # the start slower than the rest: the frame number grows with time^1.6
    idx = (np.linspace(0, 1, fps * seconds) ** 1.6 * (len(frames) - 1)).astype(int)
    s0 = Simulation(Params(n_herders=4, seed=0))
    fig = plt.figure(figsize=(9.6, 7.2), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ev, he = scene(ax, s0)
    P = np.concatenate([np.concatenate(f) for f in frames])
    print("extent", P.min(0), P.max(0))
    ax.set(xlim=(-11.2, 20), ylim=(-12.6, 10.8))
    out = encoder("herding_run", 960, 720, fps)
    for k, i in enumerate(list(idx) + [len(frames) - 1] * fps):
        ev.set_offsets(frames[i][0])
        he.set_offsets(frames[i][1])
        fig.canvas.draw()
        out.stdin.write(np.asarray(fig.canvas.buffer_rgba())[..., :3].tobytes())
        if k == len(idx) // 3:
            fig.savefig(os.path.join(FIG, "herding_run_poster.png"))
    out.stdin.close()
    out.wait()


def duel():
    """The same start with the paper's herders (left) and ours (right).

    Start chosen by rule, and the slide says so: the first seed of the most
    common outcome over E1's 50 seeds with 3 herders (only ours finishes, 23 of 50).
    """
    import csv
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from herding_sim import Params, Simulation
    ok = {}
    for r in csv.DictReader(open(os.path.join(HERE, "../../experiments/e1_starling/results/e1_runs.csv"))):
        if r["part"] == "A" and r["evaders"] == "metric" and r["m"] == "3":
            ok.setdefault(int(r["seed"]), {})[r["herders_rule"]] = r["success"] == "True"
    groups = {}
    for seed in sorted(ok):
        groups.setdefault((ok[seed]["metric"], ok[seed]["topological"]), []).append(seed)
    seed = max(groups.values(), key=len)[0]
    print({k: len(v) for k, v in groups.items()}, "seed", seed)
    sims = [Simulation(Params(n_herders=3, seed=seed)), Simulation(Params(n_herders=3, seed=seed, herder_k=7))]
    runs, done = [], []
    for s in sims:
        fr = [(s.Y.copy(), s.X.copy(), 0)]
        while not s.in_goal().all() and s.t < 10000:
            s.step()
            fr.append((s.Y.copy(), s.X.copy(), int(s.in_goal().sum())))
        runs.append(fr)
        done.append(s.t * .1 if s.in_goal().all() else None)
    print("finished at", done, "in goal", [f[-1][2] for f in runs])
    Q = [np.concatenate([np.concatenate(f[:2]) for f in fr]) for fr in runs]
    print("extent", [(q.min(0).round(1), q.max(0).round(1)) for q in Q])
    fps, seconds = 25, 20
    idx = (np.linspace(0, 1, fps * seconds) ** 1.5 * 10000).astype(int)
    fig = plt.figure(figsize=(18, 6.4), dpi=100)
    lo, hi = np.min([q.min(0) for q in Q], 0) - 1, np.max([q.max(0) for q in Q], 0) + 1
    h = max(hi[1] - lo[1], (hi[0] - lo[0]) * 5.7 / 8.9)
    mid = (lo + hi) / 2
    art = []
    for i, (name, col) in enumerate((("Paper: every evader in range", "#626E76"), ("Ours: the 7 nearest", RED))):
        ax = fig.add_axes([i * .5 + .003, .005, .494, .89])
        ev, he = scene(ax, Simulation(Params(n_herders=3, seed=seed)), .8)
        ax.axis("on")
        for sp in ax.spines.values():
            sp.set(color="#C9D3D7", lw=1.5)
        ax.set(xlim=(mid[0] - h * 4.45 / 5.7, mid[0] + h * 4.45 / 5.7), ylim=(mid[1] - h / 2, mid[1] + h / 2))
        fig.text(i * .5 + .25, .945, name, fontsize=25, weight="bold", color=col, ha="center", va="center")
        art.append((ev, he, ax.text(.98, .95, "", transform=ax.transAxes, fontsize=23, ha="right", va="top", color=INK, linespacing=1.4)))
    out = encoder("duel", 1800, 640, fps)
    for i in list(idx) + [10000] * fps:
        for (ev, he, tx), fr, d in zip(art, runs, done):
            Y, X, n = fr[min(i, len(fr) - 1)]
            ev.set_offsets(Y)
            he.set_offsets(X)
            over = d is not None and i >= len(fr) - 1
            tx.set_text(f"all in after {d:.0f} s" if over else f"{n} of 100 in\n{i * .1:.0f} s" + ("  (time is up)" if i == 10000 else ""))
            tx.set_color(GREEN if over else INK)
        fig.canvas.draw()
        out.stdin.write(np.asarray(fig.canvas.buffer_rgba())[..., :3].tobytes())
    fig.savefig(os.path.join(FIG, "duel_poster.png"))
    out.stdin.close()
    out.wait()


def scope():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from herding_sim import Params, Simulation
    s = Simulation(Params(n_herders=5, seed=0))
    print("centre", s.c, "herders", s.X, "herd", s.Y.mean(0))
    fig = plt.figure(figsize=(7.4, 4.9))
    ax = fig.add_axes([0, 0, 1, 1])
    scene(ax, s, .6)
    m, c, r = s.Y.mean(0), s.c, s.p.goal_radius
    for v in range(-20, 40, 2):
        ax.axvline(v, color="#DDE4E6", lw=.7, zorder=0)
        ax.axhline(v, color="#DDE4E6", lw=.7, zorder=0)
    t = dict(fontsize=16, ha="center", va="center", bbox=dict(fc="white", ec="none", pad=1.5))
    ar = dict(arrowstyle="<->", color=INK, lw=1.6, shrinkA=0, shrinkB=0)
    ax.annotate("", (c[0] - r, c[1]), (c[0] + r, c[1]), arrowprops=dict(ar, color=GREEN))
    ax.text(c[0], c[1] + .9, "goal, 10 m wide", color=GREEN, fontsize=16, ha="center", va="center")
    u = (m - c) / np.linalg.norm(m - c)
    q = np.array([u[1], -u[0]]) * (1 if u[0] < 0 else 1) * 6.3
    if q[1] > 0:
        q = -q
    ax.annotate("", c + q, m + q, arrowprops=ar)
    for a in (c, m):
        ax.plot(*np.array([a, a + q]).T, ":", color=INK, lw=1)
    ax.text(*((c + m) / 2 + q), "12 m", color=INK, **t)
    ax.text(m[0], m[1] + 3.6, "100 evaders", color=INK, **t)
    ax.text(m[0], m[1] - 3.6, "2–5 herders", color=RED, **t)
    mid = (c + m) / 2
    ax.set(xlim=(mid[0] - 12.4, mid[0] + 12.4), ylim=(mid[1] - 8.9, mid[1] + 7.5))
    fig.savefig(os.path.join(FIG, "scope.png"), dpi=200)


JOBS = {"open": lambda: zoom("open", (.5, .60, .98), (.47, .56, .80), .55),
        "close": lambda: zoom("close", (.5, .52, .80), (.5, .58, .99), .80, 24),
        "run": run, "duel": duel, "scope": scope}
if __name__ == "__main__":
    JOBS[sys.argv[1]]()
