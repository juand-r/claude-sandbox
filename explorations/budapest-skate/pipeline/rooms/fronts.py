"""What stands in the window itself, 0.3 to 0.6 m behind the glass, on the floor of the display (0.4 to 0.5 m above the pavement)."""
import math

import numpy as np

import prints as P
from parts import (BLACK, BRASS, CLOTHES, CREAM, STEEL, WHITE, WRAPS, ball, book, bottle, crate, cup, flowers, folded, frame, garment, heap, leaves, packet, pane, plate, pot_plant, soft, stock, vase)
from thing import person, thing

NEAR = dict(distance=4.2, eye=1.15)                                # seen from 3.7 m before the glass; the eye is that much above the floor of the display
FINE, USUAL = 150, 130                                             # texels per metre


def step(k, w, d, h, x=0, y=0, z=0, ink=WHITE):
    with k.ink(ink, rough=0.6):
        k.box(w, d, h, x, y, z)


# ---- clothes ----
PLASTIC = {"skin": "C0.92", "hair": "C0.92", "inner": "C0.8", "sole": "C0.1", "shoes": "C0.12", "metal": "C0.5", "extra": "A0.7", "top": "A", "bottom": "B"}


def dummy(k, who, parts, **more):
    person(k, who, parts, PLASTIC, "stand", more.pop("moment", 0.2), **more)
    person(k, "man", ["head_bald"], PLASTIC, "stand", 0.2, z=0.0 if who == "man" else -0.105)
    with k.ink("C0.7", rough=0.3):
        k.lathe([(0.17, 0), (0.17, 0.008), (0, 0.012)], 20)


@thing("dummy_dress", USUAL, paint=True, own=True, **NEAR)
def dummy_dress(k):
    dummy(k, "woman", ["top_dress", "bottom_bare"])


@thing("dummy_man", USUAL, paint=True, own=True, **NEAR)
def dummy_man(k):
    dummy(k, "man", ["top_blazer", "bottom_straight"])


@thing("dummy_coat", USUAL, paint=True, own=True, **NEAR)
def dummy_coat(k):
    dummy(k, "woman", ["top_coat", "bottom_boots", "scarf"], moment=0.7)


@thing("dummy_shirt", USUAL, paint=True, own=True, **NEAR)
def dummy_shirt(k):
    dummy(k, "woman", ["top_shirt", "bottom_wide", "shoulder_bag"], moment=0.45)


def shoe(k, x, y, z, yaw=0, ink="#3a2418", heel=0.0, boot=False, sole="#1b1512", s=1.0):
    """A shoe whose toe points to -y."""
    with k.at(x, y, z, yaw=yaw, scale=s):
        with k.ink(ink, rough=0.3):
            soft(k, 0.085, 0.17, 0.075, 0, -0.045, 0.008, 0.6, 10), soft(k, 0.075, 0.13, 0.1 + heel * 0.6, 0, 0.065, 0.008 + heel * 0.4, 0.6, 10)
            if boot:
                k.lathe([(0.042, 0.05), (0.045, 0.16), (0.058, 0.3), (0.056, 0.3), (0.04, 0.15)], 12, 0, 0.07, heel * 0.5)
        with k.ink("#0f0c0a", rough=0.8):
            if not boot:
                soft(k, 0.05, 0.1, 0.012, 0, 0.066, 0.102 + heel, 0.9, 6)
        with k.ink(sole, rough=0.5):
            soft(k, 0.09, 0.27, 0.018, 0, 0, 0, 0.5, 6)
            k.box(0.05, 0.05, 0.03 + heel, 0, 0.1, 0)


LEATHER = ["#2b1a12", "#5b3320", "#8a5630", "#17171a", "#6e1f22", "#c9b18a", "#24324a", "#a33a2b"]


@thing("shoes_front", FINE, **NEAR)
def shoes_front(k):
    """Shoes in pairs on three steps, a pair of boots on top."""
    for i, (h, y) in enumerate(((0.12, -0.18), (0.34, 0.02), (0.58, 0.2))):
        step(k, 1.12, 0.22, h, 0, y, 0, "#d8d2c4")
        x = -0.46
        while x < 0.5:
            c, a, b = k.some(*LEATHER), k.between(-35, 35), i == 2 and k.rng.random() < 0.6
            for s in (-0.052, 0.052):
                shoe(k, x + s, y - 0.01, h, a, c, k.some(0, 0, 0.04) if not b else 0.02, b)
            with k.ink(WHITE, rough=0.8):
                k.box(0.05, 0.004, 0.03, x + 0.03, y - 0.112, h - 0.035)
            x += k.between(0.2, 0.26)


@thing("bags_front", FINE, **NEAR)
def bags_front(k):
    """Handbags on cubes, one on a stand."""
    for x, h, w in ((-0.38, 0.28, 0.34), (0.02, 0.52, 0.32), (0.4, 0.16, 0.34)):
        step(k, w, 0.32, h, x, 0.02, 0, "#e4ded2")
        c = k.some(*LEATHER, "#b7432f", "#3e5b58")
        with k.ink(c, rough=0.35):
            soft(k, 0.27, 0.11, 0.2, x, 0, h, 0.3)
            a = np.linspace(0, math.pi, 11)
            k.tube(np.column_stack([x + 0.075 * np.cos(a), np.full(11, 0.0), h + 0.19 + 0.12 * np.sin(a)]), 0.007, 6)
            k.box(0.2, 0.012, 0.09, x, -0.058, h + 0.1, bottom=True)
        with k.ink(BRASS, rough=0.25, metal=1.0):
            k.box(0.03, 0.008, 0.022, x, -0.067, h + 0.105, bottom=True)
    with k.ink("#8a5630", rough=0.4):
        soft(k, 0.2, 0.09, 0.03, 0.4, -0.05, 0.38, 0.4), k.box(0.12, 0.1, 0.012, -0.38, -0.12, 0.281)


# ---- jewels, clocks, spectacles ----
@thing("jewels_front", FINE, **NEAR)
def jewels_front(k):
    """Busts of dark velvet with necklaces, trays with rings, watches on cuffs."""
    step(k, 1.1, 0.24, 0.12, 0, -0.14, 0, "#2a2330"), step(k, 1.1, 0.26, 0.3, 0, 0.12, 0, "#2a2330")
    for x, h in ((-0.4, 0.3), (0.0, 0.3), (0.4, 0.3)):
        with k.ink("#ece4d4", rough=0.9):
            k.lathe([(0.07, 0), (0.105, 0.03), (0.115, 0.1), (0.09, 0.17), (0.045, 0.2), (0.035, 0.26), (0, 0.27)], 18, x, 0.12, h)
        for r, z, g in ((0.052, 0.19, 0.0), (0.085, 0.165, 0.03)):
            a = np.linspace(math.pi * 1.0, math.pi * 2.0, 15)
            with k.ink("#e8c25a", rough=0.2, metal=1.0):
                k.tube(np.column_stack([x + r * np.cos(a), 0.12 + (r + 0.012) * np.sin(a) * 1.05, h + z - 0.09 * (-np.sin(a)) ** 2]), 0.004, 5)
        with k.ink("#6fc3d9", rough=0.05):
            ball(k, 0.011, x, 0.02, h + 0.075, 1.2, 6)
    for x in np.linspace(-0.45, 0.45, 5):
        with k.ink("#171219", rough=0.95):
            k.box(0.17, 0.15, 0.03, x, -0.15, 0.12)
        for i in range(4):
            for j in range(3):
                with k.ink("#f0cf6c" if (i + j) % 3 else "#dfe6ea", rough=0.15, metal=1.0):
                    ball(k, 0.0085, x - 0.055 + 0.037 * i, -0.19 + 0.04 * j, 0.152, 1.0, 6)


def spectacles(k, x, y, z, ink, dark=False, s=1.0):
    with k.at(x, y, z, scale=s):
        a = np.linspace(0, 2 * math.pi, 15)
        with k.ink(ink, rough=0.25):
            for q in (-0.034, 0.034):
                k.tube(np.column_stack([q + 0.027 * np.cos(a), np.zeros(15), 0.022 * np.sin(a)]), 0.0032, 5)
                k.tube([(q * 1.8, 0, 0.006), (q * 1.95, 0.06, 0.006), (q * 1.95, 0.13, -0.012)], 0.0026, 5)
            k.tube([(-0.009, 0, 0.004), (0, -0.002, 0.009), (0.009, 0, 0.004)], 0.0026, 5)
        with k.ink("#22242a" if dark else "#dfe9ee", rough=0.03, kind="solid" if dark else "glass"):
            for q in (-0.034, 0.034):
                k.mesh([[q + 0.025 * math.cos(t), 0.0, 0.02 * math.sin(t)] for t in a[:-1]], [[0, i, i + 1] for i in range(1, 13)])


@thing("spectacles_front", FINE, **NEAR)
def spectacles_front(k):
    """Rows of spectacles on glass boards before a white stand, one very large pair on top."""
    with k.ink("#f4f4f2", rough=0.5):
        k.box(1.06, 0.03, 1.0, 0, 0.16, 0)
    for i in range(5):
        z = 0.1 + 0.165 * i
        with k.ink("#cfe0e0", rough=0.05):
            k.box(1.06, 0.13, 0.008, 0, 0.08, z)
        for x in np.linspace(-0.44, 0.44, 6):
            spectacles(k, x + k.between(-0.01, 0.01), 0.02, z + 0.035, k.some("#17171a", "#5a3420", "#7a1f28", "#c9a24a", "#27405f", "#9aa0a5"), k.rng.random() < 0.35)
    spectacles(k, 0, 0.0, 1.09, "#1b1b1d", s=4.2)


# ---- books, pictures, china ----
@thing("books_front", FINE, **NEAR)
def books_front(k):
    """New books that stand with their covers to the street, some in piles."""
    for i, (h, y) in enumerate(((0.05, -0.2), (0.26, 0.0), (0.5, 0.2))):
        step(k, 1.12, 0.22, h, 0, y, 0, "#e9e4d8")
        x = -0.48
        while x < 0.52:
            if k.rng.random() < 0.2 and i < 2:
                for q in range(int(k.rng.integers(3, 7))):
                    with k.ink(k.some(*WRAPS), rough=0.5):
                        k.box(0.2, 0.15, 0.024, x + 0.03, y, h + 0.026 * q)
                x += 0.25
            else:
                w = k.between(0.13, 0.17)
                book(k, x + 0.02, y - 0.02, h, w, w * 1.45, k.between(0.015, 0.035), k.between(-7, 7))
                x += w + k.between(0.015, 0.05)


@thing("easel_front", USUAL, **NEAR)
def easel_front(k):
    """A large painting on an easel, two small ones beside it."""
    with k.ink("#7a5533", rough=0.7):
        for a, b in (((-0.28, 0, 0), (-0.06, 0.03, 1.35)), ((0.28, 0, 0), (0.06, 0.03, 1.35)), ((0, 0.4, 0), (0, 0.05, 1.3))):
            k.beam(a, b, 0.035)
        k.beam((-0.33, -0.03, 0.33), (0.33, -0.03, 0.33), 0.05, 0.035)
    with k.at(0, -0.04, 0.36, pitch=-4):
        frame(k, 0.82, 0.64, 0, 0, 0, P.painting(120, 92, 5, 0), "#a88343", 0.06)
    for x, s, q in ((-0.52, 3, 1), (0.53, 8, 2)):
        with k.at(x, -0.02, 0, pitch=-10):
            frame(k, 0.36, 0.46 if q == 2 else 0.3, 0, 0, 0, P.painting(60, 76 if q == 2 else 50, s, q), "#4b3320", 0.035)


@thing("china_front", FINE, **NEAR)
def china_front(k):
    """Old things: a clock, candlesticks, plates on stands, a jug, a brass lamp, a bust."""
    step(k, 1.12, 0.26, 0.05, 0, -0.14, 0, "#5b3d2a"), step(k, 1.12, 0.26, 0.32, 0, 0.12, 0, "#5b3d2a")
    with k.ink("#7a4a26", rough=0.3):                               # mantel clock
        k.box(0.22, 0.12, 0.05, -0.33, 0.1, 0.32), k.prism([(-0.43, 0.05), (-0.23, 0.05), (-0.23, 0.15), (-0.43, 0.15)], 0.37, 0.58), k.lathe([(0.1, 0), (0.07, 0.05), (0.02, 0.1), (0, 0.13)], 14, -0.33, 0.1, 0.58)
    with k.ink("#f2ead2", rough=0.3):
        k.mesh([[-0.33 + 0.075 * math.cos(t), 0.048, 0.47 + 0.075 * math.sin(t)] for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)], [[0, i, i + 1] for i in range(1, 19)])
    with k.ink(BLACK):
        k.box(0.006, 0.004, 0.055, -0.33, 0.044, 0.47), k.box(0.04, 0.004, 0.006, -0.315, 0.044, 0.468)
    for x, y, z, h in ((-0.07, 0.12, 0.32, 0.27), (0.03, 0.14, 0.32, 0.33)):
        with k.ink(BRASS, rough=0.25, metal=1.0):
            k.lathe([(0.05, 0), (0.05, 0.012), (0.015, 0.03), (0.022, 0.08), (0.009, 0.1), (0.012, h - 0.05), (0.028, h - 0.03), (0.014, h - 0.02), (0.014, h)], 14, x, y, z)
        with k.ink("#efe6cf"):
            k.lathe([(0.011, 0), (0.011, 0.12), (0, 0.125)], 8, x, y, z + h)
    for x, c in ((-0.45, "#2f5c94"), (-0.17, "#8a2f35"), (0.12, "#3d6b45")):
        with k.at(x, -0.15, 0.06, pitch=72):
            plate(k, 0, 0.115, 0, 0.115, "#f1efe8")
            with k.ink(c, rough=0.2):
                k.lathe([(0.1, 0.0235), (0.112, 0.0265)], 20, 0, 0.115, 0), ball(k, 0.035, 0, 0.115, 0.0, 0.5, 8)
    with k.ink("#dfe3e6", rough=0.15):
        k.lathe([(0.05, 0), (0.085, 0.06), (0.09, 0.14), (0.05, 0.22), (0.045, 0.27), (0.06, 0.3), (0.052, 0.3)], 18, 0.36, 0.1, 0.32)
    with k.ink("#2f5c94", rough=0.15):
        k.lathe([(0.0885, 0.08), (0.0925, 0.13)], 18, 0.36, 0.1, 0.32), k.tube([(0.41, 0.1, 0.6), (0.47, 0.1, 0.55), (0.445, 0.1, 0.45)], 0.01, 6)
    with k.ink("#e9e4d8", rough=0.7):                               # a small bust
        k.lathe([(0.05, 0), (0.05, 0.05), (0.03, 0.07), (0.07, 0.12), (0.075, 0.16), (0.03, 0.19), (0.028, 0.21)], 14, 0.4, -0.15, 0.05), ball(k, 0.052, 0.4, -0.155, 0.23, 1.2, 10)


@thing("porcelain_front", FINE, **NEAR)
def porcelain_front(k):
    """Porcelain on grey steps: three painted plates on stands, a white vase with a gold band, one with the green shine of eosin glaze, a tea pot and two cups."""
    step(k, 1.12, 0.26, 0.05, 0, -0.14, 0, "#6c7a7c"), step(k, 1.12, 0.26, 0.28, 0, 0.12, 0, "#6c7a7c")
    for x, c in ((-0.42, "#2f5c94"), (0.0, "#3d6b45"), (0.42, "#8a2f35")):
        with k.at(x, 0.14, 0.29, pitch=72):
            plate(k, 0, 0.125, 0, 0.125, "#f4f2ec")
            with k.ink(c, rough=0.2):
                k.lathe([(0.109, 0.0235), (0.122, 0.0265)], 22, 0, 0.125, 0), ball(k, 0.04, 0, 0.125, 0.0, 0.5, 8)
    with k.ink("#f1efe8", rough=0.15):
        k.lathe([(0.04, 0), (0.07, 0.06), (0.075, 0.13), (0.035, 0.21), (0.03, 0.25), (0.045, 0.28), (0.038, 0.28)], 18, -0.21, 0.12, 0.28)
    with k.ink(BRASS, rough=0.2, metal=1.0):
        k.lathe([(0.0757, 0.1), (0.0762, 0.13)], 18, -0.21, 0.12, 0.28)
    with k.ink("#2f7a52", rough=0.12, metal=0.7):
        k.lathe([(0.045, 0), (0.062, 0.04), (0.03, 0.17), (0.027, 0.25), (0.052, 0.31), (0.044, 0.31)], 18, 0.21, 0.12, 0.28)
    with k.ink("#f4f2ec", rough=0.15):                              # tea pot
        k.lathe([(0.045, 0), (0.05, 0.01), (0.085, 0.05), (0.08, 0.1), (0.045, 0.125), (0, 0.13)], 20, 0, -0.15, 0.05), ball(k, 0.014, 0, -0.15, 0.178, 1.0, 8)
        k.tube([(0.07, -0.15, 0.09), (0.12, -0.15, 0.12), (0.14, -0.15, 0.17)], 0.012, 6), k.tube([(-0.075, -0.15, 0.15), (-0.125, -0.15, 0.14), (-0.12, -0.15, 0.1), (-0.08, -0.15, 0.085)], 0.008, 6)
    with k.ink("#2f5c94", rough=0.2):
        k.lathe([(0.0856, 0.05), (0.0846, 0.066)], 20, 0, -0.15, 0.05)
    for x in (-0.32, 0.32):
        plate(k, x, -0.15, 0.05, 0.08), cup(k, x, -0.15, 0.062)


@thing("souvenirs_front", FINE, **NEAR)
def souvenirs_front(k):
    """Shirts, mugs, dolls in folk dress, embroidered cloths, paprika in sacks."""
    step(k, 1.12, 0.24, 0.1, 0, -0.16, 0, WHITE), step(k, 1.12, 0.26, 0.36, 0, 0.1, 0, WHITE)
    for x in np.linspace(-0.48, 0.48, 7):
        c = k.some("#c8231f", "#2b6b3a", "#1f3d73", "#ffffff", "#e0a92c")
        with k.ink(c, rough=0.25):
            k.lathe([(0.036, 0), (0.038, 0.01), (0.038, 0.09), (0.034, 0.09), (0.033, 0.02)], 12, x, -0.2, 0.1), k.tube([(x + 0.036, -0.2, 0.175), (x + 0.062, -0.2, 0.16), (x + 0.036, -0.2, 0.125)], 0.006, 5)
    for i, x in enumerate(np.linspace(-0.42, 0.42, 5)):
        with k.ink(["#b3262a", "#22335c", "#2f6b40", "#b3262a", "#6d2a57"][i], rough=0.9):
            k.lathe([(0.075, 0), (0.07, 0.03), (0.022, 0.13), (0.03, 0.16), (0.02, 0.19)], 14, x, 0.08, 0.36)
        with k.ink("#f4f0e6", rough=0.9):
            k.lathe([(0.0765, 0.012), (0.074, 0.026)], 14, x, 0.08, 0.36), soft(k, 0.05, 0.02, 0.07, x, 0.035, 0.4, 0.5, 6)
        with k.ink("#eec39f"):
            ball(k, 0.026, x, 0.08, 0.575, 1.1, 8)
        with k.ink("#3b2415"):
            ball(k, 0.028, x, 0.09, 0.583, 1.0, 8)
        with k.ink("#c8231f"):
            soft(k, 0.07, 0.03, 0.022, x, 0.07, 0.603, 0.6, 6)
    for x, c, t in ((-0.36, "#f3f1ea", "#c8231f"), (0.0, "#22262e", "#f3f1ea"), (0.36, "#b3262a", "#f3f1ea")):
        garment(k, x, 0.24, 1.22, 0.42, 0.52, c, 0.2, neck=False)
        with k.ink(t):
            k.box(0.13, 0.01, 0.035, x, 0.155, 1.0, bottom=True), k.box(0.09, 0.01, 0.05, x, 0.155, 0.92, bottom=True)


# ---- food ----
def cake(k, x, y, z, r=0.12, h=0.075, ink="#f5ead8", top="#7a3f22", trim="#ffffff", cut=0, fruit=None):
    a0, a1 = -60 + cut, 300 - cut
    with k.ink(ink, rough=0.5):
        k.lathe([(r, 0), (r, h * 0.94), (r * 0.97, h)], 26, x, y, z, a0=a0, a1=a1)
    with k.ink(top, rough=0.25):
        k.lathe([(r * 0.98, h), (0, h * 1.02)], 26, x, y, z, a0=a0, a1=a1)
    if cut:
        for a in (a0, a1):
            t = math.radians(a)
            for i in range(5):
                with k.ink("#6b3b20" if i % 2 == 0 else "#f3dfba", rough=0.8):
                    z0, z1 = z + h * i / 5, z + h * (i + 1) / 5
                    k.mesh([[x, y, z0], [x + r * math.cos(t), y + r * math.sin(t), z0], [x + r * math.cos(t), y + r * math.sin(t), z1], [x, y, z1]], [[0, 1, 2], [0, 2, 3], [2, 1, 0], [3, 2, 0]])
    for i in range(12):
        t = math.radians(a0 + (a1 - a0) * (i + 0.5) / 12)
        with k.ink(fruit if fruit and i % 2 else trim, rough=0.4):
            ball(k, 0.0135, x + r * 0.84 * math.cos(t), y + r * 0.84 * math.sin(t), z + h * 1.02, 0.9, 6)


def cake_stand(k, x, y, z, h, r=0.15):
    with k.ink("#eef0ef", rough=0.1):
        k.lathe([(0.075, 0), (0.07, 0.01), (0.015, 0.03), (0.013, h - 0.03), (0.04, h - 0.012), (r, h - 0.01), (r, h), (0, h)], 22, x, y, z)


@thing("cakes_front", FINE, **NEAR)
def cakes_front(k):
    """Cakes on stands of different height, a plate of slices, macarons in a glass."""
    cake_stand(k, -0.36, 0.05, 0, 0.2, 0.16), cake(k, -0.36, 0.05, 0.2, 0.135, 0.08, "#f7efe2", "#c22b3a", "#ffffff", 0, "#c22b3a")
    cake_stand(k, 0.02, 0.1, 0, 0.42, 0.17), cake(k, 0.02, 0.1, 0.42, 0.145, 0.1, "#6d3b22", "#4a2413", "#f3e3c2", 28)
    cake_stand(k, 0.4, 0.05, 0, 0.27, 0.16), cake(k, 0.4, 0.05, 0.27, 0.135, 0.07, "#f1d9a6", "#c9862c", "#fff4dc", 0, "#7a3f22")
    with k.ink("#f4f3ef", rough=0.2):
        k.box(0.5, 0.17, 0.012, 0.05, -0.2, 0.02), k.box(0.36, 0.17, 0.012, -0.42, -0.2, 0.02)
    for x in np.linspace(-0.14, 0.24, 5):                           # slices
        for i, c in enumerate(("#6b3b20", "#f3dfba", "#6b3b20", "#f3dfba", "#c9862c")):
            with k.ink(c, rough=0.6):
                k.prism([(x - 0.03, -0.26), (x + 0.03, -0.26), (x, -0.14)], 0.033 + 0.012 * i, 0.044 + 0.012 * i)
    for i, x in enumerate(np.linspace(-0.55, -0.29, 6)):
        with k.ink(["#e58fa0", "#b6d08a", "#f0d37a", "#a77bb5", "#e7a06a", "#8a5a3a"][i], rough=0.7):
            ball(k, 0.022, x, -0.2, 0.045, 0.65, 8), ball(k, 0.022, x + 0.01, -0.16, 0.045, 0.65, 8)
    with k.ink("#e7efee", rough=0.03, kind="glass"):
        k.lathe([(0.05, 0), (0.05, 0.02), (0.075, 0.05), (0.078, 0.2)], 18, 0.42, -0.19, 0)
    for _ in range(26):
        with k.ink(k.some("#e58fa0", "#b6d08a", "#f0d37a", "#c9862c", "#f7f0e4"), rough=0.6):
            a, r = k.between(0, 6.28), k.between(0, 0.045)
            ball(k, 0.018, 0.42 + r * math.cos(a), -0.19 + r * math.sin(a), k.between(0.05, 0.17), 0.7, 6)


def gift_box(k, x, y, z, w, d, h, ink, ribbon):
    with k.ink(ink, rough=0.35):
        k.box(w, d, h, x, y, z), k.box(w + 0.008, d + 0.008, h * 0.3, x, y, z + h * 0.72)
    with k.ink(ribbon, rough=0.25):
        k.box(0.022, d + 0.014, h + 0.004, x, y, z), k.box(w + 0.014, 0.022, h + 0.004, x, y, z)
        ball(k, 0.024, x - 0.026, y, z + h + 0.012, 0.6, 8), ball(k, 0.024, x + 0.026, y, z + h + 0.012, 0.6, 8)


@thing("chocolates_front", FINE, **NEAR)
def chocolates_front(k):
    """Boxes with ribbons on two steps, a heap of round chocolates on a stand, an open box, bars in coloured paper."""
    step(k, 1.1, 0.26, 0.05, 0, -0.14, 0, "#5b3a22"), step(k, 1.1, 0.26, 0.24, 0, 0.13, 0, "#5b3a22")
    for x, w, h, ink, ribbon in ((-0.42, 0.24, 0.07, "#7a1f2a", "#e8c25a"), (0.42, 0.26, 0.08, "#23303f", "#e8c25a"), (-0.42, 0.19, 0.06, "#ead9bb", "#7a1f2a"), (0.42, 0.2, 0.06, "#b98a3a", "#f3ead6")):
        z = 0.24 if w > 0.2 else 0.24 + (0.07 if x < 0 else 0.08)
        gift_box(k, x, 0.13, z + 0.002, w, w * 0.72, h, ink, ribbon)
    cake_stand(k, 0, 0.12, 0.24, 0.16, 0.15)
    for r, z, n in ((0.105, 0.42, 12), (0.075, 0.448, 9), (0.045, 0.476, 6), (0.0, 0.502, 1)):
        for i in range(n):
            t = 2 * math.pi * (i + 0.5 * (n == 9)) / n
            with k.ink("#4a2413" if i % 3 else "#e8c25a", rough=0.3):
                ball(k, 0.021, r * math.cos(t), 0.12 + r * math.sin(t), z, 1.0, 8)
    with k.ink("#f0e6d2", rough=0.6):
        k.box(0.34, 0.2, 0.03, -0.06, -0.15, 0.05)
    for i in range(7):
        for j in range(4):
            with k.ink(("#3f1e10", "#6d3b22", "#f0ddba", "#8a5230")[(i * 3 + j) % 4], rough=0.35):
                soft(k, 0.034, 0.034, 0.022, -0.2 + 0.0465 * i, -0.22 + 0.046 * j, 0.08, 0.5, 6)
    for x, inks in ((-0.42, ("#c2452f", "#e3b23c", "#2f5a45")), (0.34, ("#3a5a86", "#8a2434", "#d9c9a4", "#5b7a3a"))):
        for i, ink in enumerate(inks):
            with k.ink(ink, rough=0.4):
                k.box(0.2, 0.1, 0.014, x + 0.012 * (i % 2), -0.15, 0.05 + 0.016 * i)
        with k.ink("#f3ead6", rough=0.5):
            k.box(0.09, 0.105, 0.0155, x, -0.15, 0.05 + 0.016 * (len(inks) - 1))


@thing("coffee_front", FINE, **NEAR)
def coffee_front(k):
    """Coffee and tea to take home: tins, a small machine and paper bags on the step behind; before them a pot for the hob, two cups and a bowl of beans."""
    step(k, 1.12, 0.26, 0.05, 0, -0.14, 0, "#4a3426"), step(k, 1.12, 0.26, 0.26, 0, 0.12, 0, "#4a3426")
    for x, h, ink, band in ((-0.48, 0.2, "#23303f", "#d9c9a4"), (-0.35, 0.16, "#7a1f2a", "#ead9bb"), (-0.22, 0.2, "#2f5a45", "#ead9bb")):
        with k.ink(ink, rough=0.35):
            k.lathe([(0.055, 0), (0.055, h - 0.02), (0.05, h - 0.012)], 20, x, 0.12, 0.26)
        with k.ink(BRASS, rough=0.3, metal=1.0):
            k.lathe([(0.053, h - 0.015), (0.053, h + 0.006), (0, h + 0.01)], 20, x, 0.12, 0.26)
        with k.ink(band, rough=0.5):
            k.lathe([(0.0558, 0.05), (0.0558, 0.11)], 20, x, 0.12, 0.26)
    with k.ink("#a8322d", rough=0.3):
        k.box(0.2, 0.12, 0.3, 0.0, 0.17, 0.26), k.box(0.2, 0.22, 0.09, 0.0, 0.12, 0.47)
    with k.ink(STEEL, rough=0.3, metal=1.0):
        k.box(0.2, 0.22, 0.025, 0.0, 0.11, 0.26), k.lathe([(0.03, 0), (0.03, 0.035)], 14, 0.0, 0.06, 0.435)
    with k.ink(BLACK, rough=0.4):
        k.box(0.018, 0.11, 0.018, 0.0, -0.02, 0.444)
    cup(k, 0.0, 0.06, 0.286)
    for x, h, ink, label in ((0.2, 0.2, "#2b211b", "#d9c9a4"), (0.35, 0.23, "#b98a5a", "#2b211b"), (0.49, 0.2, "#2b211b", "#c2452f")):
        with k.ink(ink, rough=0.7):
            k.box(0.12, 0.08, h, x, 0.12, 0.26), k.box(0.12, 0.014, 0.035, x, 0.12, 0.26 + h)
        with k.ink(label, rough=0.6):
            k.box(0.076, 0.004, 0.08, x, 0.079, 0.32)
    with k.ink(STEEL, rough=0.25, metal=1.0):
        k.lathe([(0.052, 0), (0.056, 0.02), (0.04, 0.09), (0.036, 0.1), (0.052, 0.17), (0.05, 0.178), (0.01, 0.195)], 8, -0.4, -0.15, 0.05)
    with k.ink(BLACK, rough=0.4):
        ball(k, 0.012, -0.4, -0.15, 0.245, 1.0, 8), k.tube([(-0.35, -0.15, 0.21), (-0.3, -0.15, 0.2), (-0.31, -0.15, 0.13)], 0.009, 6)
    for x in (-0.17, 0.03):
        plate(k, x, -0.15, 0.05, 0.075), cup(k, x, -0.15, 0.062)
    with k.ink("#e9e2d2", rough=0.4):
        k.lathe([(0.05, 0), (0.09, 0.03), (0.125, 0.075), (0.118, 0.075), (0.0, 0.05)], 24, 0.36, -0.15, 0.05)
    heap(k, 0.013, 0.2, 0.19, 0.36, -0.15, 0.115, ["#3a2114", "#4a2b1a", "#2e1a10"])


CRUST = ["#b87333", "#c98a45", "#a8622a", "#d29a55"]


def loaf(k, x, y, z, w=0.3, d=0.16, h=0.11, yaw=0, ink=None):
    with k.at(x, y, z, yaw=yaw):
        with k.ink(ink or k.some(*CRUST), rough=0.75, pattern="mottled", size=(0.03, 1), colour2="#e5bf85"):
            soft(k, w, d, h, 0, 0, 0, 0.75, 12)
        with k.ink("#eed3a2", rough=0.9):
            for i in range(3):
                soft(k, 0.035, d * 0.62, 0.012, (i - 1) * w * 0.24, -0.01, h * 0.93, 0.8, 6)


@thing("bread_front", FINE, **NEAR)
def bread_front(k):
    """Loaves on a board, rolls and pretzels in baskets, long bread upright in a tall one."""
    step(k, 1.1, 0.24, 0.05, 0, -0.14, 0, "#a37a4a"), step(k, 0.78, 0.28, 0.27, -0.16, 0.12, 0, "#a37a4a")
    for x, a in ((-0.4, 8), (-0.06, -12)):
        loaf(k, x, 0.1, 0.27, 0.33, 0.24, 0.14, a), loaf(k, x + 0.05, 0.13, 0.4, 0.3, 0.2, 0.12, -a)
    for x in (-0.36, 0.06):
        with k.ink("#8a6236", rough=0.9, pattern="chequer", size=(0.02, 0.02), colour2="#b98f58"):
            k.lathe([(0.13, 0), (0.17, 0.09), (0.175, 0.09), (0.16, 0.09), (0.12, 0.02)], 22, x, -0.15, 0.05)
        for _ in range(16):
            a, r = k.between(0, 6.28), 0.12 * math.sqrt(k.rng.random())
            with k.ink(k.some(*CRUST), rough=0.6):
                soft(k, 0.085, 0.065, 0.05, x + r * math.cos(a), -0.15 + r * math.sin(a), 0.1 + 0.06 * (1 - r / 0.12) + k.between(0, 0.02), 0.8, 8)
    with k.ink("#8a6236", rough=0.9, pattern="chequer", size=(0.02, 0.02), colour2="#b98f58"):
        k.lathe([(0.1, 0), (0.13, 0.34), (0.135, 0.34), (0.11, 0.3)], 20, 0.42, 0.08, 0)
    for _ in range(9):
        a, r = k.between(0, 6.28), k.between(0, 0.07)
        with k.ink(k.some(*CRUST), rough=0.7):
            k.tube([(0.42 + r * math.cos(a), 0.08 + r * math.sin(a), 0.1), (0.42 + 1.7 * r * math.cos(a), 0.08 + 1.7 * r * math.sin(a), k.between(0.6, 0.72))], [0.026, 0.03], 8)
    for x in (0.33, 0.46):
        with k.ink("#a8622a", rough=0.35):
            a = np.linspace(0, 2 * math.pi, 17)
            k.tube(np.column_stack([x + 0.055 * np.cos(a), -0.17 + 0.05 * np.sin(a), np.full(17, 0.066)]), 0.013, 6)


FRUIT = {"apple": (0.036, ["#b3261f", "#c8452c", "#c98a35"]), "green": (0.036, ["#8fae3a", "#a4b94a"]), "orange": (0.038, ["#e07a1c", "#e58a26"]), "lemon": (0.03, ["#ebcb33"]), "tomato": (0.034, ["#cf2b1c", "#d63a22"]), "plum": (0.024, ["#3d2348", "#54305a"]), "peach": (0.036, ["#e39a55", "#d9663f"]), "potato": (0.034, ["#b08a55", "#a57f4a"])}


@thing("fruit_front", USUAL, **NEAR)
def fruit_front(k):
    """Crates of fruit and vegetables, leaning to the street in two rows; paprika and cabbage between them."""
    kinds = ["apple", "orange", "green", "tomato", "lemon", "plum"]
    for i, (x, y, z) in enumerate(((-0.41, -0.16, 0.1), (0.0, -0.16, 0.1), (0.41, -0.16, 0.1), (-0.41, 0.2, 0.42), (0.0, 0.2, 0.42), (0.41, 0.2, 0.42))):
        crate(k, 0.39, 0.32, 0.12, x, y, z, tilt=22)
        r, c = FRUIT[kinds[i]]
        with k.at(x, y, z, pitch=22):
            if i == 3:                                              # yellow and red paprika
                for _ in range(26):
                    with k.ink(k.some("#e3cf6a", "#d9c25a", "#c8301f", "#5c8a32"), rough=0.2):
                        soft(k, 0.055, 0.12, 0.05, k.between(-0.15, 0.15), k.between(-0.1, 0.1), k.between(0.06, 0.13), 0.7, 7)
            elif i == 4:
                for q in range(5):
                    with k.ink(k.some("#7fa24a", "#94b35d", "#6f9440"), rough=0.7):
                        ball(k, 0.078, -0.12 + 0.12 * (q % 3) + 0.06 * (q > 2), -0.07 + 0.13 * (q > 2), 0.13, 0.85, 10)
                        leaves(k, -0.12 + 0.12 * (q % 3) + 0.06 * (q > 2), -0.07 + 0.13 * (q > 2), 0.13, 8, 0.1, 0.05)
            else:
                heap(k, r, 0.37, 0.3, 0, 0, 0.055, c, up=2)
    with k.ink("#7d5c34", rough=0.8):
        k.box(1.2, 0.05, 0.4, 0, 0.36, 0), k.box(1.2, 0.05, 0.08, 0, 0.0, 0)
    for x in (-0.41, 0.0, 0.41):
        k.card(0.12, 0.08, x, -0.32, 0.17, P.sign("%d Ft" % k.some(499, 890, 1290), 24, 16, "#f6f1e0", "#c8231f"))


@thing("wine_front", USUAL, **NEAR)
def wine_front(k):
    """A small barrel, bottles beside and on it, an open crate, glasses."""
    with k.at(-0.3, 0.02, 0.25, yaw=90):                            # a barrel that lies on its side, its end to the street
        a = np.linspace(-0.26, 0.26, 9)
        with k.at(pitch=0, roll=90):
            with k.ink("#7b5230", rough=0.6, pattern="grain_v", size=(1, 1), colour2="#54361d"):
                k.lathe([(0.2 + 0.035 * (1 - (q / 0.26) ** 2), q) for q in a], 24)
            with k.ink("#9a7044", rough=0.7, pattern="grain_u", size=(1, 1), colour2="#6f4b29"):
                k.lathe([(0.19, 0.24), (0, 0.24)], 24), k.lathe([(0, -0.24), (0.19, -0.24)], 24)
            with k.ink("#34363a", rough=0.4):
                for q in (-0.24, -0.13, 0.13, 0.24):
                    r = 0.203 + 0.035 * (1 - (q / 0.26) ** 2)
                    k.lathe([(r, q - 0.016), (r + 0.003, q - 0.016), (r + 0.003, q + 0.016), (r, q + 0.016)], 24)
    for i, (x, y, z) in enumerate(((-0.4, 0.0, 0.485), (-0.29, 0.03, 0.487), (-0.18, 0.0, 0.485), (0.05, -0.05, 0), (0.14, 0.02, 0), (0.05, 0.14, 0))):
        bottle(k, x, y, z, 0.31, 0.038, ["#1b2f1e", "#3a1418", "#c9b56a", "#1b2f1e", "#4a1a1e", "#22381f"][i], [CREAM, "#f4f1e8", "#7a1f28", "#e6d9a8", CREAM, "#26304a"][i])
    crate(k, 0.5, 0.36, 0.22, 0.42, 0.06, 0)
    for i in range(3):
        for j in range(2):
            bottle(k, 0.27 + 0.145 * i, 0.0 + 0.13 * j, 0.02, 0.31, 0.038, k.some("#1b2f1e", "#3a1418", "#2a3f20"), k.some(CREAM, "#f4f1e8", "#d9c27a"))
    with k.ink("#4a2350", rough=0.3):
        for _ in range(34):
            ball(k, 0.013, k.between(-0.12, 0.0), k.between(-0.22, -0.14), k.between(0.01, 0.055), 1, 6)


def sausage(k, x, y, z, l, r=0.018, ink="#8a3324", bend=0.0):
    with k.ink(ink, rough=0.4):
        k.tube([(x, y, z), (x + bend * 0.6, y, z - l * 0.3), (x + bend, y, z - l * 0.65), (x + bend * 0.7, y, z - l)], [r * 0.5, r, r, r * 0.4], 8)


@thing("sausage_front", FINE, **NEAR)
def sausage_front(k):
    """Sausages, salami and a ham that hang from a rail; meat in dishes below."""
    with k.ink(STEEL, rough=0.25):
        k.tube([(-0.55, 0.05, 1.2), (0.55, 0.05, 1.2)], 0.012, 8), k.box(0.02, 0.02, 1.2, -0.54, 0.05), k.box(0.02, 0.02, 1.2, 0.54, 0.05)
    x = -0.48
    while x < 0.48:
        t = k.rng.random()
        if t < 0.5:
            for s in (-0.018, 0.018):
                sausage(k, x + s, 0.05 + s, 1.19, k.between(0.34, 0.46), 0.017, k.some("#8a3324", "#7a2a1c", "#9c4a2a"), s * 1.6)
            x += 0.075
        elif t < 0.85:
            sausage(k, x + 0.02, 0.05, 1.17, k.between(0.4, 0.5), 0.034, k.some("#e3dccd", "#5a2a22", "#d2c3aa")), sausage(k, x + 0.02, 0.05, 1.2, 0.06, 0.004, "#c9b48a")
            x += 0.1
        else:
            with k.ink("#9c5a38", rough=0.5):
                k.lathe([(0, -0.5), (0.06, -0.46), (0.09, -0.36), (0.075, -0.22), (0.03, -0.1), (0.02, 0)], 14, x + 0.09, 0.05, 1.18)
            x += 0.2
    step(k, 1.1, 0.4, 0.12, 0, -0.02, 0, "#f2f2ef")
    for i, x in enumerate((-0.38, 0.0, 0.38)):
        with k.ink("#fbfbf8", rough=0.2):
            k.box(0.34, 0.3, 0.02, x, -0.04, 0.12)
        for _ in range(7):
            with k.ink([["#a3262a", "#b8383a"], ["#d98c86", "#cf7a78"], ["#7a2a1c", "#93402c"]][i][int(k.rng.integers(2))], rough=0.3, pattern="mottled", size=(0.05, 1), colour2="#e9c9bd"):
                soft(k, 0.14, 0.1, 0.045, x + k.between(-0.09, 0.09), -0.04 + k.between(-0.08, 0.08), 0.14 + k.between(0, 0.03), 0.6, 8)
    for x in (-0.38, 0.0, 0.38):
        k.card(0.12, 0.07, x, -0.23, 0.14, P.sign("%d Ft" % k.some(1890, 2490, 3290), 24, 14, "#f6f1e0", "#1b1b1d"))


@thing("crates_front", USUAL, **NEAR)
def crates_front(k):
    """A small grocery: packs of water and beer, washing powder, crisps, all in piles."""
    for i, x in enumerate((-0.43, -0.12)):
        for q in range(3):
            for a in range(3):
                bottle(k, x - 0.09 + 0.09 * a, -0.05, 0.31 * q, 0.3, 0.041, ["#a9cfe3", "#5b3416"][i], ["#2d62a3", "#d9b45a"][i], ["#2d62a3", "#c9a24a"][i], 0.08), bottle(k, x - 0.09 + 0.09 * a, 0.05, 0.31 * q, 0.3, 0.041, ["#a9cfe3", "#5b3416"][i], None, ["#2d62a3", "#c9a24a"][i], 0.08)
    for q in range(3):
        for a in range(2):
            packet(k, 0.19, 0.16, 0.26, 0.16 + 0.2 * a, 0.02, 0.27 * q, 1 + q)
    for q in range(4):
        with k.ink(["#c8231f", "#e6b52c", "#3b8a4a", "#dd6f29"][q], rough=0.25):
            soft(k, 0.17, 0.1, 0.24, 0.53, 0.0, 0.22 * q, 0.5, 8)
        k.card(0.1, 0.09, 0.53, -0.055, 0.22 * q + 0.08, P.pack(seed=q + 4))
    k.card(0.3, 0.2, 0.27, -0.09, 0.85, P.sign("AKCIÓ", 60, 40, "#f2d21c", "#c8231f"))


# ---- flowers ----
BLOOM = [("#c9283a", "#d94a52"), ("#f2efe6", "#f7e9cf"), ("#e9b92f", "#f0d060"), ("#d98cab", "#e8b3c6"), ("#7d4aa0", "#9a6bbb"), ("#e2703a", "#eb9450"), ("#f4f0ea", "#d3e0a8")]


def bucket(k, x, y, z, ink="#3a4045", r=0.11, h=0.26, colours=BLOOM[0], n=26, high=0.32):
    with k.ink(ink, rough=0.4):
        k.lathe([(r * 0.78, 0), (r, h), (r * 1.05, h), (r * 0.92, h), (0, h * 0.9)], 16, x, y, z)
    for _ in range(n):
        a, q = k.between(0, 6.28), math.sqrt(k.rng.random())
        t, e = high * k.between(0.75, 1.1) * (1.05 - 0.3 * q * q), r * (0.7 + 0.9 * q)
        p = (x + e * q * math.cos(a), y + e * q * math.sin(a), z + h + t)
        with k.ink("#4d7a3c", rough=0.7):
            k.tube([(x + 0.4 * r * q * math.cos(a), y + 0.4 * r * q * math.sin(a), z + h * 0.8), p], 0.003, 4, False)
            leaves(k, (x + p[0]) / 2, (y + p[1]) / 2, z + h + t * 0.55, 3, 0.1, 0.03)
        with k.ink(k.some(*colours), rough=0.8):
            s = k.between(0.022, 0.034)
            ball(k, s, *p, 0.75, 9), ball(k, s * 0.62, p[0], p[1], p[2] + s * 0.95, 0.8, 7)


@thing("flowers_front", USUAL, **NEAR)
def flowers_front(k):
    """Cut flowers in buckets on two steps."""
    step(k, 1.2, 0.3, 0.3, 0, 0.22, 0, "#6f6a60")
    for i, x in enumerate((-0.42, -0.14, 0.14, 0.42)):
        bucket(k, x, 0.2, 0.3, colours=BLOOM[(i * 2 + 1) % 7], high=0.34)
    for i, x in enumerate((-0.48, -0.17, 0.16, 0.47)):
        bucket(k, x, -0.13, 0, k.some("#3a4045", "#c9ccc9", "#5d7a55"), 0.12, 0.24, BLOOM[(i * 2) % 7], 26, 0.26)


@thing("orchids_front", USUAL, **NEAR)
def orchids_front(k):
    """Pots: orchids, cactuses, a fern, a wreath on the wall."""
    step(k, 1.16, 0.26, 0.26, 0, 0.15, 0, "#8a8478")
    for x, c in ((-0.44, "#e3a9c4"), (-0.14, "#f6f2ec"), (0.17, "#b75a8e"), (0.45, "#f1dc8e")):
        with k.ink("#f0eee9", rough=0.2):
            k.lathe([(0.055, 0), (0.075, 0.13), (0.07, 0.13), (0, 0.12)], 14, x, 0.13, 0.26)
        with k.ink("#3f7038", rough=0.4):
            leaves(k, x, 0.13, 0.4, 7, 0.2, 0.02, 0.2)
            for s in (-1, 1):
                p = [(x, 0.13, 0.39), (x + s * 0.03, 0.12, 0.65), (x + s * 0.09, 0.08, 0.84), (x + s * 0.19, 0.02, 0.86)]
                k.tube(p, 0.005, 5, False)
                for q in range(5):
                    t = q / 4
                    b = np.array(p[2]) * (1 - t) + np.array(p[3]) * t
                    with k.ink(c, rough=0.7):
                        for a in range(5):
                            u = a * 1.2566 + 0.3
                            soft(k, 0.034, 0.008, 0.034, b[0] + 0.022 * math.cos(u), b[1] - 0.02, b[2] - 0.05 + 0.022 * math.sin(u), 0.9, 6)
    for x, kind, h, pot in ((-0.4, "bush", 0.2, "#a4563a"), (-0.13, "sword", 0.3, "#d9d6cf"), (0.13, "bush", 0.17, "#3c4a55"), (0.4, "sword", 0.24, "#a4563a")):
        pot_plant(k, x, -0.16, 0, h, pot, k.some("#3d6b36", "#5b8a45", "#2f5a3a"), kind, 0.07)


@thing("plants_front", USUAL, **NEAR)
def plants_front(k):
    """Green plants in a row, as in many offices and cafes."""
    for x, h, kind, pot in ((-0.46, 0.42, "sword", "#e4e1da"), (-0.1, 0.36, "bush", "#a4563a"), (0.22, 0.6, "palm", "#5b5f63"), (0.52, 0.3, "bush", "#e4e1da")):
        pot_plant(k, x, k.between(-0.05, 0.05), 0, h, pot, k.some("#3d6b36", "#2f5a3a", "#4d7a45"), kind, 0.1)


# ---- health and beauty ----
@thing("pharmacy_front", FINE, **NEAR)
def pharmacy_front(k):
    """Boxes of medicine on white steps, a mortar, brown jars with labels, a picture of a leaf."""
    step(k, 1.12, 0.22, 0.08, 0, -0.2, 0, "#f6f7f5"), step(k, 1.12, 0.22, 0.3, 0, 0.0, 0, "#f6f7f5"), step(k, 1.12, 0.22, 0.54, 0, 0.2, 0, "#f6f7f5")
    tones = ["#2f8f5b", "#3a7fc1", "#e08a2c", "#c8413a", "#8bbf4a", "#5aa7b5"]
    for h, y in ((0.08, -0.2), (0.3, 0.0)):
        x = -0.5
        while x < 0.48:
            c, w, t = k.some(*tones), k.between(0.07, 0.13), k.between(0.08, 0.15)
            for q in range(int(k.rng.integers(1, 4))):
                with k.ink("#fbfbf9", rough=0.35):
                    k.box(w, 0.06, t, x + w / 2, y, h)
                with k.ink(c, rough=0.35):
                    k.box(w * 1.002, 0.0605, t * 0.3, x + w / 2, y - 0.0005, h + t * 0.1, bottom=True), k.box(w * 0.5, 0.002, t * 0.12, x + w * 0.4, y - 0.031, h + t * 0.6, bottom=True)
                x += w + 0.006
                if x > 0.46:
                    break
            x += 0.03
    with k.ink("#e9e2cf", rough=0.4):                               # mortar and pestle
        k.lathe([(0.07, 0), (0.05, 0.03), (0.09, 0.12), (0.1, 0.17), (0.09, 0.17), (0.05, 0.08)], 18, 0.0, 0.2, 0.54), k.tube([(0.02, 0.2, 0.62), (0.13, 0.17, 0.85)], [0.022, 0.015], 8)
    for x in (-0.44, -0.3, 0.3, 0.44):
        with k.ink("#5a2f14", rough=0.1):
            k.lathe([(0.055, 0), (0.058, 0.01), (0.058, 0.14), (0.035, 0.17), (0.035, 0.19), (0.05, 0.19), (0.04, 0.23), (0.014, 0.25), (0, 0.27)], 16, x, 0.2, 0.54)
        with k.ink("#f3ecd6", rough=0.6):
            k.lathe([(0.0595, 0.05), (0.0595, 0.11)], 16, x, 0.2, 0.54, a0=215, a1=325)


@thing("cosmetics_front", FINE, **NEAR)
def cosmetics_front(k):
    """Creams and perfumes on glass boards around a large portrait."""
    im = P.poster(80, 116, 21, 3)
    with k.ink("#f4f2ef"):
        k.box(0.5, 0.02, 1.12, -0.3, 0.15, 0)
    k.card(0.46, 1.08, -0.3, 0.135, 0.02, im, rough=0.3)
    for i in range(4):
        z = 0.02 + 0.27 * i
        with k.ink("#d9e6e4", rough=0.05):
            k.box(0.58, 0.22, 0.01, 0.3, 0.05, z)
        x = 0.05
        tone = k.some("#e7c7cf", "#2f2a3a", "#d8b56a", "#f2efe9", "#7fb0b8", "#b8425a")
        while x < 0.55:
            w, h = k.between(0.035, 0.06), k.between(0.07, 0.19)
            with k.ink(tone, rough=0.12):
                k.lathe([(w / 2, 0), (w / 2, h * 0.75), (w * 0.2, h * 0.8)], 12, x, 0.03, z + 0.01)
            with k.ink("#c9a94e" if k.rng.random() < 0.5 else "#f7f6f2", rough=0.2):
                k.lathe([(w * 0.22, h * 0.78), (w * 0.22, h), (0, h)], 10, x, 0.03, z + 0.01)
            x += w + 0.022
    with k.ink(STEEL, rough=0.2):
        for x in (0.01, 0.585):
            k.box(0.015, 0.015, 1.1, x, 0.14, 0)


@thing("hair_front", FINE, **NEAR)
def hair_front(k):
    """A hairdresser's window: heads with wigs, bottles of shampoo, a plant."""
    step(k, 1.1, 0.3, 0.12, 0, 0.0, 0, "#f3f1ed")
    for x, c in ((-0.36, "#7a3f1e"), (0.02, "#d9b56a")):
        with k.ink("#e9d2bd", rough=0.4):
            k.lathe([(0.09, 0), (0.05, 0.06), (0.045, 0.14)], 14, x, 0, 0.12), soft(k, 0.15, 0.18, 0.23, x, 0, 0.22, 0.85, 12), soft(k, 0.025, 0.03, 0.05, x, -0.09, 0.31, 0.8, 6)
        with k.ink(c, rough=0.55, pattern="stripes", size=(0.012, 1), colour2="#5b2f16" if c == "#7a3f1e" else "#b98f45"):
            soft(k, 0.21, 0.2, 0.17, x, 0.035, 0.32, 0.8, 12)
            for s in (-1, 1):
                soft(k, 0.06, 0.13, 0.3, x + s * 0.085, 0.03, 0.15, 0.7, 10)
        with k.ink("#a53a3a"):
            soft(k, 0.045, 0.01, 0.014, x, -0.087, 0.275, 0.8, 6)
        with k.ink("#2a1c16"):
            for s in (-1, 1):
                soft(k, 0.03, 0.01, 0.008, x + s * 0.034, -0.083, 0.352, 0.8, 6)
    for i, x in enumerate(np.linspace(0.24, 0.52, 5)):
        for y in (-0.08, 0.05):
            bottle(k, x, y, 0.12, k.between(0.2, 0.25), 0.03, k.some("#20202a", "#e9e4da", "#b8425a", "#4d8a96"), None, "#d9d9d6", 0.15)


# ---- technical things ----
@thing("phones_front", FINE, **NEAR)
def phones_front(k):
    """Telephones on stands, a laptop, a television behind them, cables and covers on hooks."""
    step(k, 1.12, 0.26, 0.1, 0, -0.12, 0, "#26282c"), step(k, 1.12, 0.24, 0.3, 0, 0.12, 0, "#26282c")
    for i, x in enumerate(np.linspace(-0.48, 0.48, 8)):
        with k.at(x, -0.14, 0.1, pitch=-18):
            with k.ink("#101113", rough=0.15):
                k.box(0.076, 0.01, 0.155, 0, 0, 0.02)
            k.card(0.068, 0.14, 0, -0.0062, 0.028, P.screen(20, 40, i, 3 if i % 2 else 0), kind="light", bright=0.8)
        with k.ink(WHITE):
            k.box(0.06, 0.003, 0.03, x, -0.252, 0.06)
    with k.ink("#141518", rough=0.2):
        k.box(0.98, 0.035, 0.58, 0, 0.16, 0.36, bottom=True), k.box(0.3, 0.16, 0.012, 0, 0.14, 0.3), k.box(0.06, 0.03, 0.06, 0, 0.17, 0.31)
    k.card(0.94, 0.53, 0, 0.14, 0.385, P.screen(140, 80, 3, 0), kind="light", bright=0.9)


@thing("tools_front", USUAL, **NEAR)
def tools_front(k):
    """Tins of paint in a pyramid, brushes, a drill, a tool box, a saw and a spade on the wall."""
    for q, n in enumerate((4, 3, 2)):
        for i in range(n):
            x = -0.32 + (i - (n - 1) / 2) * 0.19
            with k.ink(["#e6e3da", "#d9d6cc"][i % 2], rough=0.3):
                k.lathe([(0.085, 0), (0.088, 0.01), (0.085, 0.02), (0.085, 0.18), (0.089, 0.19), (0.085, 0.2), (0.06, 0.197), (0, 0.197)], 18, x, 0.0, q * 0.2)
            with k.ink(["#c8231f", "#2d62a3", "#e6b52c", "#3b8a4a"][(i + q) % 4], rough=0.4):
                k.lathe([(0.0865, 0.05), (0.0865, 0.15)], 18, x, 0.0, q * 0.2)
    with k.ink("#b8341f", rough=0.4):                               # tool box
        k.box(0.44, 0.2, 0.17, 0.36, 0.02, 0), k.box(0.46, 0.21, 0.03, 0.36, 0.02, 0.17)
    with k.ink(BLACK):
        k.tube([(0.24, 0.02, 0.2), (0.26, 0.02, 0.26), (0.46, 0.02, 0.26), (0.48, 0.02, 0.2)], 0.012, 6)
    with k.ink("#1f6f5a", rough=0.4):                               # drill
        soft(k, 0.2, 0.07, 0.08, 0.36, -0.02, 0.43, 0.4)
        k.beam((0.4, -0.02, 0.45), (0.43, -0.02, 0.3), 0.045, 0.05)
    with k.ink("#33363a", rough=0.3):
        k.beam((0.27, -0.02, 0.47), (0.16, -0.02, 0.47), 0.022), k.box(0.09, 0.07, 0.05, 0.43, -0.02, 0.27)
    with k.ink("#c9cdd0", rough=0.3):                               # saw
        k.face([(0.12, 0.2, 0.72), (0.56, 0.2, 0.86), (0.56, 0.2, 0.9), (0.12, 0.2, 0.86)])
    with k.ink("#c98a35", rough=0.5):
        soft(k, 0.12, 0.03, 0.15, 0.1, 0.2, 0.72, 0.4)
    for i in range(4):
        with k.ink("#c98a35"):
            k.box(0.03, 0.012, 0.13, 0.12 + 0.07 * i, -0.16, 0.09)
        with k.ink("#3a2a1c"):
            k.box(0.05, 0.02, 0.09, 0.12 + 0.07 * i, -0.16, 0)


@thing("sports_front", USUAL, **NEAR)
def sports_front(k):
    """Balls, a racket, running shoes on blocks, a rucksack, a helmet."""
    step(k, 0.4, 0.34, 0.36, -0.36, 0.05, 0, "#2b3036"), step(k, 0.36, 0.34, 0.18, 0.05, 0.0, 0, "#c8352b"), step(k, 0.36, 0.34, 0.5, 0.42, 0.08, 0, "#2b3036")
    shoe(k, -0.42, 0.03, 0.36, 40, "#e8542b", 0.02, False, "#f2f2ee", 1.15), shoe(k, -0.28, 0.0, 0.36, 40, "#e8542b", 0.02, False, "#f2f2ee", 1.15)
    shoe(k, 0.36, 0.05, 0.5, 38, "#2d62a3", 0.02, False, "#f2f2ee", 1.15), shoe(k, 0.5, 0.02, 0.5, 38, "#2d62a3", 0.02, False, "#f2f2ee", 1.15)
    with k.ink("#f3f2ee", rough=0.35):
        ball(k, 0.11, 0.05, -0.02, 0.29, 1, 16)
    with k.ink("#1b1b1d", rough=0.4):
        for a, b in ((0.2, 0.1), (1.9, 0.5), (3.6, -0.3), (5.0, 0.55), (4.7, -0.05)):
            soft(k, 0.055, 0.055, 0.055, 0.05 + 0.092 * math.cos(a) * math.cos(b), -0.02 + 0.092 * math.sin(a) * math.cos(b), 0.29 - 0.027 + 0.092 * math.sin(b), 0.9, 8)
    with k.ink("#d9742b", rough=0.7):
        ball(k, 0.12, -0.13, -0.2, 0.12, 1, 14)
    a = np.linspace(0, 2 * math.pi, 21)
    with k.ink("#e6c52c", rough=0.3):
        k.tube(np.column_stack([0.17 + 0.105 * np.cos(a), np.full(21, -0.18), 0.55 + 0.14 * np.sin(a)]), 0.009, 6), k.tube([(0.17, -0.18, 0.41), (0.17, -0.18, 0.1)], 0.014, 8)
    with k.ink("#eeeeea"):
        for i in range(-4, 5):
            t = i / 5
            k.tube([(0.17 + 0.105 * t, -0.18, 0.55 - 0.14 * math.sqrt(1 - t * t)), (0.17 + 0.105 * t, -0.18, 0.55 + 0.14 * math.sqrt(1 - t * t))], 0.0015, 4), k.tube([(0.17 - 0.105 * math.sqrt(1 - t * t), -0.18, 0.55 + 0.14 * t), (0.17 + 0.105 * math.sqrt(1 - t * t), -0.18, 0.55 + 0.14 * t)], 0.0015, 4)
    with k.ink("#3b7a52", rough=0.8):
        soft(k, 0.32, 0.2, 0.46, -0.36, 0.18, 0.5, 0.4), soft(k, 0.24, 0.1, 0.18, -0.36, 0.06, 0.55, 0.4)


@thing("bike_front", USUAL, **NEAR)
def bike_front(k):
    """A bicycle from the side, a helmet and a lock on the wall."""
    import small                                                    # the bicycles of the streets (props/small.py)
    with k.at(0, 0.05, 0.02, yaw=90):
        small.bike(k)
    step(k, 1.8, 0.5, 0.02, 0, 0.05, 0, "#8d9094")
    with k.ink("#c8352b", rough=0.3):
        soft(k, 0.2, 0.26, 0.14, 0.0, -0.1, 0.02, 0.8, 12)


@thing("pets_front", USUAL, **NEAR)
def pets_front(k):
    """Sacks of dog food, bowls, a bird cage, a cat tree."""
    for x, h, c in ((-0.47, 0.6, "#b8341f"), (-0.18, 0.52, "#2d62a3")):
        with k.ink(c, rough=0.4):
            soft(k, 0.3, 0.16, h, x, 0.05, 0, 0.35)
        k.card(0.22, 0.22, x, -0.036, h * 0.42, P.painting(40, 40, int(h * 100), 2), rough=0.4), k.card(0.22, 0.08, x, -0.036, h * 0.2, P.sign("KUTYATÁP", 44, 16, "#f2e9d2", "#3a2a1c"))
    with k.ink("#c9a24a", rough=0.3):                               # cage
        for i in range(16):
            a = i * math.pi / 8
            c, s = 0.15 * math.cos(a), 0.15 * math.sin(a)
            k.tube([(0.2 + c, 0.08 + s, 0.42), (0.2 + c, 0.08 + s, 0.72), (0.2 + c * 0.7, 0.08 + s * 0.7, 0.83), (0.2, 0.08, 0.88)], 0.003, 4)
        k.lathe([(0.155, 0.38), (0.16, 0.4), (0.155, 0.44), (0, 0.42)], 20, 0.2, 0.08)
    with k.ink("#e6c52c"):
        soft(k, 0.045, 0.09, 0.06, 0.2, 0.05, 0.56, 0.8, 8), ball(k, 0.02, 0.2, 0.02, 0.62, 1, 8)
    step(k, 0.36, 0.34, 0.38, 0.2, 0.08, 0, "#cbbf9f")
    with k.ink("#b9a98a", rough=1.0):
        k.lathe([(0.05, 0), (0.05, 0.75)], 12, 0.52, 0.08), k.box(0.32, 0.32, 0.05, 0.52, 0.06, 0), soft(k, 0.34, 0.32, 0.07, 0.52, 0.06, 0.73, 0.4), soft(k, 0.28, 0.26, 0.2, 0.52, 0.06, 0.24, 0.35)
    for x, c in ((-0.05, "#c8231f"), (0.12, "#d9dde0"), (0.32, "#3b8a4a")):
        with k.ink(c, rough=0.2):
            k.lathe([(0.075, 0), (0.06, 0.05), (0.055, 0.05), (0.045, 0.02), (0, 0.02)], 16, x, -0.2, 0)


@thing("toys_front", FINE, **NEAR)
def toys_front(k):
    """A teddy bear, a wooden train, blocks, a doll, a kite above."""
    step(k, 1.1, 0.26, 0.26, 0, 0.12, 0, "#e9c94a")
    fur, dark = "#a5713c", "#5b3a1c"
    with k.ink(fur, rough=1.0):
        soft(k, 0.23, 0.19, 0.25, -0.3, 0.1, 0.27, 0.85, 14), soft(k, 0.19, 0.17, 0.17, -0.3, 0.08, 0.48, 0.9, 14)
        for s in (-1, 1):
            ball(k, 0.036, -0.3 + s * 0.075, 0.1, 0.64, 1, 8), soft(k, 0.08, 0.17, 0.08, -0.3 + s * 0.08, -0.0, 0.27, 0.8, 8), soft(k, 0.07, 0.09, 0.17, -0.3 + s * 0.13, 0.05, 0.34, 0.8, 8)
    with k.ink("#dcb98a", rough=1.0):
        soft(k, 0.08, 0.06, 0.06, -0.3, -0.01, 0.52, 0.9, 8)
    with k.ink("#140d08", rough=0.2):
        ball(k, 0.012, -0.3, -0.042, 0.565, 0.8, 6), ball(k, 0.01, -0.335, 0.0, 0.595, 1, 6), ball(k, 0.01, -0.265, 0.0, 0.595, 1, 6)
    for i in range(3):
        x = -0.38 + 0.25 * i
        with k.ink(["#c8231f", "#2d62a3", "#3b8a4a"][i], rough=0.4):
            k.box(0.19, 0.1, 0.07, x, -0.17, 0.045), k.box(0.08, 0.09, 0.08, x + 0.045, -0.17, 0.115) if i == 0 else k.box(0.15, 0.08, 0.04, x, -0.17, 0.115)
        with k.ink("#e6b52c"):
            for s in (-0.055, 0.055):
                with k.at(x + s, -0.225, 0.035, pitch=90):
                    k.lathe([(0.034, 0), (0.034, 0.012), (0, 0.012)], 14)
    for i, (x, z) in enumerate(((0.27, 0), (0.37, 0), (0.47, 0), (0.32, 0.09), (0.42, 0.09), (0.37, 0.18))):
        with k.ink(WRAPS[(i * 3) % 14], rough=0.5):
            k.box(0.088, 0.088, 0.088, x, -0.15, z)
    with k.ink("#d9a0b8", rough=0.9):
        k.lathe([(0.09, 0), (0.04, 0.16), (0.045, 0.2), (0.02, 0.24)], 14, 0.12, 0.1, 0.26)
    with k.ink("#f0c9a8"):
        ball(k, 0.052, 0.12, 0.1, 0.54, 1.05, 10)
    with k.ink("#7a4a1e", rough=0.9):
        soft(k, 0.13, 0.12, 0.09, 0.12, 0.12, 0.54, 0.8, 10)
    with k.ink("#4d8ac2", rough=0.4):
        ball(k, 0.1, 0.4, 0.12, 0.36, 1, 16)
    with k.ink("#f2e9d2", rough=0.4):
        soft(k, 0.205, 0.205, 0.05, 0.4, 0.12, 0.335, 1.0, 12)


@thing("armchair_front", 105, paint=True, **NEAR)
def armchair_front(k):
    """An armchair, a lamp on a long foot, a small table with a vase."""
    with k.at(-0.22, 0.05, 0, yaw=14):
        with k.ink("A", rough=0.9):
            soft(k, 0.72, 0.66, 0.2, 0, 0, 0.2, 0.25), soft(k, 0.5, 0.52, 0.14, 0, -0.05, 0.36, 0.35)
            with k.at(0, 0.27, 0.36, pitch=-12):
                soft(k, 0.7, 0.16, 0.56, 0, 0, 0, 0.3)
            for s in (-1, 1):
                soft(k, 0.13, 0.62, 0.3, s * 0.32, -0.02, 0.33, 0.3)
        with k.ink("B0.7", rough=0.4):
            for a in (-1, 1):
                for b in (-1, 1):
                    k.lathe([(0.014, 0), (0.024, 0.2)], 8, a * 0.28, b * 0.24)
    with k.ink("C0.2", rough=0.3):
        k.lathe([(0.14, 0), (0.14, 0.02), (0.012, 0.035), (0.012, 1.3)], 16, 0.4, 0.2)
    with k.ink("C1.0", rough=0.9):
        k.lathe([(0.2, 1.22), (0.13, 1.5)], 24, 0.4, 0.2)
    with k.ink("B", rough=0.4):
        k.lathe([(0.2, 0.44), (0.21, 0.45), (0.21, 0.465), (0, 0.468)], 22, 0.42, -0.12), k.lathe([(0.12, 0), (0.12, 0.015), (0.02, 0.03), (0.02, 0.44)], 14, 0.42, -0.12)
    vase(k, 0.42, -0.12, 0.468, "C0.9", colours=("A0.9", "C0.95"), leaf="B0.6")


# ---- paper ----
@thing("sheets_front", USUAL, **NEAR)
def sheets_front(k):
    """Sheets with pictures on wires, as estate agents and travel agencies hang them."""
    for i in range(4):
        for j in range(4):
            x, z = -0.42 + 0.28 * i, 0.08 + 0.33 * j
            im = P.painting(56, 36, i * 7 + j, 0)
            sheet = np.full((78, 60, 3), 246, np.uint8)
            sheet[4:4 + min(36, im.shape[0]), 2:2 + min(56, im.shape[1])] = im[:36, :56]
            sheet[44:49, 4:44] = (190, 40, 35) if (i + j) % 3 else (40, 90, 150)
            for q in range(53, 74, 4):
                sheet[q:q + 2, 4:4 + int(30 + 24 * k.rng.random())] = 120
            k.card(0.24, 0.31, x, 0, z, sheet, rough=0.4)
    with k.ink("#9a9c9e", rough=0.3):
        for i in range(4):
            for s in (-0.115, 0.115):
                k.tube([(-0.42 + 0.28 * i + s, 0.004, 0), (-0.42 + 0.28 * i + s, 0.004, 1.5)], 0.0018, 4)


@thing("stand_front", USUAL, **NEAR)
def stand_front(k):
    """A tall advertising stand of an office or a surgery, a leaflet holder beside it."""
    im = P.poster(80, 180, 33, 2)
    with k.ink("#a9acae", rough=0.3):
        k.box(0.72, 0.2, 0.06, -0.16, 0, 0)
    k.card(0.68, 1.55, -0.16, 0, 0.06, im, rough=0.5)
    with k.ink("#dfe7e8", rough=0.1):
        k.box(0.3, 0.02, 0.75, 0.42, 0.05, 0.1)
    for j in range(3):
        for i in range(2):
            k.card(0.11, 0.2, 0.35 + 0.13 * i, 0.03 - 0.02 * (j == 0), 0.12 + 0.24 * j, P.cover(20, 36, 40 + i + 2 * j), rough=0.3)


@thing("office_front", USUAL, paint=True, **NEAR)
def office_front(k):
    """Binders and a plant on a low cupboard, with their backs to the street."""
    with k.ink("B", rough=0.5):
        k.box(1.2, 0.36, 0.45, 0, 0.05, 0)
    x = -0.55
    while x < 0.1:
        with k.ink(k.some("A", "C0.85", "C0.3", "A0.7"), rough=0.5):
            k.box(0.072, 0.27, 0.32, x + 0.036, 0.05, 0.45)
        with k.ink("C0.95"):
            k.box(0.045, 0.002, 0.1, x + 0.036, -0.087, 0.6, bottom=True)
        x += 0.076
    with k.ink("C0.9", rough=0.3):
        k.lathe([(0.07, 0), (0.1, 0.16), (0.09, 0.16), (0, 0.15)], 16, 0.38, 0.02, 0.45)
    with k.ink("B0.75", rough=0.5):
        leaves(k, 0.38, 0.02, 0.66, 60, 0.17, 0.12, 0.8)


# ---- paper, repairs, tailors, things for the household ----
def copybook(k, x, y, z, w, ink):
    with k.at(x, y, z, pitch=-12):
        with k.ink(ink, rough=0.5):
            k.box(w, 0.012, w * 1.4)
        with k.ink(WHITE, rough=0.7):
            k.box(w * 0.6, 0.003, w * 0.32, 0, -0.008, w * 0.85, bottom=True)


@thing("paper_front", USUAL, **NEAR)
def paper_front(k):
    """A stationer's window: copybooks on two steps, pencils in cups, a globe, a school bag, rolls of wrapping paper."""
    step(k, 1.14, 0.22, 0.08, 0, -0.18, 0, "#e9e4d8"), step(k, 1.14, 0.24, 0.36, 0, 0.1, 0, "#e9e4d8")
    for x0, x1, y, z in ((-0.54, 0.1, 0.04, 0.36), (-0.54, -0.1, -0.2, 0.08)):
        x = x0
        while x < x1:
            w = k.between(0.13, 0.17)
            copybook(k, x + w / 2, y, z, w, k.some(*WRAPS))
            x += w + k.between(0.012, 0.03)
    for i in range(3):                                             # pencils
        x, y, z = -0.02 + 0.11 * i, -0.19, 0.08
        with k.ink(["#2d62a3", "#26282b", "#c8231f"][i], rough=0.4):
            k.lathe([(0.036, 0), (0.038, 0.1), (0.034, 0.1), (0, 0.09)], 14, x, y, z)
        for _ in range(9):
            a, q = k.between(0, 6.28), k.between(0.3, 1.0)
            with k.ink(k.some(*WRAPS), rough=0.4):
                k.tube([(x + 0.012 * math.cos(a), y + 0.012 * math.sin(a), z + 0.02), (x + 0.034 * q * math.cos(a), y + 0.034 * q * math.sin(a), z + k.between(0.16, 0.2))], 0.0042, 5)
    with k.ink("#3f7fb5", rough=0.3):                               # globe
        ball(k, 0.105, 0.27, 0.08, 0.42, 1, 14)
    for a, b, r in ((-1.9, 0.5, 0.045), (-1.3, 0.1, 0.05), (-1.2, -0.5, 0.035), (-2.3, -0.2, 0.03), (-0.7, 0.6, 0.04)):
        with k.ink("#6d9a4f", rough=0.5):
            ball(k, r, 0.27 + 0.068 * math.cos(b) * math.cos(a), 0.08 + 0.068 * math.cos(b) * math.sin(a), 0.525 + 0.068 * math.sin(b) - r, 1, 8)
    with k.ink(BRASS, rough=0.3, metal=1.0):
        k.lathe([(0.07, 0), (0.07, 0.012), (0.012, 0.02), (0.012, 0.06)], 16, 0.27, 0.08, 0.36), k.tube([(0.27, 0.08, 0.64), (0.35, 0.08, 0.6), (0.387, 0.08, 0.525), (0.35, 0.08, 0.45), (0.27, 0.08, 0.41)], 0.005, 6)
    with k.ink("#b8341f", rough=0.7):                               # school bag
        soft(k, 0.32, 0.16, 0.38, 0.45, -0.14, 0.08, 0.3), soft(k, 0.25, 0.08, 0.17, 0.45, -0.22, 0.11, 0.3)
    with k.ink("#e6b52c", rough=0.5):
        k.box(0.3, 0.004, 0.02, 0.45, -0.222, 0.36), k.tube([(0.4, -0.14, 0.45), (0.41, -0.14, 0.5), (0.49, -0.14, 0.5), (0.5, -0.14, 0.45)], 0.009, 6)
    for i in range(6):                                              # rolls of paper behind
        with k.ink(WRAPS[(5 * i + 2) % len(WRAPS)], rough=0.35):
            k.beam((0.4 + 0.035 * i, 0.16, 0.36), (0.38 + 0.045 * i, 0.19, 0.95 + 0.03 * (i % 3)), 0.042)


KEYS = ["#d9b04a", "#d3d6d8", "#e6dcb4", "#bfc3c6"]


def key(k, x, y, z, ink, size=1.0, turn=0.0):
    """A key that hangs from its ring, seen flat."""
    with k.at(x, y, z, yaw=turn), k.ink(ink, rough=0.4):
        with k.at(0, 0, 0, pitch=90):
            k.lathe([(0.012 * size, 0), (0.012 * size, 0.003)], 9), k.lathe([(0, 0.003), (0.012 * size, 0.003)], 9)
        k.box(0.007 * size, 0.003, 0.034 * size, 0, 0, -0.045 * size, bottom=True), k.box(0.006 * size, 0.003, 0.014 * size, 0.005 * size, 0, -0.043 * size, bottom=True)


@thing("repair_front", FINE, **NEAR)
def repair_front(k):
    """A cobbler who also cuts keys: mended shoes in pairs, tins of polish, soles, a board full of keys."""
    step(k, 0.72, 0.24, 0.1, -0.2, -0.16, 0, "#c9b28a"), step(k, 0.72, 0.26, 0.38, -0.2, 0.1, 0, "#c9b28a")
    for x, y, z, ink, boot in ((-0.44, -0.16, 0.1, "#3a2418", False), (-0.18, -0.16, 0.1, "#1b1b1d", False), (-0.42, 0.1, 0.38, "#6b3a20", True), (-0.14, 0.1, 0.38, "#7c2f35", False)):
        for s in (-0.052, 0.052):
            shoe(k, x + s, y, z, 14 if s < 0 else 8, ink, boot=boot)
    for q, n in enumerate((4, 3, 2)):                               # polish
        for i in range(n):
            with k.ink(["#26282b", "#6b3a20", "#b8341f", "#2d62a3"][(i + q) % 4], rough=0.3, metal=0.5):
                k.lathe([(0.034, 0), (0.036, 0.004), (0.036, 0.026), (0.033, 0.03), (0, 0.03)], 16, 0.07 + (i - (n - 1) / 2) * 0.076, -0.17, 0.1 + 0.031 * q)
    with k.ink("#3d2c1c", rough=0.6), k.at(0.42, 0.02, 0, pitch=-6):  # keys
        k.box(0.42, 0.02, 0.86)
    for i in range(9):
        for j in range(9):
            t = 0.12 + 0.085 * j
            key(k, 0.42 + (i - 4) * 0.043, 0.006 + 0.105 * t, t + 0.05, k.some(*KEYS), 1.1, k.between(-14, 14))
    with k.ink("#1d1712", rough=0.9):                               # soles
        for i, x in enumerate((0.3, 0.42, 0.54)):
            with k.at(x, -0.2, 0.0, pitch=70, yaw=6 * i - 6):
                soft(k, 0.085, 0.012, 0.27, 0, 0, 0, 0.6)


@thing("sewing_front", FINE, **NEAR)
def sewing_front(k):
    """A tailor's window: an old sewing machine with a piece of cloth, a bust with a tape measure, reels of thread."""
    with k.ink("#7a4a2a", rough=0.4):
        k.box(0.62, 0.34, 0.42, -0.24, 0.05, 0), k.box(0.46, 0.2, 0.05, -0.24, 0.02, 0.42)
    with k.ink("#141416", rough=0.12):                               # machine
        k.box(0.42, 0.15, 0.03, -0.24, 0.02, 0.47), soft(k, 0.09, 0.1, 0.22, -0.09, 0.02, 0.49, 0.3), soft(k, 0.38, 0.085, 0.085, -0.22, 0.02, 0.655, 0.3), soft(k, 0.075, 0.09, 0.16, -0.38, 0.02, 0.57, 0.35)
        with k.at(-0.02, 0.02, 0.68, yaw=90, pitch=90):
            k.lathe([(0.04, 0), (0.072, 0.004), (0.072, 0.02), (0.05, 0.026), (0, 0.026)], 22)
    with k.ink(BRASS, rough=0.3, metal=1.0):
        k.box(0.24, 0.002, 0.012, -0.24, -0.0235, 0.692), k.tube([(-0.38, 0.0, 0.58), (-0.38, 0.0, 0.5)], 0.003, 5), k.lathe([(0.012, 0), (0.012, 0.05), (0, 0.05)], 8, -0.2, 0.02, 0.74)
    with k.ink("#a8485a", rough=0.95):                               # cloth that runs through it and falls over the edge
        k.mesh([[-0.52, -0.1, 0.507], [-0.24, -0.1, 0.507], [-0.24, 0.12, 0.507], [-0.52, 0.12, 0.507], [-0.55, -0.14, 0.2], [-0.27, -0.13, 0.16]], [[0, 1, 2], [0, 2, 3], [4, 5, 1], [4, 1, 0]])
    with k.ink("#d8cbb0", rough=0.95):                               # bust
        k.lathe([(0.02, 0.6), (0.15, 0.62), (0.165, 0.7), (0.145, 0.82), (0.12, 0.93), (0.15, 1.05), (0.16, 1.13), (0.13, 1.22), (0.06, 1.27), (0.048, 1.33)], 28, 0.33, 0.05)
    with k.ink("#5b3a22", rough=0.4):
        k.lathe([(0.05, 1.33), (0.02, 1.36), (0.018, 1.4), (0, 1.41)], 14, 0.33, 0.05), k.lathe([(0.018, 0.04), (0.018, 0.62)], 10, 0.33, 0.05), k.lathe([(0.15, 0), (0.15, 0.02), (0.03, 0.05), (0, 0.05)], 20, 0.33, 0.05)
    with k.ink("#e6c52c", rough=0.6):                                # tape
        k.tube([(0.25, -0.1, 0.86), (0.265, -0.105, 1.0), (0.28, -0.08, 1.2), (0.33, 0.0, 1.285), (0.38, -0.08, 1.2), (0.4, -0.115, 1.05), (0.41, -0.125, 0.78)], 0.008, 5)
    for j in range(3):                                               # reels
        for i in range(7 - j):
            x, z = -0.5 + 0.05 * i + 0.025 * j, 0.0 + 0.062 * j
            with k.ink(k.some(*WRAPS), rough=0.6):
                k.lathe([(0.017, 0.006), (0.017, 0.05)], 10, x, -0.22, z)
            with k.ink("#d6b98a", rough=0.6):
                k.lathe([(0.021, 0), (0.021, 0.006), (0, 0.006)], 10, x, -0.22, z), k.lathe([(0.021, 0.05), (0.021, 0.056), (0, 0.056)], 10, x, -0.22, z)


@thing("household_front", USUAL, **NEAR)
def household_front(k):
    """Things for the household: enamel pots, buckets, basins, brooms and a string of clothes pegs."""
    z = 0.0
    for r, h, ink in ((0.17, 0.2, "#2d5a96"), (0.145, 0.17, "#ece8dc"), (0.12, 0.14, "#b8341f")):         # pots, one on the other
        with k.ink(ink, rough=0.12):
            k.lathe([(r * 0.95, 0), (r, 0.015), (r, h), (r * 1.04, h + 0.004), (r * 0.6, h + 0.035), (0, h + 0.045)], 26, -0.4, 0.0, z)
        with k.ink("#1b1b1d", rough=0.3):
            k.lathe([(0.012, h + 0.04), (0.02, h + 0.06), (0, h + 0.065)], 10, -0.4, 0.0, z)
            for s in (-1, 1):
                k.tube([(-0.4 + s * r, 0, z + h * 0.8), (-0.4 + s * (r + 0.035), 0, z + h * 0.78), (-0.4 + s * r, 0, z + h * 0.65)], 0.007, 6)
        z += h + 0.045
    for i, ink in enumerate(("#d08a2a", "#c8231f", "#3b8a4a")):       # buckets, one in the other
        with k.ink(ink, rough=0.3):
            k.lathe([(0.105, 0), (0.14, 0.25), (0.15, 0.25), (0.15, 0.265), (0.135, 0.265), (0, 0.2)], 24, -0.05, -0.02, 0.05 * i)
    with k.ink(STEEL, rough=0.3, metal=1.0):
        k.tube([(-0.195, -0.02, 0.36), (-0.15, -0.06, 0.46), (-0.05, -0.08, 0.5), (0.05, -0.06, 0.46), (0.095, -0.02, 0.36)], 0.004, 5)
    for x, y, r, ink in ((0.2, 0.18, 0.24, "#4aa3b8"), (0.42, 0.12, 0.2, "#e6d9b8")):                      # basins that lean on the wall
        with k.at(x, y, r, pitch=80), k.ink(ink, rough=0.3):
            k.lathe([(r * 0.7, -0.1), (r, 0), (r * 1.05, 0), (r * 0.98, -0.01), (r * 0.68, -0.09), (0, -0.09)], 28)
    for x, lean, h, w, ink, back in ((0.16, -0.03, 1.02, 0.17, "#c8231f", "#e6b52c"), (0.38, 0.0, 1.26, 0.2, "#d6b06a", "#7a4a2a"), (0.55, 0.03, 1.1, 0.15, "#2d62a3", "#ece8dc")):      # brooms, their heads up
        with k.ink("#c9a878", rough=0.5):
            k.tube([(x, 0.0, 0), (x + lean, 0.12, h)], 0.012, 7)
        with k.at(x + lean, 0.12, h, roll=-8 * lean / 0.03):
            with k.ink(back, rough=0.6):
                k.box(w, 0.05, 0.035)
            with k.ink(ink, rough=0.95):
                k.box(w * 1.05, 0.06, 0.11, 0, 0, 0.035)
    step(k, 0.34, 0.2, 0.1, 0.36, -0.16, 0, "#e9e4d8")
    stock(k, 0.2, 0.52, -0.16, 0.1, 0.26, ("bottle", "box"), 0.12)
