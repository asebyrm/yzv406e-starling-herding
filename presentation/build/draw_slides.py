"""Every picture and video of the slides, in the look of look.py.

    python presentation/build/draw_slides.py            all
    python presentation/build/draw_slides.py s03 s08    only these slides

Numbers are read from the experiments' result files and all herds are real
runs, so nothing here is drawn by hand except the four small signs of slide 7.
Needs numpy, scipy, matplotlib, Pillow and ffmpeg, and the font Futura (macOS).
"""
import csv

from look import *   # noqa: F401,F403
from herding_sim import PAPER_START_DISTANCE, Params, Simulation, concave_obstacle  # noqa: E402
from stats import ci95, times_with_failures, wilson  # noqa: E402

K = 7
BAR = (1280, 60)                                 # caption bar of the Gazebo film, px


def rows(path):
    with open(os.path.join(ROOT, "experiments", path)) as f:
        return list(csv.DictReader(f))


def rate_time(rs):
    ok = [r["success"] == "True" for r in rs]
    t = times_with_failures(ok, [float(r["completion_time"]) for r in rs])
    return sum(ok), len(ok), t.mean(), ci95(t), wilson(sum(ok), len(ok))


def e1(evaders, rule, m):
    return rate_time([r for r in rows("e1_starling/results/e1_runs.csv") if r["part"] == "A" and
                      (r["evaders"], r["herders_rule"], int(r["m"])) == (evaders, rule, m)])


def play(p, limit=10000):
    s = Simulation(p)
    fr = [(s.Y.copy(), s.X.copy(), int(s.in_goal().sum()))]
    while not s.in_goal().all() and s.t < limit:
        s.step()
        fr.append((s.Y.copy(), s.X.copy(), int(s.in_goal().sum())))
    return s, fr


def nearest(P, i, k, R=np.inf):
    d = np.linalg.norm(P - P[i], axis=1)
    o = np.argsort(d)[1:]
    return o[d[o] <= R][:k]


def links(ax, P, i, js, color, lw=2.2, z=2):
    for j in js:
        ax.plot(*np.array([P[i], P[j]]).T, c=color, lw=lw, zorder=z, solid_capstyle="round")


# ---------------------------------------------------------------- backgrounds
def backgrounds():
    """Sky and land of each slide, and in the corner the run of slide 2 (four
    herders, seed 0): on slide 1 nobody is in, on slide 13 all 100 are."""
    s, fr = play(Params(n_herders=4, seed=0))
    count = np.array([f[2] for f in fr])
    for n in range(1, 15):
        want = min(100, round((n - 1) / 12 * 100))
        Y, X, c = fr[int(np.argmax(count >= want))]
        fig, ax = canvas(background(n))
        at = lambda P: np.asarray(P) * [-.072, -.072] + [12.42, 6.6]
        disc(ax, 12.42, 6.6, .36)
        r = np.linalg.norm(Y, axis=1) <= s.p.goal_radius + 1e-6
        ax.scatter(*at(Y[r]).T, s=2.6, c=INK, lw=0, zorder=3)
        ax.scatter(*at(Y[~r]).T, s=2.6, c=PALE, lw=0, zorder=3)
        ax.scatter(*at(X).T, s=16, c=RED, marker="^", lw=0, zorder=4)
        print("slide", n, "in goal", c)
        fig.savefig(os.path.join(FIG, f"bg{n:02d}.jpg"), dpi=144, pil_kwargs=dict(quality=92))
        plt.close(fig)


def bg(n):
    return np.asarray(Image.open(os.path.join(FIG, f"bg{n:02d}.jpg")).convert("RGB"), float) / 255


# ---------------------------------------------------------------- 1: the photo
def s01():
    """In the photo itself, one bird after another is joined to its seven nearest."""
    g = np.asarray(gold().convert("L"), float)
    lab, m = ndimage.label(g < 95)
    sl = ndimage.find_objects(lab)
    size = ndimage.sum(np.ones_like(g), lab, range(1, m + 1))
    C = np.array(ndimage.center_of_mass(np.ones_like(g), lab, range(1, m + 1)))[:, ::-1]
    keep = (size > 25) & (size < 900) & (C[:, 1] < 780)
    P = C[keep] * W / 1920
    # stops along the flock, left to right, where birds are far enough apart to see the lines
    stops = []
    for x, y in ((1.75, 1.75), (3.7, 1.35), (5.3, 4.05), (7.6, 2.1), (9.9, 2.7), (8.3, 4.6), (10.2, 4.75)):
        near = np.argsort(np.linalg.norm(P - [x, y], axis=1))[:25]
        stops.append(max(near, key=lambda i: np.linalg.norm(P[nearest(P, i, 7)] - P[i], axis=1).mean()))
    fig, ax = canvas(bg(1))
    v = Video("open", fig)
    lines = [ax.plot([], [], c=RED, lw=3, solid_capstyle="round", zorder=4)[0] for _ in range(7)]
    dots = ax.scatter([], [], s=34, c=RED, lw=0, zorder=5)
    v.fixed(*lines, dots)
    v.frame(20)
    for lap in range(2):
        for q, i in enumerate(stops):
            js = nearest(P, i, 7)
            for f in range(45):
                for k, (ln, j) in enumerate(zip(lines, js)):
                    a = np.clip((f - 2.5 * k) / 6, 0, 1)
                    e = P[i] + a * (P[j] - P[i])
                    ln.set_data([P[i, 0], e[0]], [P[i, 1], e[1]])
                    ln.set_alpha(1 if f < 38 else (45 - f) / 8)
                got = [P[i]] + [P[j] for k, j in enumerate(js) if f >= 2.5 * k + 6]
                dots.set_offsets(got)
                dots.set_alpha(1 if f < 38 else (45 - f) / 8)
                v.frame()
                if lap == 0 and q == 2 and f == 34:
                    v.poster()
    v.close()


# ---------------------------------------------------------------- 2: one run
def s02():
    s, fr = play(Params(n_herders=4, seed=0))
    print("run of slide 2 ends after", s.t * .1, "s")
    A = np.concatenate([np.concatenate(f[:2]) for f in fr])
    print("extent", A.min(0), A.max(0))
    at = place(3.05, 2.78, .222)
    fig, ax = canvas(bg(2))
    disc(ax, *at([0, 0]), 5 * .222)
    ev, he = flock(ax, at(fr[0][0]), .115), herders(ax, at(fr[0][1]))
    v = Video("run", fig)
    v.fixed(ev, he)
    n = 24 * 25
    for k, i in enumerate((np.linspace(0, 1, n) ** 1.6 * (len(fr) - 1)).astype(int)):
        ev.set_offsets(at(fr[i][0]))
        he.set_offsets(at(fr[i][1]))
        v.frame(25 if k == n - 1 else 1)
        if k == n // 3:
            v.poster()
    v.close()


# ---------------------------------------------------------------- 3 and 6: who is considered
def moment():
    """Rule of scripts/draw_method.py: 3 metric herders, seed 0, first moment after
    5 s at which the two rules pick evaders more than 2.5 m apart."""
    s = Simulation(Params(n_herders=3, seed=0))
    while True:
        s.step()
        if s.t < 50:
            continue
        D, dg = np.linalg.norm(s.X[:, None] - s.Y[None], axis=2), np.linalg.norm(s.Y - s.c, axis=1)
        for i in range(3):
            see = np.where(D[i] <= s.p.R_h)[0]
            if len(see) <= K:
                continue
            near = see[np.argsort(D[i][see])[:K]]
            a, b = see[np.argmax(dg[see])], near[np.argmax(dg[near])]
            if np.linalg.norm(s.Y[a] - s.Y[b]) > 2.5:
                return s, i, see, near, a, b


def steer(s, a):
    y = s.Y[a]
    return y + s.p.delta * s.p.R_e * (y - s.c) / np.linalg.norm(y - s.c)


def arrow(ax, p, q, color=RED, lw=3.4, z=4):
    ax.annotate("", q, p, arrowprops=dict(arrowstyle="-|>,head_width=.32,head_length=.6", color=color, lw=lw, shrinkA=13, shrinkB=0,
                                          mutation_scale=16), zorder=z)


def s03():
    s, i, see, near, a, b = moment()
    print("herder", s.X[i], "outmost", s.Y[a], "steer", steer(s, a), "t", s.t * .1)
    k = .47
    at = place(1.95, 2.95, k)
    x, y, q = at(s.X[i]), at(s.Y[a]), at(steer(s, a))
    print("on the slide: herder", x, "outmost", y, "steering point", q)
    fig, ax = canvas()
    disc(ax, *at([0, 0]), 5 * k)
    flock(ax, at(s.Y), .2)
    herders(ax, x, 420)
    save(fig, "s03_base")
    fig, ax = canvas()
    ring(ax, *x, s.p.R_h * k)
    flock(ax, at(s.Y[see]), .2, RED)
    save(fig, "s03_look")
    fig, ax = canvas()
    disc(ax, *y, .2, fc="none", ec=RED, lw=3.4, z=5)
    save(fig, "s03_pick")
    fig, ax = canvas()
    arrow(ax, x, q)
    save(fig, "s03_push")


def loose_bird(s, least=20):
    """Of the evaders with `least` or more others in range, the one whose seven
    nearest are farthest away: there the seven lines can be seen."""
    D = np.linalg.norm(s.Y[:, None] - s.Y[None], axis=2)
    n = (D <= s.p.R_e).sum(1) - 1
    j = int(np.argmax(np.where(n >= least, np.sort(D, 1)[:, 1:8].mean(1), 0)))
    print("bird", j, "sees", n[j], "seven nearest at", np.sort(D[j])[1:8].round(2))
    return j, D


def s04():
    s, *_ = moment()
    j, D = loose_bird(s)
    k = .62
    for name, x, n, col, R in (("two", 2.35, 2, PAPER, 2.0), ("all", 11.0, 999, PAPER, 2.0), ("seven", 6.67, 7, RED, 2.0)):
        fig, ax = canvas()
        at = lambda P: (np.asarray(P) - s.Y[j]) * [k, -k] + [x, 1.78]
        P = at(s.Y)
        js = nearest(s.Y, j, n, R)
        show = D[j] <= R
        links(ax, P, j, js, col, 3.4 if n == 7 else 2.2)
        flock(ax, P[show], .15)
        flock(ax, P[j], .3, col if n == 7 else INK, 5)
        print(name, len(js), "neighbours")
        save(fig, "s04_" + name)


def s05():
    s = Simulation(Params(n_herders=5, seed=0))
    k = .43
    at = place(2.95, 2.85, k)
    fig, ax = canvas()
    disc(ax, *at([0, 0]), 5 * k)
    flock(ax, at(s.Y), .1)
    herders(ax, at(s.X), 260)
    print("herd", at(s.Y.mean(0)), "herders", at(s.X).round(2).tolist())
    save(fig, "s05_base")
    fig, ax = canvas()                              # a ruler with one dot per metre
    P = at(np.array([[m, -5.75] for m in range(13)]))
    ax.scatter(*P.T, s=[90 if m in (0, 12) else 26 for m in range(13)], c=INK, lw=0)
    save(fig, "s05_ruler")


def s06():
    s, i, see, near, a, b = moment()
    j, D = loose_bird(s)
    r, y0 = 1.36, 1.95
    print("evader sees", int((D[j] <= s.p.R_e).sum()) - 1, "herder sees", len(see))
    fig, ax = canvas()
    for x, n, col in ((2.0, 999, PAPER), (5.05, 7, RED)):
        k = r / s.p.R_e
        P = (s.Y - s.Y[j]) * [k, -k] + [x, y0]
        js = nearest(s.Y, j, n, s.p.R_e)
        ring(ax, x, y0, r, col)
        links(ax, P, j, js, col, 2.4)
        flock(ax, P[D[j] <= s.p.R_e * .97], .13)
        flock(ax, P[js], .15, col, 4)
        flock(ax, P[j], .3, INK, 5)
    save(fig, "s06_evader")
    fig, ax = canvas()
    d = np.linalg.norm(s.Y - s.X[i], axis=1)
    for x, use, t, col in ((8.3, see, a, PAPER), (11.35, near, b, RED)):
        k = r / s.p.R_h
        at = lambda P: (np.asarray(P) - s.X[i]) * [k, -k] + [x, y0]
        ring(ax, x, y0, r, col)
        flock(ax, at(s.Y[d <= s.p.R_h * .97]), .13)
        flock(ax, at(s.Y[use]), .15, col, 4)
        herders(ax, at(s.X[i]), 260)
        arrow(ax, at(s.X[i]), at(steer(s, t)), lw=2.8)
        disc(ax, *at(s.Y[t]), .14, fc="none", ec=INK, lw=2.6, z=6)
    save(fig, "s06_herder")


def s07():
    """Four signs: seven links; four ranges; the wall; a two-wheeled robot."""
    y = 1.55
    s, *_ = moment()
    j, D = loose_bird(s)
    fig, ax = canvas()
    js = nearest(s.Y, j, 7)
    k = .85 / D[j][js].max()
    P = (s.Y - s.Y[j]) * [k, -k] + [1.75, y]
    links(ax, P, j, js, RED, 3.4)
    flock(ax, P[js], .24)
    flock(ax, P[j], .36, RED, 5)
    save(fig, "s07_1")
    fig, ax = canvas()
    for R in (1.5, 2, 3, 4):
        ring(ax, 4.95, y, R * .27, INK if R != 2 else RED)
    flock(ax, [4.95, y], .3)
    save(fig, "s07_2")
    fig, ax = canvas()
    x = 8.1
    ax.plot([x + .15, x - .55, x + .15], [y - .95, y, y + .95], c=INK, lw=9, solid_capstyle="round", solid_joinstyle="round")
    rng = np.random.default_rng(3)
    q = rng.uniform(-1, 1, (400, 2)) * [.5, .5] + [0, 0]
    q = q[(np.linalg.norm(q, axis=1) < .45) & (q[:, 0] > -.32 + .7 * abs(q[:, 1]))]
    pick = [q[0]]
    for c in q[1:]:
        if min(np.linalg.norm(c - e) for e in pick) > .15:
            pick.append(c)
    flock(ax, np.array(pick) + [x + .05, y], .19)
    herders(ax, [x + .9, y], 300)
    save(fig, "s07_3")
    fig, ax = canvas()
    x = 11.25
    for dy in (-.72, .72):
        ax.add_patch(plt.matplotlib.patches.FancyBboxPatch((x - .28, y + dy - .1), .56, .2, boxstyle="round,pad=0,rounding_size=.08", fc=INK, lw=0))
    disc(ax, x, y, .66, fc=RED)
    ax.plot([x, x + .62], [y, y], c=PALE, lw=7, solid_capstyle="butt", zorder=3)      # where it is heading
    disc(ax, x, y, .13, z=3)
    save(fig, "s07_4")


# ---------------------------------------------------------------- 8: the same start twice
def duel_seed():
    """First seed of the most common outcome with 3 herders (only ours finishes)."""
    ok = {}
    for r in rows("e1_starling/results/e1_runs.csv"):
        if r["part"] == "A" and r["evaders"] == "metric" and r["m"] == "3":
            ok.setdefault(int(r["seed"]), {})[r["herders_rule"]] = r["success"] == "True"
    g = {}
    for seed in sorted(ok):
        g.setdefault((ok[seed]["metric"], ok[seed]["topological"]), []).append(seed)
    print("outcomes (paper, ours):", {k: len(v) for k, v in g.items()})
    return max(g.values(), key=len)[0], g


def s08():
    seed, g = duel_seed()
    runs = [play(Params(n_herders=3, seed=seed, herder_k=k)) for k in (None, K)]
    done = [s.t * .1 if s.in_goal().all() else None for s, _ in runs]
    A = [np.concatenate([np.concatenate(f[:2]) for f in fr]) for _, fr in runs]
    print("seed", seed, "finished", done, "in goal", [fr[-1][2] for _, fr in runs], "extent", [(a.min(0).round(1), a.max(0).round(1)) for a in A])
    lo, hi = np.min([a.min(0) for a in A], 0), np.max([a.max(0) for a in A], 0)
    k = min(4.25 / (hi[1] - lo[1]), 6.0 / (hi[0] - lo[0]))
    fig, ax = canvas(bg(8))
    art = []
    for (s, fr), x0 in zip(runs, (.45, 7.0)):
        at = place(x0 + 2.95 - k * (lo[0] + hi[0]) / 2, 2.88 + k * (lo[1] + hi[1]) / 2, k)
        disc(ax, *at([0, 0]), 5 * k)
        art.append((at, flock(ax, at(fr[0][0]), .1), herders(ax, at(fr[0][1]), 150),
                    ax.text(x0 + 5.75, .62, "", ha="right", va="center", size=20)))
    v = Video("duel", fig)
    v.fixed(*[a for t in art for a in t[1:]])
    n = 20 * 25
    idx = list((np.linspace(0, 1, n) ** 1.5 * 10000).astype(int))
    for q, i in enumerate(idx):
        for (at, ev, he, tx), (s, fr), d in zip(art, runs, done):
            Y, X, c = fr[min(i, len(fr) - 1)]
            ev.set_offsets(at(Y))
            he.set_offsets(at(X))
            over = d is not None and i >= len(fr) - 1
            tx.set_text(f"all in, {d:.0f} s" if over else f"{c} of 100 in, {i * .1:.0f} s")
            tx.set_color(RED if over else INK)
        v.frame(25 if q == n - 1 else 1)
    v.poster()
    v.close()
    # the outcome of all 50 starts, one bird per start
    fig, ax = canvas()
    x = .62
    for key, col in (((False, True), RED), ((True, True), INK), ((False, False), PAPER), ((True, False), PAPER)):
        m = len(g[key])
        flock(ax, np.c_[x + .19 * np.arange(m), np.full(m, 4.9)], .18, col)
        print(key, m, "from x", round(x, 2))
        x += .19 * m + .6
    save(fig, "s08_fifty")


# ---------------------------------------------------------------- charts
def trail(ax, x, y, sec, ci, k, color, bird=.26, step=20):
    """Time as the path of a bird: one dot per `step` seconds, bracket = 95 % interval."""
    e = x + sec * k
    n = np.arange(0, sec - 1e-9, step)
    ax.scatter(x + n * k, np.full(len(n), y), s=15, c=color, lw=0, zorder=3)
    if ci * k > .04:
        ax.plot([e - ci * k, e + ci * k], [y + .2, y + .2], c=color, lw=1.6)
        for q in (-1, 1):
            ax.plot([e + q * ci * k] * 2, [y + .14, y + .26], c=color, lw=1.6)
    flock(ax, [e, y], bird, color, 5)
    return e


def in_out(ax, x, y, r, n, total, color, seed):
    """`total` runs: n birds inside the goal, the others around it."""
    rng = np.random.default_rng(seed)
    t = np.arange(n) * np.pi * (3 - 5 ** .5)
    q = r * .84 * np.sqrt((np.arange(n) + .5) / max(n, 1))
    disc(ax, x, y, r)
    if n:
        flock(ax, np.c_[x + q * np.cos(t), y + q * np.sin(t)] + rng.normal(0, .012, (n, 2)), .19, color)
    out = total - n
    t = 2 * np.pi * (np.arange(out) + .5) / max(out, 1)
    d = r + .22 + .17 * (np.arange(out) % 2)
    flock(ax, np.c_[x + d * np.cos(t), y + d * np.sin(t)], .15, color)


def s09():
    for m in (2, 3, 4, 5):
        p, o = e1("metric", "metric", m), e1("metric", "topological", m)
        print(m, "herders: paper", p[0], f"{p[2]:.0f}±{p[3]:.0f}", np.round(p[4], 2), "ours", o[0], f"{o[2]:.0f}±{o[3]:.0f}", np.round(o[4], 2))
    p, o = e1("metric", "metric", 3), e1("metric", "topological", 3)
    fig, ax = canvas()
    in_out(ax, 2.0, 2.55, 1.12, p[0], p[1], PAPER, 1)
    k = 4.15 / 700
    print("ends", trail(ax, 7.75, 1.62, *e1("metric", "metric", 4)[2:4], k, PAPER))
    save(fig, "s09_base")
    fig, ax = canvas()
    in_out(ax, 5.4, 2.55, 1.12, o[0], o[1], RED, 2)
    print("ends", trail(ax, 7.75, 2.92, *e1("metric", "topological", 4)[2:4], k, RED))
    save(fig, "s09_herders")
    fig, ax = canvas()
    t = e1("topological", "metric", 4)
    print("starling evaders", t, "ends", trail(ax, 7.75, 4.22, *t[2:4], k, RED))
    save(fig, "s09_evaders")


def s10():
    rs = rows("e2_sensing_range/results/e2_runs.csv")
    fig, ax = canvas()
    k = 3.9 / 700
    for q, R in enumerate((1.5, 2.0, 3.0, 4.0)):
        for dy, ev, col in ((-.15, "metric", PAPER), (.2, "starling", RED)):
            n, N, t, ci, _ = rate_time([r for r in rs if r["evaders"] == ev and float(r["R_e"]) == R and abs(float(r["R_h"]) - 1.5 * R) < 1e-9])
            y = 1.3 + q * .86 + dy
            print(R, ev, f"{n}/{N} {t:.0f}±{ci:.0f} s", "y", round(y, 2), "end", round(1.6 + t * k, 2))
            if n:
                trail(ax, 1.6, y, t, 0, k, col, .22)
    save(fig, "s10_chart")
    gazebo()


def gazebo():
    """The Gazebo film of presentation/, with its captions in the deck's type."""
    from PIL import ImageDraw, ImageFont
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Futura.ttc", 32)
    src = os.path.join(HERE, "..", "gazebo_best_paper_worst_seed0.mp4")
    inputs, chain, last = [], "", "0:v"
    parts = ((0, 236, "They see 4 m: all in after 9 s   (real time)"), (237, 551, "They see 2 m: all in after 47 s   (5x)"),
             (552, 9999, "They see 1.5 m: all in after 51 s   (5x)      15 of 20 runs finish"))
    for q, (a, b, text) in enumerate(parts, 1):
        im = Image.new("RGB", (BAR[0], BAR[1]), LAND)
        ImageDraw.Draw(im).text((22, BAR[1] // 2), text, font=font, fill=PALE, anchor="lm")
        f = os.path.join(FIG, f"_cap{q}.png")
        im.save(f)
        inputs += ["-i", f]
        chain += f"[{last}][{q}:v]overlay=0:0:enable='between(n,{a},{b})'[v{q}];"
        last = f"v{q}"
    out = os.path.join(FIG, "gazebo.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, *inputs, "-filter_complex", chain.rstrip(";"), "-map", f"[{last}]",
                    "-pix_fmt", "yuv420p", "-crf", "20", out], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "24", "-i", out, "-frames:v", "1", os.path.join(FIG, "gazebo_poster.png")], check=True)
    for q in (1, 2, 3):
        os.remove(os.path.join(FIG, f"_cap{q}.png"))


def s11():
    sys.path.insert(0, os.path.join(ROOT, "experiments", "e3_concave_obstacle"))
    from run_e3 import RULES
    from solid_wall import CORNERS, SolidWallSimulation
    for rule, name, x in (("NLA", "tight", 1.55), ("SAC k=7", "loose", 7.95)):
        s = SolidWallSimulation(Params(n_herders=5, seed=47, obstacles=concave_obstacle(0.1), init_distance=PAPER_START_DISTANCE, **RULES[rule]))
        while s.t < 1000:
            s.step()
        fig, ax = canvas()
        at = place(x, 2.45, .158)
        disc(ax, *at([0, 0]), 5 * .158)
        ax.plot(*at(CORNERS).T, c=INK, lw=6, solid_capstyle="round", solid_joinstyle="round", zorder=2)
        flock(ax, at(s.Y), .105)
        herders(ax, at(s.X), 130)
        print(rule, "in goal", s.in_goal().sum(), "extent", at(s.Y).min(0).round(2), at(s.Y).max(0).round(2))
        save(fig, "s11_" + name)


def s12():
    """One trip to the other side of the herd (a sign, not a run)."""
    s, *_ = moment()
    fig, ax = canvas()
    y = s.Y - s.Y.mean(0)
    P = y / np.abs(y).max() * [1.05, -1.05] + [2.35, 1.95]
    flock(ax, P, .15)
    t = np.linspace(-.42, 1.02, 17) * np.pi
    q = np.c_[2.35 + 1.55 * np.cos(t), 1.95 + 1.45 * np.sin(t)]
    ax.scatter(*q[1:-1].T, s=26, c=RED, lw=0)
    herders(ax, q[-1], 420)
    ax.scatter(*q[0], s=420, marker="^", fc="none", ec=RED, lw=2.2)
    save(fig, "s12_trip")


JOBS = dict(bg=backgrounds, s01=s01, s02=s02, s03=s03, s04=s04, s05=s05, s06=s06, s07=s07, s08=s08, s09=s09, s10=s10, s11=s11, s12=s12)
if __name__ == "__main__":
    for name in sys.argv[1:] or JOBS:
        JOBS[name]()
