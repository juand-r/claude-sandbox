"""Flat pictures that hang, stand or stick in a room: menus, posters, paintings, screens, covers.  Drawn here with Pillow; every word and picture is invented."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import common

FONTS = common.RAW / "fonts" / "names"                             # free typefaces (SIL Open Font License, docs/sources/street.md), the ones of the shop signs
FACES = {"plain": "Archivo.ttf", "narrow": "Oswald.ttf", "serif": "PlayfairDisplay.ttf", "script": "Lobster.ttf", "heavy": "ArchivoBlack.ttf"}
COUNT = {"words": 0}                                               # how often words() wrote something: a thing with letters must not be mirrored (thing.py)
FINE = 4                                                           # everything is drawn this much larger and then made smaller


def font(face, size):
    return ImageFont.truetype(str(FONTS / FACES[face]), int(size))


def hexa(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def words(d, text, box, face, colour, align="mm"):
    """The text as large as the box (x0, y0, x1, y1) allows."""
    COUNT["words"] += 1
    x0, y0, x1, y1 = box
    size = 200
    l, t, r, b = d.textbbox((0, 0), text, font=font(face, size))
    k = min((x1 - x0) / max(r - l, 1), (y1 - y0) / max(b - t, 1))
    f = font(face, max(4, size * k))
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    x = {"m": (x0 + x1 - (r - l)) / 2, "l": x0, "r": x1 - (r - l)}[align[0]]
    d.text((x - l, (y0 + y1 - (b - t)) / 2 - t), text, font=f, fill=colour)


def lines(d, rng, x0, y0, x1, y1, step, colour, share=(0.4, 1.0), thick=0.45, price=False):
    """Rows of small print that nobody can read from the street."""
    y = y0
    while y + step * thick < y1:
        w = (x1 - x0) * rng.uniform(*share) * (0.8 if price else 1)
        d.rectangle((x0, y, x0 + w, y + step * thick), fill=colour)
        if price:
            d.rectangle((x1 - (x1 - x0) * 0.13, y, x1, y + step * thick), fill=colour)
        y += step


def canvas(w, h, colour):
    im = Image.new("RGB", (int(w * FINE), int(h * FINE)), colour)
    return im, ImageDraw.Draw(im), im.width, im.height


def small(im, soft=0.0):
    if soft:
        im = im.filter(ImageFilter.GaussianBlur(soft * FINE))
    return np.asarray(im.resize((im.width // FINE, im.height // FINE), Image.LANCZOS))


def menu(w=64, h=90, paper="#efe8d6", ink="#3b2a20", title="ÉTLAP", seed=1, face="serif"):
    im, d, W, H = canvas(w, h, paper)
    rng = np.random.default_rng(seed)
    words(d, title, (W * 0.18, H * 0.05, W * 0.82, H * 0.15), face, ink)
    y = 0.2
    while y < 0.9:
        words(d, rng.choice(["levesek", "főételek", "italok", "saláták"]), (W * 0.3, H * y, W * 0.7, H * (y + 0.035)), face, "#8a2f25")
        n = int(rng.integers(3, 6))
        lines(d, rng, W * 0.12, H * (y + 0.05), W * 0.88, H * min(0.93, y + 0.05 + n * 0.03), H * 0.03, ink, price=True)
        y += 0.08 + n * 0.03
    return small(im)


def board(w=110, h=70, title="NAPI MENÜ", seed=1, ground="#1c1f1d", ink="#e9e6da", face="script", rows=5):
    """A menu board: chalk on black, or print on colour."""
    im, d, W, H = canvas(w, h, ground)
    rng = np.random.default_rng(seed)
    words(d, title, (W * 0.1, H * 0.05, W * 0.9, H * 0.22), face, ink)
    lines(d, rng, W * 0.08, H * 0.32, W * 0.92, H * 0.94, H * 0.62 / rows, ink, (0.45, 0.75), 0.34, True)
    return small(im)


def poster(w=60, h=86, seed=1, kind=0):
    """A poster: 0 round shape and title, 1 stripes, 2 a landscape, 3 a face in two colours, 4 blocks."""
    rng = np.random.default_rng(seed)
    pal = [["#d9442f", "#f3e3c3", "#1f3346"], ["#f0b429", "#20262b", "#e8e4da"], ["#2f6f73", "#f4e8d0", "#d8572a"], ["#1d2a44", "#e6c36a", "#e9e4d8"], ["#7a2742", "#f2d8c9", "#2b1a20"], ["#e9e4da", "#26282b", "#c8352b"]][int(rng.integers(6))]
    im, d, W, H = canvas(w, h, pal[0])
    if kind == 0:
        r = W * rng.uniform(0.28, 0.4)
        x, y = W * rng.uniform(0.4, 0.6), H * 0.4
        d.ellipse((x - r, y - r, x + r, y + r), fill=pal[1]), d.ellipse((x - r * 0.45, y - r * 0.7, x + r * 0.75, y + r * 0.5), fill=pal[2])
    elif kind == 1:
        for i in range(7):
            d.polygon([(0, H * (0.12 * i)), (W, H * (0.12 * i - 0.12)), (W, H * (0.12 * i - 0.06)), (0, H * (0.12 * i + 0.06))], fill=pal[1 + i % 2])
    elif kind == 2:
        d.rectangle((0, H * 0.45, W, H * 0.7), fill=pal[2]), d.ellipse((W * 0.6, H * 0.12, W * 0.85, H * 0.29), fill=pal[1])
        d.polygon([(0, H * 0.5), (W * 0.3, H * 0.25), (W * 0.55, H * 0.5), (W * 0.75, H * 0.34), (W, H * 0.5)], fill=pal[2])
    elif kind == 3:
        d.ellipse((W * 0.27, H * 0.13, W * 0.75, H * 0.55), fill=pal[1]), d.pieslice((W * 0.2, H * 0.08, W * 0.8, H * 0.48), 170, 350, fill=pal[2]), d.rectangle((W * 0.2, H * 0.56, W * 0.82, H * 0.68), fill=pal[2])
        d.ellipse((W * 0.38, H * 0.3, W * 0.45, H * 0.33), fill=pal[2]), d.ellipse((W * 0.57, H * 0.3, W * 0.64, H * 0.33), fill=pal[2])
    else:
        for i in range(9):
            d.rectangle((W * (i % 3) / 3, H * (i // 3) * 0.23, W * (i % 3 + 1) / 3, H * (i // 3 + 1) * 0.23), fill=pal[int(rng.integers(3))])
    d.rectangle((0, H * 0.72, W, H), fill=pal[1])
    words(d, str(rng.choice(["KONCERT", "KIÁLLÍTÁS", "TÁRLAT", "SZÍNHÁZ", "FESZTIVÁL", "VÁSÁR"])), (W * 0.08, H * 0.75, W * 0.92, H * 0.85), "heavy", pal[2])
    lines(d, rng, W * 0.08, H * 0.88, W * 0.92, H * 0.97, H * 0.032, pal[2], (0.5, 0.95))
    return small(im)


def painting(w=80, h=60, seed=1, kind=0):
    """0 landscape, 1 still life, 2 portrait, 3 abstract, 4 an old photograph."""
    rng = np.random.default_rng(seed)
    im, d, W, H = canvas(w, h, "#c9b892")
    if kind == 0:
        sky = [hexa(c) for c in ("#8fa9b8", "#d9c9a3", "#a9b7a2")][int(rng.integers(3))]
        d.rectangle((0, 0, W, H * 0.5), fill=sky)
        for i, c in enumerate(("#7d8f8b", "#5c6f4d", "#3f5234", "#6d5a35")):
            y = H * (0.42 + 0.14 * i)
            d.polygon([(0, H), (0, y + rng.uniform(-6, 6) * FINE), *[(W * t, y + rng.uniform(-7, 7) * FINE) for t in (0.2, 0.4, 0.6, 0.8)], (W, y), (W, H)], fill=c)
    elif kind == 1:
        d.rectangle((0, 0, W, H), fill="#3b2c22"), d.rectangle((0, H * 0.7, W, H), fill="#7c5a38")
        for x, c in ((0.3, "#b03a2a"), (0.42, "#d49a32"), (0.55, "#7f8f3a"), (0.65, "#b5532d")):
            d.ellipse((W * x - H * 0.12, H * 0.55, W * x + H * 0.12, H * 0.79), fill=c)
        d.rectangle((W * 0.75, H * 0.2, W * 0.86, H * 0.76), fill="#5d7a86")
    elif kind in (2, 4):
        g = kind == 4
        d.rectangle((0, 0, W, H), fill="#8d8a84" if g else "#4a3a2c")
        x = W * rng.uniform(0.42, 0.58)
        d.ellipse((x - H * 0.42, H * 0.62, x + H * 0.42, H * 1.5), fill="#2b2a2a" if g else "#5b2723"), d.ellipse((x - H * 0.17, H * 0.2, x + H * 0.17, H * 0.66), fill="#d2cec6" if g else "#d9ab86")
        d.pieslice((x - H * 0.2, H * 0.13, x + H * 0.2, H * 0.58), 175, 365, fill="#3a3836" if g else "#2c1c12")
    else:
        for i in range(14):
            a, b = rng.uniform(0, W), rng.uniform(0, H)
            r = rng.uniform(0.08, 0.35) * H
            d.ellipse((a - r, b - r * 0.7, a + r, b + r * 0.7), fill=CLOTH[int(rng.integers(len(CLOTH)))])
    return small(im, 0.7)


GLOWING = ["#e9edf2", "#5fa8d8", "#2f62b0", "#e8b34a", "#d9603a", "#4aa08a", "#1d2a4a", "#b8d3e6"]


def screen(w=80, h=46, seed=1, kind=0):
    """What a screen shows: 0 a landscape, 1 a table with text, 2 a match on a green field, 3 bright shapes."""
    rng = np.random.default_rng(seed)
    if kind == 1:
        im, d, W, H = canvas(w, h, "#e9eef2")
        d.rectangle((0, 0, W, H * 0.12), fill="#3566a0"), d.rectangle((0, H * 0.12, W * 0.2, H), fill="#cfd9e2")
        lines(d, rng, W * 0.25, H * 0.2, W * 0.95, H * 0.95, H * 0.08, "#5b6670", (0.3, 1.0))
    elif kind == 2:
        im, d, W, H = canvas(w, h, "#3f8f3f")
        for i in range(0, 10, 2):
            d.rectangle((W * i / 10, 0, W * (i + 1) / 10, H), fill="#4c9c49")
        d.line((W * 0.5, 0, W * 0.44, H), fill="#e8f0e4", width=FINE), d.ellipse((W * 0.36, H * 0.35, W * 0.6, H * 0.7), outline="#e8f0e4", width=FINE)
        for _ in range(12):
            x, y = rng.uniform(0.05, 0.95) * W, rng.uniform(0.15, 0.9) * H
            d.rectangle((x, y, x + 2 * FINE, y + 4 * FINE), fill=str(rng.choice(["#f2f2f2", "#c33229"])))
        d.rectangle((W * 0.04, H * 0.05, W * 0.3, H * 0.14), fill="#20262c")
    elif kind == 0:
        im, d, W, H = canvas(w, h, "#5f9fd4")
        d.ellipse((W * 0.7, H * 0.08, W * 0.85, H * 0.34), fill="#fff3c4")
        for i, c in enumerate(("#8fb3c9", "#4e8a72", "#2f6f45")):
            y = H * (0.45 + 0.16 * i)
            d.polygon([(0, H), (0, y), *[(W * t, y + rng.uniform(-6, 6) * FINE) for t in (0.2, 0.45, 0.7)], (W, y), (W, H)], fill=c)
    else:
        im, d, W, H = canvas(w, h, "#18203a")
        for _ in range(9):
            a, b, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0.1, 0.4) * H
            d.ellipse((a - r, b - r, a + r, b + r), fill=GLOWING[int(rng.integers(len(GLOWING)))])
    return small(im, 0.4)


CLOTH = ["#efe8d8", "#f2f1ec", "#1f2430", "#7a1f24", "#b8382c", "#24405f", "#3f6f8f", "#2f4a3a", "#7f8f5a", "#d9a441", "#e0c9a0", "#4a3327", "#8c8f91", "#c9785a", "#51324a"]          # colours of book covers and of what is printed on them


def cover(w=18, h=26, seed=1):
    """Cover of a book."""
    rng = np.random.default_rng(seed)
    a, b, c = (CLOTH[int(i)] for i in rng.choice(len(CLOTH), 3, replace=False))
    im, d, W, H = canvas(w, h, a)
    k = int(rng.integers(4))
    if k == 0:
        d.rectangle((W * 0.12, H * 0.4, W * 0.88, H * 0.9), fill=b)
    elif k == 1:
        d.ellipse((W * 0.2, H * 0.35, W * 0.8, H * 0.8), fill=b)
    elif k == 2:
        d.polygon([(0, H), (W * 0.5, H * 0.35), (W, H)], fill=b)
    d.rectangle((W * 0.12, H * 0.1, W * rng.uniform(0.6, 0.9), H * 0.18), fill=c), d.rectangle((W * 0.12, H * 0.22, W * rng.uniform(0.4, 0.8), H * 0.27), fill=c)
    return small(im)


def pack(w=12, h=16, seed=1):
    """Front of a box or a tin: a field, a round picture, a name."""
    rng = np.random.default_rng(seed)
    base = [(200, 40, 35), (235, 180, 40), (40, 90, 160), (50, 120, 60), (240, 236, 225), (225, 110, 40), (120, 45, 90), (70, 160, 190), (90, 55, 35), (238, 210, 120)]
    a, b, c = (base[int(i)] for i in rng.choice(len(base), 3, replace=False))
    im, d, W, H = canvas(w, h, a)
    d.rectangle((0, H * 0.12, W, H * 0.36), fill=c)
    d.ellipse((W * 0.2, H * 0.45, W * 0.8, H * 0.45 + W * 0.6), fill=b)
    d.rectangle((W * 0.12, H * 0.19, W * 0.8, H * 0.29), fill=a)
    return small(im)


def sign(text, w, h, ground="#c8231f", ink="#ffffff", face="heavy", frame=None):
    im, d, W, H = canvas(w, h, ground)
    if frame:
        d.rectangle((0, 0, W - 1, H - 1), outline=frame, width=int(2.5 * FINE))
    rows = text.split("\n")
    for i, t in enumerate(rows):
        words(d, t, (W * 0.08, H * (0.1 + 0.8 * i / len(rows)), W * 0.92, H * (0.06 + 0.8 * (i + 1) / len(rows))), face, ink)
    return small(im)
