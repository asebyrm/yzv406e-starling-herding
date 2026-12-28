"""The look of the slides: one evening, from golden hour to dusk.

Everything comes from the project itself:
  sky    colours sampled from the two starling photos, one step darker per slide
  land   the tree line of the opening photo; the title stands on it
  birds  evaders are drawn with silhouettes cut out of the opening photo
  goal   a pale disc, herders are red triangles
Slides are drawn in inches (13.333 x 7.5, y down), as in build_slides.js.
"""
import os
import subprocess
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PathCollection
from matplotlib.path import Path
from matplotlib.transforms import IdentityTransform
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
FIG = os.path.join(HERE, "figures")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
W, H = 40 / 3, 7.5
INK, RED, PAPER, PALE = "#15161C", "#BF1029", "#5D5864", "#FFF7E2"
LAND = "#0C0D10"
# sky at the horizon per slide (1 and 13 are photos)
SKY = {2: "#F7DC92", 3: "#F8D28C", 4: "#F8C88C", 5: "#F7BD91", 6: "#F4B39A", 7: "#EEABA3", 8: "#E3A6AD",
       9: "#D5A5B7", 10: "#C4A5BF", 11: "#ADA2C4", 12: "#929DC2", 14: "#33456B"}
plt.rcParams.update({"font.family": "Futura", "font.size": 16, "text.color": INK, "axes.edgecolor": INK})


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


# --- the opening photo: "Sort sol ved Ornso 2007", C. A. Rasmussen, public domain
def crop(name, top, w=1920, h=1080):
    im = Image.open(os.path.join(FIG, name)).convert("RGB")
    return im.crop((0, top, im.width, top + round(im.width * 9 / 16))).resize((w, h), Image.LANCZOS)


def gold():
    return crop("starlings_close.jpg", 322)


def dusk():
    return crop("starlings_open.jpg", 20)


def land_mask(w=1920, h=1080):
    """Opacity of the land: the dark area joined to the bottom edge."""
    g = np.asarray(gold().convert("L"), float)
    a = np.clip((92 - g) / 45, 0, 1)
    lab, _ = ndimage.label(a > .3)
    keep = ndimage.binary_dilation(lab == lab[-1, 0], iterations=2)
    a = a * keep
    for x in range(a.shape[1]):                   # no holes below the tree tops
        ys = np.where(a[:, x] > .95)[0]
        ys = ys[ys > .74 * h]
        if len(ys):
            a[ys[0]:, x] = 1
    a[: int(.70 * h)] = 0
    return a


def cut_birds():
    """Outlines of single birds in the opening photo, centred, unit size, y up."""
    im = Image.open(os.path.join(FIG, "starlings_close.jpg")).convert("L")
    g = np.asarray(im, float)[440:1130]
    lab, m = ndimage.label(g < 95)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        area = (lab[sl] == i).sum()
        if not (13 <= ww <= 26 and 11 <= hh <= 24 and 60 <= area <= 170):
            continue
        fill = area / (ww * hh)
        y0, x0 = max(sl[0].start - 3, 0), max(sl[1].start - 3, 0)
        z = g[y0:sl[0].stop + 3, x0:sl[1].stop + 3].copy()
        other = lab[y0:sl[0].stop + 3, x0:sl[1].stop + 3]
        if ((other > 0) & (other != i)).any():     # only birds that stand alone
            continue
        z = ndimage.zoom(z, 4, order=3)
        fig, ax = plt.subplots()
        segs = max(ax.contour(z, [105]).allsegs[0], key=len)
        plt.close(fig)
        p = segs - (segs.max(0) + segs.min(0)) / 2
        out.append((fill, p / np.ptp(p, axis=0).max()))
    out.sort(key=lambda t: t[0])                   # spread wings first
    pick = [out[int(k)][1] for k in np.linspace(0, len(out) * .75, 14)]
    return [Path(pick[k] * [1, -1]) for k in (0, 2, 3, 4, 6, 8, 9, 13)]   # the clearest eight


BIRDS = cut_birds()


# --- drawing in slide inches
def background(n):
    """Sky of slide n with the land, as a 1920 x 1080 array 0..1."""
    if n in (1, 13):
        return np.asarray(gold() if n == 1 else dusk(), float) / 255
    low = rgb(SKY[n])
    a = .03 + .02 * n                              # the blue comes from above
    top = low * (1 - a) + a * rgb("#7F93B5") if n < 14 else low * .55
    y = np.clip(np.linspace(0, 1, 1080) / .78, 0, 1)[:, None, None] ** 1.4
    sky = (top + (low - top) * y) * np.ones((1, 1920, 1))
    m = land_mask()[..., None]
    return (sky * (1 - m) + rgb(LAND) * m) / 255


def canvas(bg=None):
    fig = plt.figure(figsize=(W, H), dpi=144)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, W), ylim=(H, 0))
    ax.axis("off")
    if bg is not None:
        ax.imshow(bg, extent=(0, W, H, 0), aspect="auto", interpolation="bilinear", zorder=-10)
        ax.set(xlim=(0, W), ylim=(H, 0))
    else:
        fig.patch.set_alpha(0)
    return fig, ax


def save(fig, name):
    fig.savefig(os.path.join(FIG, name + ".png"), dpi=144, transparent=fig.patch.get_alpha() == 0)
    plt.close(fig)


def flock(ax, P, size=.15, color=INK, z=3):
    """Evaders at the slide positions P, drawn as starlings `size` inches wide."""
    P = np.atleast_2d(P)
    shapes = BIRDS[:len(P)] if len(P) > 1 else [BIRDS[2]]    # never more outlines than birds
    c = PathCollection(shapes, sizes=[(size * 72) ** 2], offsets=P, offset_transform=ax.transData,
                       facecolors=color, linewidths=0, zorder=z)
    c.set_transform(IdentityTransform())           # the outlines are in inches, only the positions are slide coordinates
    return ax.add_collection(c, autolim=False)


def herders(ax, P, size=170, z=5):
    return ax.scatter(*np.atleast_2d(P).T, s=size, marker="^", c=RED, edgecolors=PALE, linewidths=1.2, zorder=z)


def disc(ax, x, y, r, z=1, **k):
    return ax.add_patch(plt.Circle((x, y), r, **{**dict(fc=PALE, lw=0, zorder=z), **k}))


def ring(ax, x, y, r, color=RED, lw=2.2, z=2):
    """A sensing range: a circle of dots, as the birds are dots from far away."""
    n = int(2 * np.pi * r / .11)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ax.scatter(x + r * np.cos(t), y + r * np.sin(t), s=lw ** 2 * 1.6, c=color, lw=0, zorder=z)


def place(x, y, k):
    """World metres -> slide inches: the goal centre at (x, y), k inches per metre."""
    return lambda P: np.asarray(P, float) * [k, -k] + [x, y]


class Video:
    """Full-slide video: a fixed background, only the moving artists are redrawn."""

    def __init__(self, name, fig, fps=25):
        fig.set_dpi(144)
        self.fig, self.name = fig, name
        self.art = []
        fig.canvas.draw()
        self.w, self.h = fig.canvas.get_width_height()
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{self.w}x{self.h}",
                                   "-r", str(fps), "-i", "-", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium",
                                   os.path.join(FIG, name + ".mp4")], stdin=subprocess.PIPE)

    def fixed(self, *moving):
        self.art = moving
        for a in moving:
            a.set_visible(False)
        self.fig.canvas.draw()
        self.bg = self.fig.canvas.copy_from_bbox(self.fig.bbox)
        for a in moving:
            a.set_visible(True)

    def frame(self, times=1):
        self.fig.canvas.restore_region(self.bg)
        for a in self.art:
            self.fig.draw_artist(a)
        f = np.asarray(self.fig.canvas.buffer_rgba())[..., :3]
        for _ in range(times):
            self.p.stdin.write(f.tobytes())
        self.last = f.copy()

    def poster(self):
        Image.fromarray(self.last).save(os.path.join(FIG, self.name + "_poster.png"))

    def close(self):
        self.p.stdin.close()
        self.p.wait()
        plt.close(self.fig)
