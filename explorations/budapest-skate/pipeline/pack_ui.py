"""Files of the interface: two fonts, pencil lines, washes, paper and the painted title.

    python pack_ui.py            writes web/data/ui/ and puts the title between its markers in web/index.html
    DATA_DIR=... python pack_ui.py --files     writes to another folder (as in tools/serve.mjs), and only the files

Everything is computed here except the fonts, which are cut from two fonts under the SIL Open Font License (docs/sources/ui.md).
The pictures hold only transparency: the style sheet uses them as masks and gives them their colour, so one wash serves for
blue and red, and a page with higher contrast can use black.
"""
import os
import re
import sys
import urllib.request
from pathlib import Path

import cv2
import numpy as np
from fontTools import subset
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from PIL import Image

from common import BUILD, DATA, REPO, USER_AGENT

OUT = Path(os.environ.get("DATA_DIR", DATA)) / "ui"
CACHE = BUILD / "ui_cache"
OFL = "https://raw.githubusercontent.com/google/fonts/main/ofl/"
FONTS = {  # file -> (address, name of the font in the game, letters that must be composed)
    "sign": ("voltaire/Voltaire-Regular.ttf", "Pamacs Sign", ""),
    "hand": ("kleeone/KleeOne-SemiBold.ttf", "Pamacs Hand", "őűŐŰ"),
}
# Western Europe, every Hungarian letter, the letters of our neighbours for names in the credits, and typographic signs.
LETTERS = "".join(map(chr, [*range(0x20, 0x7F), *range(0xA0, 0x100)])) + "őűŐŰčćďěľńňřšťžźżąęłśšČŠŽŁŚ" + "–—‘’“”„…•‹›−×"

INK = "#262a32"


# ---- fonts ----
def fetch(path):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / path.replace("/", "_")
    if not f.exists():
        req = urllib.request.Request(OFL + path, headers={"User-Agent": USER_AGENT})
        f.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    return f


def compose(font, letters):
    """Letters with a double acute from the base letter and the combining accent of the same font."""
    glyphs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    accent, single = cmap[0x30B], cmap[0x301]
    box = lambda n: font["glyf"][n]
    for ch in letters:
        base, acute = {"ő": "oó", "ű": "uú", "Ő": "OÓ", "Ű": "UÚ"}[ch]
        b, a, d, s = box(cmap[ord(base)]), box(cmap[ord(acute)]), box(accent), box(single)
        pen = TTGlyphPen(None)
        for name, dx, dy in ((cmap[ord(base)], 0, 0), (accent, (b.xMin + b.xMax) / 2 - (d.xMin + d.xMax) / 2, a.yMax - s.yMax)):
            rec = DecomposingRecordingPen(glyphs)
            glyphs[name].draw(rec)
            rec.replay(TransformPen(pen, (1, 0, 0, 1, round(dx), round(dy))))
        new = f"uni{ord(ch):04X}"
        font.setGlyphOrder(font.getGlyphOrder() + [new])
        font["glyf"][new] = pen.glyph()
        hmtx[new] = hmtx[cmap[ord(base)]]
        for t in font["cmap"].tables:
            if t.isUnicode():
                t.cmap[ord(ch)] = new


def make_font(name):
    path, family, composed = FONTS[name]
    font = TTFont(fetch(path))
    for t in ("vhea", "vmtx", "VORG", "BASE"):  # for text that runs downwards; the composed letters have no such measures
        if t in font:
            del font[t]
    missing = [c for c in LETTERS if ord(c) not in font.getBestCmap() and c not in composed]
    if any(c in "áéíóöőúüűÁÉÍÓÖŐÚÜŰ×–…" for c in missing):
        raise ValueError(f"{path} lacks {missing}")
    compose(font, composed)
    opt = subset.Options(layout_features=["kern", "liga", "tnum", "lnum", "mark", "mkmk", "ccmp"], hinting=False, name_IDs=[0, 1, 2, 4, 5, 6, 13, 14], notdef_outline=True)
    s = subset.Subsetter(opt)
    s.populate(text=LETTERS)
    s.subset(font)
    # A changed font must not carry the name of the original, but it keeps its copyright and its licence.
    for n in font["name"].names:
        if n.nameID in (1, 4):
            n.string = family
        if n.nameID == 6:
            n.string = family.replace(" ", "")
        if n.nameID == 5:
            n.string = f"Cut from {path.split('/')[1]} for the game Pamacs"
    font.flavor = "woff2"
    out = OUT / f"{name}.woff2"
    font.save(out)
    print(f"{out.name}: {out.stat().st_size} bytes, without {''.join(missing) or 'nothing'}")
    (OUT / f"{name}-licence.txt").write_bytes(fetch(path.split("/")[0] + "/OFL.txt").read_bytes())  # the licence asks to stay beside the font


# ---- graphite and water ----
rng = np.random.default_rng(1896)


def tile_noise(n, low, high):
    """Even noise that repeats at the edges, with details between `low` and `high` waves per picture; values 0..1, evenly spread."""
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n))
    band = np.exp(-((f / high) ** 4)) * (1 - np.exp(-((f / low) ** 4)))
    v = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * band).real
    rank = np.empty(n * n)
    rank[np.argsort(v, axis=None)] = np.linspace(0, 1, n * n)
    return rank.reshape(n, n).astype(np.float32)


GRAIN = tile_noise(1024, 60, 330)  # tooth of the paper
CLOUD = tile_noise(1024, 3, 26)  # slow changes of pressure and water


def patch(noise, h, w):
    return np.tile(noise, (h // 1024 + 1, w // 1024 + 1))[:h, :w]


def wander(n, amount, scale=60):
    """A line of n points that leaves its way by about `amount`."""
    k = np.cumsum(rng.normal(size=n // scale + 6))
    k -= np.linspace(k[0], k[-1], len(k))
    x = np.linspace(1, len(k) - 2.001, n)
    i = x.astype(int)
    f = (x - i) ** 2 * (3 - 2 * (x - i))
    return (k[i] * (1 - f) + k[i + 1] * f) * amount


def graphite(h, w, lines, grain=1.0):
    """Lines (points, width, pressure) drawn with a pencil on rough paper: transparency 0..1."""
    s, out = 4, np.zeros((h, w), np.float32)
    for pts, width, pressure in lines:
        m = np.zeros((h * s, w * s), np.uint8)
        cv2.polylines(m, [np.round(np.asarray(pts) * s * 16).astype(np.int32)], False, 255, max(1, round(width * s)), cv2.LINE_AA, 4)
        out = np.maximum(out, cv2.resize(m, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255 * pressure)
    tooth = 1 - grain * np.clip(0.78 - patch(GRAIN, h, w), 0, 1) * (1.15 - out)
    return np.clip(out * tooth * (0.9 + 0.25 * patch(CLOUD, h, w)), 0, 1)


def save(name, alpha, quality=80):
    a = (np.clip(alpha, 0, 1) * 255).round().astype(np.uint8)
    rgba = np.dstack([np.zeros_like(a)] * 3 + [a])
    out = OUT / f"{name}.webp"
    Image.fromarray(rgba, "RGBA").save(out, "WEBP", quality=1, alpha_quality=quality, method=6, exact=False)
    print(f"{out.name}: {alpha.shape[1]} x {alpha.shape[0]}, {out.stat().st_size} bytes")


def frame():
    """Border of a sheet, for border-image with slices of 40: ruled lines that cross at the corners, as a draughtsman leaves them."""
    n, m, lines = 320, 20, []
    for k in range(4):
        for off, wide, press, over in ((0, 2.0, 0.85, 14), (1.6, 1.3, 0.45, 7)):
            t = np.linspace(m - over, n - m + over, 200)
            y = np.full(200, m + off) + wander(200, 0.35)
            p = np.c_[t, y]
            for _ in range(k):
                p = np.c_[n - p[:, 1], p[:, 0]]
            lines.append((p, wide, press))
    save("frame", graphite(n, n, lines))


def rule():
    """One ruled line, repeated along x."""
    x = np.linspace(-20, 1044, 400)
    y = 8 + 0.5 * np.sin(x / 1024 * 2 * np.pi * 3) + 0.4 * np.sin(x / 1024 * 2 * np.pi * 7 + 1)
    save("rule", graphite(16, 1024, [(np.c_[x, y], 1.5, 0.62), (np.c_[x, y + 0.8], 0.8, 0.3)]))


def loop():
    """The loose ring that marks a choice, stretched to its size."""
    w, h, lines = 480, 160, []
    t = np.linspace(-0.62 * np.pi, 1.62 * np.pi, 500)
    r = np.linspace(1.0, 0.93, 500) + wander(500, 0.006)
    lines.append((np.c_[w / 2 + np.sign(np.cos(t)) * np.abs(np.cos(t)) ** 0.72 * (w / 2 - 14) * r, h / 2 + np.sign(np.sin(t)) * np.abs(np.sin(t)) ** 0.82 * (h / 2 - 12) * r - np.linspace(4, -4, 500)], 3.4, 0.95))
    save("loop", graphite(h, w, lines, 0.8))


def hatch():
    """Parallel strokes that repeat in both directions."""
    n, lines = 128, []
    for k in range(-1, 9):
        for i in (-1, 0, 1):
            t = np.linspace(-0.1, 1.1, 60)
            lines.append((np.c_[(k + i * 8 + t * 8) * 16, n - t * n], 1.7, 0.55 + 0.25 * ((k * 5) % 3) / 2))
    save("hatch", graphite(n, n, lines, 0.9))


def wet(shape, rim=7.0, ragged=9.0):
    """Turns a shape (distance to its edge, positive inside, pixels) into a wash: ragged edge, dark rim, grains in the paper."""
    h, w = shape.shape
    d = shape + (patch(CLOUD, h, w) - 0.5) * ragged + (patch(GRAIN, h, w) - 0.5) * 2.2
    body = np.clip(d / 1.6, 0, 1)
    edge = np.exp(-np.clip(d, 0, None) / rim)
    pool = cv2.GaussianBlur(patch(CLOUD[::-1], h, w), (0, 0), 9)
    return body * np.clip(0.60 + 0.30 * edge + 0.28 * (pool - 0.5) + 0.10 * (patch(GRAIN, h, w) - 0.5), 0, 1)


def wash():
    """A broad stroke of water and colour behind a line of text."""
    h, w = 150, 640
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    top = 24 + 10 * np.sin(x / w * 5.1 + 0.6) + 6 * np.sin(x / w * 13)
    low = h - 22 + 7 * np.sin(x / w * 4.2 + 2.0) + 5 * np.sin(x / w * 11 + 1)
    ends = np.minimum(x - 16 - 10 * np.sin(y / 17), w - 20 - x - 12 * np.sin(y / 13 + 1))
    streak = (cv2.GaussianBlur(np.repeat(rng.random((h, 1), np.float32), w, 1), (0, 0), 1.4) - 0.5) * 34 * np.clip((x - w * 0.72) / (w * 0.28), 0, 1) ** 2
    save("wash", wet(np.minimum(np.minimum(y - top, low - y), ends) + streak), 40)


def blob():
    n = 128
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) - n / 2 + 0.5
    a = np.arctan2(y, x)
    save("blob", wet(n / 2 - 12 + 3.2 * np.sin(2 * a + 0.7) + 2.2 * np.sin(3 * a + 2) - np.hypot(x, y), 8.0, 6.0))


def paper():
    n = 320
    tooth, soft = tile_noise(n, 22, 120) - 0.5, tile_noise(n, 2, 9) - 0.5
    fibres = np.zeros((n * 3, n * 3), np.uint8)
    for _ in range(46):
        p, a, L = rng.random(2) * n + n, rng.random() * 6.28, 8 + rng.random() * 22
        t = np.linspace(0, 1, 12)
        c = np.c_[p[0] + np.cos(a + t * 0.9) * L * t, p[1] + np.sin(a + t * 0.9) * L * t]
        for i in (-n, 0, n):
            for j in (-n, 0, n):
                cv2.polylines(fibres, [np.round((c + [i, j]) * 16).astype(np.int32)], False, 255, 1, cv2.LINE_AA, 4)
    f = cv2.GaussianBlur(fibres, (0, 0), 0.6)[n:2 * n, n:2 * n].astype(np.float32) / 255
    v = 4.6 * tooth + 2.4 * soft - 4.2 * f
    rgb = np.clip(np.array([242.0, 239.0, 233.0]) + v[..., None] * np.array([1.0, 1.0, 1.06]), 0, 255).round().astype(np.uint8)
    out = OUT / "paper.webp"
    Image.fromarray(rgb).save(out, "WEBP", quality=93, method=6)          # below 90 the grain disappears
    print(f"{out.name}: {n} x {n}, {out.stat().st_size} bytes, mean {np.asarray(Image.open(out)).reshape(-1, 3).mean(0).round(1)}")


# ---- the title ----
# "Pamacs" written with a brush of eight cords.  Each stroke is a row of cubic curves; letters are 100 units high, the line they
# stand on is y = 0, and y points down.  The brush is lifted between letters where a joining stroke would spoil the next one.
CORDS = 8
COLOURS = ["#26313a", "#1f4a63", "#2d3c46", "#2b6480", "#1f4a63", "#a63a24", "#26313a", "#1b3d52"]
SLANT = 0.13


def letters():
    def moved(o, *curves):
        return [[(x + o, y) for x, y in c] for c in curves]

    def a(o):
        return moved(o, [(84, -82), (76, -102), (54, -106), (40, -100)], [(40, -100), (12, -88), (0, -56), (4, -34)], [(4, -34), (8, -6), (28, 3), (44, -3)],
                     [(44, -3), (68, -12), (84, -54), (92, -100)], [(92, -100), (86, -64), (82, -38), (86, -18)], [(86, -18), (92, 6), (118, 0), (138, -28)])

    def m(o):
        return moved(o, [(0, -28), (12, -52), (22, -78), (26, -101)], [(26, -101), (24, -66), (20, -32), (16, 2)], [(16, 2), (24, -50), (44, -103), (70, -102)],
                     [(70, -102), (96, -100), (82, -52), (76, 2)], [(76, 2), (84, -50), (104, -103), (130, -102)], [(130, -102), (156, -100), (140, -54), (138, -22)],
                     [(138, -22), (138, 6), (164, 2), (186, -28)])

    stem = moved(0, [(66, -196), (60, -130), (50, -60), (34, 4)])
    bowl = moved(0, [(-22, -128), (-20, -186), (44, -222), (98, -212)], [(98, -212), (170, -198), (160, -92), (60, -88)])
    c = moved(580, [(78, -80), (70, -104), (48, -107), (36, -100)], [(36, -100), (10, -86), (0, -56), (4, -34)], [(4, -34), (8, -6), (28, 4), (48, -2)],
              [(48, -2), (66, -8), (78, -20), (88, -34)])
    s = moved(680, [(76, -84), (68, -106), (40, -110), (26, -98)], [(26, -98), (2, -76), (30, -62), (48, -52)], [(48, -52), (84, -32), (60, 2), (28, 2)],
              [(28, 2), (12, 2), (2, -6), (-4, -18)])
    under = moved(758, [(6, 48), (-160, 26), (-330, 32), (-470, 48)], [(-470, 48), (-560, 58), (-640, 64), (-690, 54)])
    return [(stem, 1.12), (bowl, 1.12), (a(140) + m(278), 1.0), (a(452), 1.0), (c, 1.0), (s, 1.0), (under, 0.5)]


def walk(curves, step=2.0):
    """Points at equal distances along a stroke."""
    pts = []
    for b in np.array(curves, float):
        t = np.linspace(0, 1, 80, endpoint=False)[:, None]
        pts.append((1 - t) ** 3 * b[0] + 3 * (1 - t) ** 2 * t * b[1] + 3 * (1 - t) * t * t * b[2] + t ** 3 * b[3])
    p = np.vstack([*pts, curves[-1][3]])
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    q = np.arange(0, d[-1], step)
    return np.c_[np.interp(q, d, p[:, 0]), np.interp(q, d, p[:, 1])], q, d[-1]


def cords(curves, width, r):
    p, u, length = walk(curves)
    t = np.gradient(p, axis=0)
    side = np.c_[-t[:, 1], t[:, 0]] / np.hypot(*t.T)[:, None]
    for i in range(1, len(side)):  # where the brush turns back its cords stay on their side
        if side[i] @ side[i - 1] < 0:
            side[i:] *= -1
    k = np.hanning(19)[1:-1]
    side = np.stack([np.convolve(np.pad(side[:, i], 8, "edge"), k / k.sum(), "valid") for i in (0, 1)], 1)
    side /= np.maximum(np.hypot(*side.T), 0.4)[:, None]
    soft = lambda scale: np.interp(u, np.arange(0, length + 2 * scale, scale), r.normal(size=len(np.arange(0, length + 2 * scale, scale))))
    press = (0.55 + 0.45 * np.sin(np.clip(u / 34, 0, 1) * np.pi / 2)) * (0.72 + 0.28 * np.clip((length - u) / 40, 0, 1)) * (1 + 0.06 * soft(72))
    splay = 1 + 0.55 * np.clip(1 - (length - u) / 26, 0, 1) ** 2 + 0.30 * np.clip(1 - u / 18, 0, 1) ** 2
    for c in range(CORDS):
        q = p + side * (((c + 0.5) / CORDS - 0.5) * width * press * splay + soft(52) * width / CORDS * 0.28)[:, None]
        yield c, q[int(max(0, r.normal(3, 3))): len(q) - int(abs(r.normal(0, 6)))], width / CORDS * (1.04 + 0.24 * r.random())


def curve(q, step=16):
    """Smooth path through every eighth point, whole numbers, relative."""
    k = max(3, round(len(q) * 2 / step))
    v = q[np.linspace(0, len(q) - 1, k).round().astype(int)].copy()
    v[:, 0] -= v[:, 1] * SLANT
    d = np.gradient(v, axis=0) / 3
    out, last = f"M{v[0, 0]:.0f} {v[0, 1]:.0f}", np.round(v[0])
    for i in range(1, k):
        end = np.round(v[i])
        out += "c" + " ".join(f"{round(n)}" for z in (v[i - 1] + d[i - 1], v[i] - d[i], end) for n in z - last)
        last = end
    return out.replace(" -", "-")


def title():
    """<g> for each stroke; its paint begins when the title is painted to the share --a and ends at --b (see .word in index.html)."""
    r, strokes = np.random.default_rng(7), letters()
    length = np.array([walk(c)[2] + 40 for c, _ in strokes])
    at = np.r_[0, np.cumsum(length)] / length.sum()
    groups = []
    for i, (curves, k) in enumerate(strokes):
        lines = [(c, curve(q), w) for c, q, w in cords(curves, 26 * k, r)]
        paths = "".join(f'<path class="c{c}" pathLength="1" style="--w:{w:.1f}px" d="{d}"/>' for c, d, w in (lines[j] for j in r.permutation(CORDS)))
        groups.append(f'<g style="--a:{at[i]:.3f};--b:{at[i + 1]:.3f}">{paths}</g>')
    return "\n".join(groups)


def put(text, name, body):
    """Replaces what stands between <!-- name --> and <!-- /name -->."""
    new, n = re.subn(rf"(<!-- {name} -->).*?(<!-- /{name} -->)", lambda m: f"{m[1]}\n{body}\n{m[2]}", text, flags=re.S)
    if n != 1:
        raise ValueError(f"index.html must hold the marker {name} once, found {n}")
    return new


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in FONTS:
        make_font(f)
    for f in (frame, rule, loop, hatch, wash, blob, paper):
        f()
    if "--files" not in sys.argv:
        page = REPO / "web" / "index.html"
        page.write_text(put(page.read_text(), "title", title()))
        print("title:", len(title()), "bytes in index.html")
    print("all files:", sum(f.stat().st_size for f in OUT.iterdir() if f.is_file()), "bytes")
