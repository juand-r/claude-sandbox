"""Things that stand in one place only, the ones of pipeline/places_own.json.  Drawn by hand after photographs that were only looked at (docs/STREET.md, "Places of their own"): no face, no certificate and no picture of
the real walls is in them, the pictures in the frames are invented ones like everywhere."""
import math

import numpy as np
from PIL import Image, ImageDraw

import prints as P
from backs import HERE as BACK
from glass import F, done, sheet
from lamps import HERE as LAMP
from middles import HERE as MIDDLE, someone
from parts import BLACK, ball, cloth, frame, plate, soft, square_table, tumbler
from thing import flat, thing

RED_CHEQUER = dict(pattern="chequer", size=(0.06, 0.06), colour2="#a9283a")
WOOD, SEAT, DARK_LEG = "#a8713c", "#d3bf98", "#2a1f1a"


# ---- Kádár étkezde, Klauzál tér 9 ----
def kadar_chair(k, x, y, yaw, seat=SEAT):
    """A light wooden chair with a padded seat and two boards as its back."""
    with k.at(x, y, 0, yaw=yaw):
        with k.ink(seat, rough=0.35):
            soft(k, 0.41, 0.4, 0.06, 0, 0, 0.42, 0.25)
        with k.ink(WOOD, rough=0.4):
            for s in (-1, 1):
                k.box(0.035, 0.035, 0.42, s * 0.18, -0.17), k.beam((s * 0.18, 0.18, 0), (s * 0.18, 0.21, 0.9), 0.034, 0.03)
                k.box(0.02, 0.33, 0.025, s * 0.18, 0, 0.2)
            k.box(0.4, 0.36, 0.045, 0, 0, 0.385, bottom=True)
            for z, h in ((0.8, 0.09), (0.63, 0.045)):
                k.box(0.36, 0.02, h, 0, 0.205, z, bottom=True)


def kadar_top(k):
    """Table on dark legs with a red and white cloth under clear plastic, water glasses, salt and pepper, a menu."""
    square_table(k, 0.8, 0.76, top=WOOD, legs=DARK_LEG)
    cloth(k, 0.82, 0.78, 0.748, 0.27, ink="#efe9e2", more=RED_CHEQUER)
    for x, y in ((0.02, 0.16), (0.11, 0.2), (-0.1, 0.2)):
        tumbler(k, x, y, 0.753, 0.11)
    for x, c in ((-0.02, "#e9e6de"), (0.05, "#6b5a48")):
        with k.ink(c, rough=0.2):
            k.lathe([(0.018, 0), (0.02, 0.05), (0.012, 0.07), (0, 0.075)], 10, x, 0.08, 0.753)
    with k.ink("#e8e4da", rough=0.25), k.at(0.2, 0.14, 0.755, pitch=-20):
        k.box(0.15, 0.012, 0.21)


@thing("table_kadar", 95, **MIDDLE)
def table_kadar(k):
    kadar_top(k)
    for s in (-1, 1):
        plate(k, s * 0.24, -0.08, 0.753, 0.12)
    kadar_chair(k, -0.62, 0.02, 90), kadar_chair(k, 0.62, -0.02, -90, "#4a3a34"), kadar_chair(k, 0.06, 0.62, 4)


@thing("guests_kadar", 95, open_only=True, **MIDDLE)
def guests_kadar(k):
    """Two guests of the library of people at such a table."""
    kadar_top(k)
    for s in (-1, 1):
        plate(k, s * 0.24, -0.06, 0.753, 0.13)
        with k.ink("#a8401c", rough=0.15):
            k.lathe([(0.095, 0.0135), (0, 0.0137)], 18, s * 0.24, -0.06, 0.753)
    kadar_chair(k, -0.66, 0.0, 90), kadar_chair(k, 0.66, 0.02, -90, "#4a3a34")
    someone(k, "woman", ["head_bob", "top_shirt", "bottom_skirt"], "#8a5a4a", "#2f3340", "#5b3a22", "sit_cup", 0.3, x=-0.6, y=0.0, yaw=86)
    someone(k, "man", ["head_parted", "top_jumper", "bottom_straight"], "#3d4a5a", "#3a3a3e", "#3a2517", "sit_cup", 0.0, x=0.6, y=0.02, yaw=-86)


@thing("lamp_iron", 105, **LAMP)
def lamp_iron(k):
    """A chandelier of black wrought iron: a ring, eight arms with candle bulbs, thin bars that meet above."""
    ring = np.linspace(0, 2 * math.pi, 33)
    with k.ink(BLACK, rough=0.5):
        k.tube(np.column_stack([0.26 * np.cos(ring), 0.26 * np.sin(ring), np.full(33, 0.12)]), 0.011, 6), k.lathe([(0, 0.0), (0.03, 0.03), (0.012, 0.07), (0, 0.08)], 10)
        k.tube([(0, 0, 0.55), (0, 0, 0.9)], 0.008, 5)
    for i in range(8):
        a = i * math.pi / 4 + 0.2
        c, s = math.cos(a), math.sin(a)
        with k.ink(BLACK, rough=0.5):
            k.tube([(0, 0, 0.05), (0.13 * c, 0.13 * s, 0.03), (0.26 * c, 0.26 * s, 0.1), (0.36 * c, 0.36 * s, 0.1), (0.38 * c, 0.38 * s, 0.17)], 0.009, 5)
            if i % 2 == 0:
                k.tube([(0.26 * c, 0.26 * s, 0.12), (0.12 * c, 0.12 * s, 0.32), (0, 0, 0.55)], 0.006, 5)
            k.lathe([(0.03, 0.17), (0.034, 0.18), (0, 0.18)], 10, 0.38 * c, 0.38 * s)
        with k.ink("#e9dfc8", rough=0.5):
            k.lathe([(0.011, 0.18), (0.011, 0.24), (0, 0.24)], 8, 0.38 * c, 0.38 * s)
        with k.ink("#ffd79a", kind="light", bright=2.2):
            k.lathe([(0.01, 0.24), (0.019, 0.265), (0.012, 0.3), (0, 0.325)], 10, 0.38 * c, 0.38 * s)


@thing("lamp_cluster", 105, **LAMP)
def lamp_cluster(k):
    """Shades of yellow glass on cords of different length, close together: some like barrels, some like bells with a frilled edge."""
    for i, (x, y, z) in enumerate(((-0.33, 0.02, 0.2), (-0.24, -0.12, 0.05), (-0.13, 0.1, 0.36), (-0.08, -0.14, 0.12), (0.02, 0.05, 0.0), (0.07, -0.1, 0.27), (0.17, 0.08, 0.13), (0.26, -0.08, 0.34), (0.33, 0.06, 0.2))):
        with k.ink("#f2b94f", kind="light", bright=1.35):
            k.lathe([(0.062, 0.0), (0.085, 0.05), (0.085, 0.1), (0.04, 0.155)] if i % 3 else [(0.092, 0.0), (0.07, 0.03), (0.055, 0.09), (0.03, 0.15)], 14, x, y, z)
        with k.ink("#fff0c4", kind="light", bright=2.4):
            ball(k, 0.03, x, y, z + 0.03, 1.1, 8)
        with k.ink(BLACK, rough=0.4):
            k.lathe([(0.032, 0.15), (0.026, 0.19), (0, 0.195)], 10, x, y, z), k.tube([(x, y, z + 0.19), (x * 0.8, y * 0.8, 0.8)], 0.005, 4)


def small_pictures(k, places, seed):
    """Little frames side by side: [(x, z, w, h)], old photographs and paintings in turn."""
    rng = np.random.default_rng(seed)
    for i, (x, z, w, h) in enumerate(places):
        old = i % 3 != 1
        frame(k, w, h, x, -0.012, z, P.painting(int(w * 110), int(h * 110), int(rng.integers(90)), 4 if old and w <= h else 0), k.some("#8a5a30", "#1f1b18", "#a8843c", "#5b3820"), 0.028, "#eee8da" if old and i % 2 else None)


@thing("back_kadar", 84, seed=6, **BACK)
def back_kadar(k):
    """A wall full of small framed pictures, a large flag covered with signatures, an iron rack for coats."""
    small_pictures(k, [(-1.08, 1.98, 0.3, 0.24), (-0.74, 1.94, 0.26, 0.32), (-0.42, 2.0, 0.28, 0.22), (-1.1, 1.62, 0.24, 0.3), (-0.8, 1.6, 0.28, 0.24), (-0.46, 1.62, 0.3, 0.3), (-1.0, 1.36, 0.2, 0.2), (-0.72, 1.32, 0.22, 0.24), (-0.42, 1.34, 0.22, 0.22)], 3)
    im, d, w, h = P.canvas(96, 66, "#efece2")
    d.rectangle((0, 0, w, h * 0.31), fill="#b23a3e"), d.rectangle((0, h * 0.69, w, h), fill="#4f7d58")
    rng = np.random.default_rng(8)
    for _ in range(70):                                             # signatures that nobody can read
        x, y = rng.uniform(0.03, 0.9) * w, rng.uniform(0.05, 0.93) * h
        p = np.cumsum(np.column_stack([np.full(7, 0.011 * w), rng.uniform(-0.02, 0.02, 7) * h]), 0) + (x, y)
        d.line([tuple(q) for q in p], fill="#26262c", width=3)
    k.card(1.15, 0.78, 0.5, -0.02, 1.5, P.small(im), rough=0.9)
    with k.ink(BLACK, rough=0.5):
        for y in (-0.05, -0.12, -0.19):
            k.box(0.9, 0.012, 0.012, 0.45, y, 1.36)
        for x in (0.02, 0.88):
            k.tube([(x, -0.01, 1.2), (x, -0.12, 1.28), (x, -0.2, 1.38)], 0.01, 5)
        for i in range(6):
            k.tube([(0.1 + 0.14 * i, -0.02, 1.3), (0.1 + 0.14 * i, -0.09, 1.24), (0.1 + 0.14 * i, -0.1, 1.29)], 0.008, 5)


@thing("back_kadar_hall", 84, seed=9, **BACK)
def back_kadar_hall(k):
    """The wall of the other part: a larger street view, small frames around it, a wall lamp."""
    frame(k, 0.8, 0.56, -0.66, -0.012, 1.95, P.painting(88, 62, 5, 0), "#5b6b62", 0.02)
    small_pictures(k, [(-0.06, 2.1, 0.32, 0.26), (0.02, 1.78, 0.34, 0.28), (0.4, 1.92, 0.24, 0.24), (0.42, 1.62, 0.22, 0.24), (-0.94, 1.58, 0.24, 0.3), (-0.62, 1.6, 0.26, 0.3), (-0.06, 1.44, 0.24, 0.3), (-0.62, 1.3, 0.2, 0.24), (-0.92, 1.24, 0.26, 0.28), (0.4, 1.32, 0.2, 0.22)], 12)
    with k.ink("#c9a56a", rough=0.5):
        k.box(0.12, 0.05, 0.36, -0.32, -0.03, 1.42)
    with k.ink("#ffdf9e", kind="light", bright=1.6):
        k.box(0.09, 0.02, 0.26, -0.32, -0.075, 1.47)


def arched(im, text, x, y, w, h, rise, colour, weight):
    """Capitals in an arch: the middle one stands `rise` higher than the two at the ends, each leans with the curve.  w: width of the word, h: height of a capital, x, y: middle of its foot at the ends"""
    P.COUNT["words"] += 1                                            # a thing with letters is never mirrored
    f = P.font("serif", 100)
    f.set_variation_by_axes([weight])
    cap = f.getbbox("K")
    f = P.font("serif", 100 * h / (cap[3] - cap[1]))
    f.set_variation_by_axes([weight])
    widths = [f.getlength(c) for c in text]
    gap = (w - sum(widths)) / (len(text) - 1)
    at = -w / 2
    for c, wide in zip(text, widths):
        t = (at + wide / 2) / (w / 2)
        one = Image.new("RGBA", (int(wide * 2 + h), int(h * 3)), (*P.hexa(colour), 0))
        ImageDraw.Draw(one).text((one.width / 2, h * 2), c, font=f, fill=(*P.hexa(colour), 255), anchor="ms")
        one = one.rotate(-math.degrees(math.atan(2 * rise * t / (w / 2))), Image.BICUBIC, center=(one.width / 2, h * 2))
        im.alpha_composite(one, (int(x + at + wide / 2 - one.width / 2), int(y - rise * (1 - t * t) - h * 2)))
        at += wide + gap


def tulip(d, x, y, r, sx, sz, colour):
    """A small folk tulip that leans to the middle of the pane, with two leaves and a stem with buds towards the corner."""
    p = lambda a, b: (x + sx * r * a, y + sz * r * b)
    width = max(2, int(r * 0.09))
    d.line([p(-0.1, -0.1), p(-0.6, -0.5), p(-1.0, -0.7)], fill=colour, width=width), d.line([p(-0.3, -0.25), p(-0.5, -0.9)], fill=colour, width=width)
    for a, b, q in ((-0.52, -0.98, 0.1), (-1.05, -0.72, 0.1), (-0.8, -0.32, 0.09)):
        d.ellipse((*[v - r * q for v in p(a, b)], *[v + r * q for v in p(a, b)]), fill=colour)
    d.polygon([p(-0.15, -0.2), p(0.45, -0.35), p(1.0, 0.1), p(0.7, 0.2), p(0.85, 0.7), p(0.45, 0.6), p(0.1, 1.0), p(-0.3, 0.45)], fill=colour)
    d.ellipse((*[v - r * 0.2 for v in p(0.3, 0.25)], *[v + r * 0.2 for v in p(0.3, 0.25)]), fill=(0, 0, 0, 0)), d.ellipse((*[v - r * 0.1 for v in p(0.3, 0.25)], *[v + r * 0.1 for v in p(0.3, 0.25)]), fill=colour)


@flat("kadar_glass", 0.97, 0.61, 420)
def kadar_glass(w, h):
    """On the clear pane over the window: KÁDÁR in a shallow arch, ÉTKEZDE in wide spaced letters, ANNO 1957 smaller, a tulip in each corner.  Wine red as it looks in the light of the street; seen from the room it is darker."""
    im, d, a, b = sheet(w, h)
    ink = "#8a2434"
    for x, y, sx, sz in ((0.09, 0.14, 1, 1), (0.91, 0.14, -1, 1), (0.09, 0.86, 1, -1), (0.91, 0.86, -1, -1)):
        tulip(d, a * x, b * y, b * 0.075, sx, sz, ink)
    arched(im, "KÁDÁR", a * 0.5, b * 0.52, a * 0.68, b * 0.2, b * 0.055, ink, 800)
    arched(im, "ÉTKEZDE", a * 0.5, b * 0.71, a * 0.5, b * 0.072, 0.0, ink, 900)
    arched(im, "ANNO 1957", a * 0.5, b * 0.83, a * 0.36, b * 0.05, 0.0, ink, 600)
    return done(im)


@flat("kadar_menu", 0.25, 0.35, 200)
def kadar_menu(w, h):
    """The menu in a thin red frame that hangs in the broad window."""
    im, d, a, b = sheet(w, h, "#c02a30")
    t = 4 * F
    im.paste(Image.fromarray(P.menu(w - 8, h - 8)).resize((a - 2 * t, b - 2 * t)), (t, t))
    P.COUNT["words"] += 1                                            # a thing with letters is never mirrored
    return done(im)


@flat("kadar_door", 0.9, 1.4, 150)
def kadar_door(w, h):
    """The column of the door from 1.5 m on: small red ornaments that hang on a thread behind the glass of the door; in the light above it a round blue sticker, at the lower corner beside the post."""
    im, d, a, b = sheet(w, h)
    at = lambda x, z: (a * (0.5 + x / 0.9), b * (1 - (z - 1.5) / 1.4))                              # metres from the middle of the column and above the pavement
    r = b * 0.07 / 1.4
    x, y = at(0.18, 2.36)
    d.ellipse((x - r, y - r, x + r, y + r), fill="#2f8fc9"), d.ellipse((x - r * 0.86, y - r * 0.86, x + r * 0.86, y + r * 0.86), outline="#dcecf4", width=max(2, int(r * 0.08)))
    for z, wide in ((0.02, 0.9), (-0.02, 0.62)):                       # two lines of writing, too small to read
        d.line((x - r * wide * 0.6, y - z * b / 1.4, x + r * wide * 0.6, y - z * b / 1.4), fill="#eef4f7", width=max(2, int(r * 0.2)))
    x = at(0.12, 1.5)[0]
    d.line((x, at(0, 1.95)[1], x, at(0, 1.52)[1]), fill="#a3262b", width=max(2, int(b * 0.004 / 1.4)))
    for z in (1.86, 1.72, 1.58):
        y, s = at(0, z)[1], b * 0.045 / 1.4
        d.ellipse((x - s, y - s * 0.8, x, y + s * 0.3), fill="#c02a30"), d.ellipse((x, y - s * 0.8, x + s, y + s * 0.3), fill="#c02a30"), d.polygon([(x - s * 0.95, y), (x + s * 0.95, y), (x, y + s * 1.1)], fill="#c02a30")
    P.COUNT["words"] += 1                                            # never mirrored: the sticker is beside the post
    return done(im)


@thing("lobby_kadar", 95, distance=6.0, eye=1.6)
def lobby_kadar(k):
    """What stands behind the door: the inner side of a glazed lobby, white frame, lower panels of pine boards, bottles, tins and boxes on its top.  The picture is as wide as half of the room, the lobby lies behind the door."""
    x0, x1, top, white, pine = 0.02, 1.06, 2.2, "#e9e6df", "#a5622d"
    with k.ink(white, rough=0.4):
        for x in (x0, 0.52, x1):
            k.box(0.07, 0.07, top, x, 0, 0)
        k.box(x1 - x0 + 0.14, 0.5, 0.09, (x0 + x1) / 2, 0.2, top, bottom=True)
        for z in (0.04, 0.8, 2.08):
            k.box(x1 - x0, 0.05, 0.09, (x0 + x1) / 2, 0, z, bottom=True)
    with k.ink(pine, rough=0.6):
        for i in range(10):                                         # upright boards with joints
            k.box((x1 - x0) / 10 - 0.008, 0.02, 0.68, x0 + (i + 0.5) * (x1 - x0) / 10, 0.01, 0.12)
    with k.ink("#3b3734", rough=0.5):
        k.box(0.17, 0.14, 0.25, 0.7, 0.1, top + 0.09)
    for x, ink in ((0.14, "#5f6b3c"), (0.86, "#8a7a4a")):               # two tins
        with k.ink(ink, rough=0.4):
            k.lathe([(0, 0), (0.06, 0), (0.06, 0.24), (0, 0.25)], 14, x, 0.1, top + 0.09)
    with k.ink("#2f6b45", rough=0.15):
        for x in (0.32, 0.43):
            k.lathe([(0, 0), (0.035, 0), (0.035, 0.14), (0.013, 0.2), (0.013, 0.27), (0, 0.27)], 12, x, 0.06, top + 0.09)
        k.box(0.02, 0.02, 0.02, -1.12, 0, 0)                         # a door stop: the other end of the picture, so that its middle stays where it is
    P.COUNT["words"] += 1                                            # never mirrored: the lobby is behind the door
