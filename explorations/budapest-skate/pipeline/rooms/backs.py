"""What stands and hangs at the back wall, 3.5 to 6 m behind the glass.  y = 0 is the wall; what has no wall behind it in the picture shows the paint of the room.  Shelves of shops use the gondolas of middles.py a second time, larger."""
import math

import numpy as np

import prints as P
from fronts import CRUST, FRUIT, KEYS, LEATHER, key, loaf, sausage, shoe, spectacles
from parts import BLACK, BRASS, CLOTHES, CREAM, STEEL, WHITE, WRAPS, ball, book, bottle, cup, folded, frame, garment, leaves, packet, plate, pot_plant, shelves, siphon, soft, spines, stock, tumbler, wineglass
from thing import thing

HERE = dict(distance=9.0, eye=1.6)
USUAL = 78                                                         # texels per metre
DRINKS = ["#1d3a22", "#c98a2b", "#7a2a1c", "#d9b45a", "#e4e9ea", "#3b6b3a", "#a8431f", "#2d3f6b", "#c9b56a", "#5b2430"]


def glowing_board(k, w, d, z, x=0, y=-0.12, ink="#cfe3ec", bright=1.3):
    """A shelf of milk glass lit from inside, as behind many bars."""
    with k.ink(ink, kind="light", bright=bright):
        k.box(w, d, 0.02, x, y, z - 0.02, bottom=True)


@thing("back_bar", USUAL, glow=0.45, **HERE)
def back_bar(k):
    """The wall behind a bar: dark wood, a mirror, bottles on lit shelves, glasses that hang, a coffee machine."""
    wood = "#3b2618"
    with k.ink(wood, rough=0.4):
        k.box(2.5, 0.42, 0.92, 0, -0.2), k.box(2.5, 0.3, 0.12, 0, -0.14, 2.2)
        for x in (-1.22, -0.41, 0.41, 1.22):
            k.box(0.07, 0.26, 1.3, x, -0.13, 0.92)
        for i in range(6):
            k.box(0.36, 0.02, 0.66, -1.03 + 0.412 * i, -0.415, 0.14)
    with k.ink("#5a3a22", rough=0.35):
        k.box(2.56, 0.48, 0.05, 0, -0.22, 0.92)
    with k.ink("#8f9a9c", rough=0.05, metal=1.0):
        k.box(2.4, 0.01, 1.22, 0, -0.01, 0.98)
    for x in (-0.815, 0.0, 0.815):
        for i, z in enumerate((1.32, 1.66, 1.98)):
            if x == 0.0 and i == 0:
                continue
            glowing_board(k, 0.72, 0.2, z, x, bright=1.5 if i else 1.1)
            for q in np.linspace(x - 0.31, x + 0.31, 9):
                if k.rng.random() < 0.92 and i < 2:
                    bottle(k, q + k.between(-0.01, 0.01), -0.12, z, k.between(0.23, 0.31), k.between(0.03, 0.04), k.some(*DRINKS), k.some(CREAM, WHITE, "#22242a", "#c9a24a", None), k.some("#c9a24a", BLACK, "#a83232"), 0.0)
                elif i == 2:
                    wineglass(k, q, -0.12, z, 0.17, "#f4f8f8")
    with k.ink("#c9ccce", rough=0.2, metal=1.0):
        k.box(0.62, 0.34, 0.36, 0, -0.24, 1.0)
    with k.ink("#26282b", rough=0.3):
        k.box(0.5, 0.05, 0.14, 0, -0.42, 1.1)
        for x in (-0.14, 0.02, 0.18):
            k.box(0.05, 0.14, 0.05, x, -0.45, 1.17)
    for x in np.linspace(-0.24, 0.24, 6):
        cup(k, x, -0.24, 1.36)


@thing("back_cafe", USUAL, seed=6, **HERE)
def back_cafe(k):
    """The wall behind the counter of a cafe or a cukraszda: black boards with chalk above, shelves with cups and bags of coffee, white tiles, a large coffee machine with its mills."""
    for x, title, w in ((-0.86, "KÁVÉ", 0.72), (0.0, "SÜTEMÉNY", 0.84), (0.86, "TEA - ITAL", 0.72)):
        b = P.board(int(w * 100), 56, title, len(title), rows=5)
        k.card(w, 0.56, x, -0.02, 1.98, b), frame(k, w + 0.05, 0.61, x, -0.01, 1.955, b, "#8a6238", 0.03)
    with k.ink("#f1efe8", rough=0.15, pattern="tiles", size=(0.12, 0.06), colour2="#cfcac0"):
        k.box(2.5, 0.015, 0.42, 0, -0.008, 0.95)
    with k.ink("#a87a48", rough=0.45, pattern="grain_u", size=(1, 1), colour2="#8a6238"):
        k.box(2.5, 0.46, 0.9, 0, -0.23, 0.0), k.box(2.44, 0.2, 0.03, 0, -0.1, 1.4, bottom=True), k.box(2.44, 0.2, 0.03, 0, -0.1, 1.68, bottom=True)
    with k.ink("#e4e1d8", rough=0.25):
        k.box(2.54, 0.5, 0.04, 0, -0.24, 0.91)
    for i, x in enumerate(np.linspace(-1.12, 1.12, 21)):
        if k.rng.random() < 0.9:
            cup(k, x, -0.1, 1.43 + 0.065 * (i % 2)), cup(k, x, -0.1, 1.43)
    x = -1.12
    while x < 1.1:                                                  # bags of coffee, tins of tea, a plant
        if k.rng.random() < 0.12:
            pot_plant(k, x + 0.04, -0.1, 1.71, 0.2, "#e9e4da", "#4d7a45", "bush", 0.045)
        else:
            packet(k, 0.095, 0.07, k.between(0.14, 0.2), x, -0.1, 1.71)
        x += k.between(0.11, 0.17)
    with k.ink("#c9ccce", rough=0.2, metal=1.0):
        k.box(0.86, 0.42, 0.36, -0.35, -0.26, 1.02), k.box(0.9, 0.44, 0.04, -0.35, -0.26, 1.38)
    with k.ink("#26282b", rough=0.3):
        k.box(0.86, 0.44, 0.05, -0.35, -0.26, 0.95)
        for q in (-0.62, -0.35, -0.08):
            k.box(0.06, 0.16, 0.06, q, -0.5, 1.2)
        for q in (0.3, 0.52):
            k.box(0.17, 0.24, 0.34, q, -0.24, 0.95), k.lathe([(0.05, 0), (0.09, 0.2), (0.09, 0.22), (0, 0.22)], 14, q, -0.24, 1.29)
    for q in np.linspace(-0.7, 0.0, 8):
        cup(k, q, -0.26, 1.42)


@thing("back_drinks", USUAL, glow=0.3, seed=2, **HERE)
def back_drinks(k):
    """An old beer house: open wooden shelves with bottles and mugs, a chalk board, a tap, a television in the corner."""
    with k.ink("#5b3a20", rough=0.5, pattern="grain_u", size=(1, 1), colour2="#452a16"):
        k.box(2.4, 0.4, 0.95, 0, -0.2)
        for z in (1.35, 1.68, 2.0):
            k.box(1.55, 0.2, 0.03, -0.42, -0.1, z - 0.03, bottom=True)
        for x in (-1.2, -0.42, 0.36):
            k.box(0.035, 0.2, 1.1, x, -0.1, 0.95)
    for z in (0.97, 1.35, 1.68):
        x = -1.13
        while x < 0.3:
            if abs(x + 0.42) > 0.05:
                if z == 1.68 and x < -0.45:                         # mugs
                    with k.ink("#f2f6f6", rough=0.05):
                        k.lathe([(0.04, 0), (0.042, 0.13), (0.036, 0.13), (0.034, 0.01)], 10, x, -0.1, z)
                else:
                    bottle(k, x, -0.1, z, k.between(0.23, 0.3), k.between(0.031, 0.04), k.some(*DRINKS), k.some(CREAM, WHITE, "#c9a24a", None), k.some("#c9a24a", BLACK, "#a83232"))
            x += k.between(0.085, 0.115)
    k.card(0.62, 0.86, 0.8, -0.02, 1.0, P.board(62, 86, "SÖRÖK", 4, rows=8)), frame(k, 0.68, 0.92, 0.8, -0.01, 0.97, P.board(62, 86, "SÖRÖK", 4, rows=8), "#5b3a20", 0.04)
    with k.ink("#17181a", rough=0.3):
        k.box(0.66, 0.05, 0.4, 0.82, -0.16, 2.0)
    k.card(0.61, 0.35, 0.82, -0.187, 2.025, P.screen(60, 34, 2, 2), kind="light", bright=0.9)


@thing("back_etkezde", USUAL, **HERE)
def back_etkezde(k):
    """The wall of a traditional etkezde: a serving hatch with light behind it, old photographs in frames, a row of coat hooks, a shelf with soda siphons, a board with the menu of the day."""
    with k.ink("#f3e4bd", kind="light", bright=1.15):               # the kitchen behind the hatch
        k.box(0.86, 0.01, 0.78, -0.66, 0.0, 1.08)
    with k.ink("#6b4426", rough=0.5):
        for s in (-1, 1):
            k.box(0.07, 0.07, 0.9, -0.66 + s * 0.46, -0.03, 1.02)
        k.box(1.0, 0.07, 0.07, -0.66, -0.03, 1.86), k.box(1.08, 0.26, 0.05, -0.66, -0.12, 1.02)
    with k.ink("#c9ccce", rough=0.25, metal=1.0):
        for x, r, h in ((-0.92, 0.11, 0.16), (-0.66, 0.13, 0.2), (-0.4, 0.1, 0.14)):
            k.lathe([(r * 0.92, 0), (r, 0.02), (r, h), (r * 1.06, h), (r * 0.95, h - 0.01), (0, h - 0.02)], 18, x, -0.1, 1.07)
    k.card(0.52, 0.74, 0.12, -0.012, 1.16, P.board(52, 74, "NAPI MENÜ", 5, rows=7)), frame(k, 0.58, 0.8, 0.12, -0.01, 1.13, P.board(52, 74, "NAPI MENÜ", 5, rows=7), "#6b4426", 0.035)
    for x, z, w, h, s, q in ((0.62, 1.62, 0.34, 0.26, 3, 4), (0.98, 1.52, 0.26, 0.34, 7, 4), (0.58, 1.27, 0.26, 0.28, 11, 0), (0.95, 1.2, 0.3, 0.25, 2, 1)):
        frame(k, w, h, x, -0.01, z, P.painting(int(w * 110), int(h * 110), s, q), k.some("#3a2415", "#8a6a35", "#1f1a17"), 0.03, "#efe6d2" if q == 4 else None)
    with k.ink("#6b4426", rough=0.5):                               # a shelf with siphons
        k.box(1.05, 0.17, 0.03, 0.68, -0.09, 1.97)
    for x, c in ((0.3, "#5d8a9a"), (0.44, "#8fa9ad"), (0.58, "#5b8f6a"), (0.72, "#5d8a9a")):
        siphon(k, x, -0.09, 2.0, c, STEEL)
    plate(k, 0.98, -0.08, 2.0, 0.09, "#d9c08a")
    with k.at(1.08, -0.05, 2.02, pitch=76):
        plate(k, 0, 0.09, 0, 0.1, "#f1ece0")


@thing("back_coats", USUAL, seed=3, **HERE)
def back_coats(k):
    """Coat hooks with coats and a hat, a large mirror, two pictures: the other wall of an old restaurant."""
    with k.ink("#6b4426", rough=0.5):
        k.box(1.1, 0.03, 0.12, -0.6, -0.015, 1.66)
    for i, x in enumerate((-1.05, -0.86, -0.62, -0.4, -0.18)):
        with k.ink(BRASS, rough=0.3, metal=1.0):
            k.tube([(x, -0.03, 1.72), (x, -0.09, 1.7), (x, -0.1, 1.74)], 0.008, 5)
        if i in (0, 2, 3):
            with k.ink(["#3b3f4a", "", "#6b4a35", "#7b2f36"][i], rough=0.95):
                k.lathe([(0.03, 0), (0.1, -0.1), (0.15, -0.45), (0.17, -0.85), (0.12, -0.86), (0, -0.8)], 14, x, -0.1, 1.7)
    with k.ink("#2b2622", rough=0.9):
        k.lathe([(0.15, 0), (0.15, 0.012), (0.09, 0.02), (0.085, 0.1), (0, 0.11)], 16, -0.86, -0.12, 1.72)
    frame(k, 0.78, 1.05, 0.42, -0.012, 1.05, P.canvas(20, 27, "#8d9698")[0], "#a88343", 0.06)
    for x, z, w, h, s, q in ((0.98, 1.6, 0.26, 0.34, 5, 2), (0.98, 1.2, 0.3, 0.24, 9, 0)):
        frame(k, w, h, x, -0.01, z, P.painting(int(w * 110), int(h * 110), s, q), "#5b3a20", 0.03)


@thing("back_pictures", USUAL, seed=4, **HERE)
def back_pictures(k):
    """A wall full of paintings in gold frames."""
    for x, z, w, h, s, q in ((-0.78, 1.42, 0.8, 0.58, 1, 0), (0.02, 1.5, 0.56, 0.7, 4, 2), (0.72, 1.62, 0.66, 0.48, 7, 0), (0.62, 1.12, 0.42, 0.4, 3, 1), (1.02, 1.1, 0.3, 0.4, 6, 2), (-1.0, 0.92, 0.36, 0.42, 8, 2), (-0.55, 0.95, 0.46, 0.36, 5, 1), (0.05, 0.92, 0.58, 0.46, 12, 0)):
        frame(k, w, h, x, -0.015, z, P.painting(int(w * 110), int(h * 110), s, q), k.some("#a88343", "#8a6a35", "#4b3320", "#b99a55"), 0.055 if w > 0.5 else 0.04)


@thing("back_menu", USUAL, glow=0.5, **HERE)
def back_menu(k):
    """A quick kitchen: lit boards with pictures of the dishes, a steel hatch, a turning spit with meat."""
    for i, x in enumerate((-0.84, 0.0, 0.84)):
        im, d, w, h = P.canvas(80, 52, ["#b3261f", "#1d1f22", "#d98a1f"][i])
        rng = np.random.default_rng(i + 4)
        P.words(d, ["GYROS", "PIZZA", "ITALOK"][i], (w * 0.06, h * 0.05, w * 0.6, h * 0.24), "heavy", "#fff3d6")
        for q in range(4):
            a, b = w * (0.08 + 0.23 * q), h * 0.36
            d.ellipse((a, b, a + w * 0.19, b + w * 0.17), fill="#f4efe4"), d.ellipse((a + w * 0.03, b + w * 0.03, a + w * 0.16, b + w * 0.14), fill=str(rng.choice(["#a8562a", "#c98a35", "#7fa24a", "#c8452c"])))
        P.lines(d, rng, w * 0.08, h * 0.66, w * 0.95, h * 0.95, h * 0.09, "#fff3d6", (0.4, 0.7), 0.4, True)
        k.card(0.8, 0.52, x, -0.1, 1.86, P.small(im), kind="light", bright=1.0)
        with k.ink("#2b2d30", rough=0.4):
            k.box(0.83, 0.08, 0.56, x, -0.05, 1.84)
    with k.ink("#b4b8bb", rough=0.3):
        k.box(2.5, 0.03, 0.9, 0, -0.01, 0.92), k.box(2.5, 0.5, 0.05, 0, -0.27, 0.9), k.box(2.5, 0.48, 0.88, 0, -0.26, 0.02)
    with k.ink("#8a5230", rough=0.6, pattern="mottled", size=(0.05, 1), colour2="#5b2f18"):       # the spit
        k.lathe([(0.05, 0), (0.12, 0.06), (0.16, 0.3), (0.14, 0.48), (0.05, 0.54)], 18, -0.75, -0.3, 1.05)
    with k.ink("#c9ccce", rough=0.2, metal=1.0):
        k.lathe([(0.2, 0), (0.2, 0.03), (0, 0.03)], 18, -0.75, -0.3, 0.98), k.tube([(-0.75, -0.3, 0.95), (-0.75, -0.3, 1.72)], 0.012, 6)
    with k.ink("#ff7a2c", kind="light", bright=1.6):
        k.box(0.04, 0.05, 0.5, -0.5, -0.16, 1.08)
    for x, c in ((-0.05, "#7fa24a"), (0.22, "#cf2b1c"), (0.49, "#e9e4da"), (0.76, "#a8562a"), (1.03, "#e0a92c")):
        with k.ink("#d5d8da", rough=0.2):
            k.box(0.25, 0.3, 0.1, x, -0.32, 0.95)
        with k.ink(c, rough=0.7):
            for _ in range(12):
                soft(k, 0.09, 0.09, 0.05, x + k.between(-0.07, 0.07), -0.32 + k.between(-0.09, 0.09), 1.04, 0.8, 6)


@thing("back_books", USUAL, seed=5, **HERE)
def back_books(k):
    """Bookshelves up to the ceiling."""
    zs = shelves(k, 2.4, 2.35, 0.26, 7, "#6b4426", y=-0.13)
    with k.ink("#5b3a20"):
        for x in (-0.6, 0.0, 0.6):
            k.box(0.03, 0.26, 2.35, x, -0.13)
    for z in zs:
        for q in range(4):
            x0 = -1.18 + 0.6 * q
            if k.rng.random() < 0.16:
                for x in (x0 + 0.1, x0 + 0.28, x0 + 0.46):
                    book(k, x, -0.18, z, 0.15, 0.23, 0.02)
            else:
                spines(k, x0, x0 + 0.56, -0.15, z, 0.28)


@thing("back_wine", USUAL, seed=2, **HERE)
def back_wine(k):
    """Racks in which bottles lie, their ends to the street, above them bottles that stand."""
    with k.ink("#6b4426", rough=0.5):
        k.box(2.4, 0.02, 2.2, 0, 0.0)
        for i in range(5):
            k.box(0.03, 0.34, 2.2, -1.2 + 0.6 * i, -0.17)
        for z in (0.0, 0.75, 1.5, 1.86, 2.2):
            k.box(2.43, 0.34, 0.03, 0, -0.17, z)
        for i in range(4):
            for z in (0.03, 0.78):
                x = -1.2 + 0.6 * i
                k.beam((x, -0.33, z), (x + 0.6, -0.33, z + 0.72), 0.02), k.beam((x + 0.6, -0.33, z), (x, -0.33, z + 0.72), 0.02)
    for i in range(4):
        for z in (0.03, 0.78):
            for a in range(6):
                for b in range(7):
                    x, y = -1.2 + 0.6 * i + 0.05 + 0.1 * a, z + 0.06 + 0.1 * b
                    if abs(abs(x + 0.9 - 0.6 * i) - abs(y - z - 0.36) * 0.83) > 0.035 and k.rng.random() < 0.88:
                        with k.at(x, -0.24, y, pitch=90), k.ink(k.some("#26402a", "#3a1a1e", "#26402a", "#6b6a35"), rough=0.2):
                            k.lathe([(0.016, 0.07), (0.018, 0.0), (0.04, -0.06)], 8)
                        with k.at(x, -0.24, y, pitch=90), k.ink(k.some("#7a1f28", "#c9a24a", BLACK, "#7a1f28"), rough=0.3):
                            k.lathe([(0.0, 0.075), (0.017, 0.075), (0.018, 0.02)], 8)
    for z in (1.53, 1.89):
        for x in np.arange(-1.12, 1.14, 0.1):
            bottle(k, x, -0.18, z, 0.3, 0.037, k.some("#1b2f1e", "#3a1418", "#c9b56a", "#26402a"), k.some(CREAM, WHITE, "#d9c27a", "#7a1f28"))


@thing("back_shoes", USUAL, seed=2, **HERE)
def back_shoes(k):
    """Boards with shoes, lit from above, a few bags on the top one."""
    with k.ink("#efece6", rough=0.6):
        k.box(2.4, 0.02, 2.25, 0, 0)
    for i in range(6):
        z = 0.18 + 0.33 * i
        with k.ink("#c9a878", rough=0.4):
            k.box(2.4, 0.3, 0.03, 0, -0.15, z - 0.03, bottom=True)
        with k.ink("#fff4dc", kind="light", bright=1.4):
            k.box(2.36, 0.02, 0.012, 0, -0.28, z - 0.045, bottom=True)
        x = -1.08
        while x < 1.12:
            if i == 5:
                with k.ink(k.some(*LEATHER), rough=0.4):
                    soft(k, 0.3, 0.13, 0.22, x + 0.06, -0.14, z, 0.35, 8), k.tube([(x - 0.02, -0.14, z + 0.2), (x + 0.0, -0.14, z + 0.31), (x + 0.12, -0.14, z + 0.31), (x + 0.14, -0.14, z + 0.2)], 0.008, 5)
                x += k.between(0.36, 0.5)
            else:
                c, a, b = k.some(*LEATHER, "#e9e4da", "#d9b45a"), k.some(15, -15, 70), i == 0 and k.rng.random() < 0.7
                for s in (-0.055, 0.055):
                    shoe(k, x + s, -0.15, z, a, c, k.some(0, 0, 0.05), b)
                x += k.between(0.24, 0.3)


@thing("back_clothes", USUAL, seed=3, **HERE)
def back_clothes(k):
    """The wall of a clothes shop: shirts on a rail below, folded ones on boards, two dresses that hang, a curtain of the fitting room."""
    with k.ink("#c9a878", rough=0.5):
        for z in (1.28, 1.6, 1.92):
            k.box(0.95, 0.32, 0.03, -0.72, -0.16, z - 0.03, bottom=True)
        for x in (-1.2, -0.24):
            k.box(0.03, 0.32, 2.1, x, -0.16)
    for z in (1.28, 1.6):
        for x in (-1.02, -0.72, -0.42):
            folded(k, x, -0.15, z, int(k.rng.integers(2, 6)), 0.26, 0.24)
    with k.ink("#2a2b2e", rough=0.3):
        k.tube([(-1.18, -0.16, 1.12), (-0.26, -0.16, 1.12)], 0.012, 6), k.tube([(-0.15, -0.12, 2.0), (0.55, -0.12, 2.0)], 0.012, 6)
    x = -1.14
    while x < -0.3:
        c, l = k.some(*CLOTHES), k.between(0.6, 0.85)
        for _ in range(int(k.rng.integers(2, 5))):
            if x < -0.3:
                with k.ink(c, rough=0.95):
                    k.box(0.04, 0.26, l, x, -0.16, 1.07 - l, bottom=True)
            x += 0.05
    garment(k, 0.02, -0.12, 1.93, 0.4, 1.15, "#7b2f36", 0.25, wide=1.4), garment(k, 0.4, -0.12, 1.93, 0.42, 0.78, "#3c4a63", 0.5)
    with k.ink("#8d7b6a", rough=0.95, pattern="stripes", size=(0.1, 1), colour2="#6d5d4e"):
        k.box(0.5, 0.05, 2.05, 0.92, -0.05, 0.03)
    with k.ink(BRASS, rough=0.3):
        k.tube([(0.64, -0.06, 2.1), (1.2, -0.06, 2.1)], 0.014, 6)


@thing("back_bread", USUAL, seed=2, **HERE)
def back_bread(k):
    """Slanting shelves full of loaves, baskets with long bread, a price board above."""
    with k.ink("#8a5f38", rough=0.6, pattern="grain_v", size=(1, 1), colour2="#6d4827"):
        k.box(2.4, 0.03, 1.75, 0, -0.01, 0.75), k.box(2.4, 0.4, 0.78, 0, -0.2, 0)
        for x in (-1.2, -0.4, 0.4, 1.2):
            k.box(0.04, 0.34, 1.3, x, -0.17, 0.78)
    for i, z in enumerate((0.86, 1.24, 1.62)):
        with k.ink("#a87a48", rough=0.6):
            k.box(2.4, 0.33, 0.025, 0, -0.17, z - 0.025, bottom=True), k.box(2.4, 0.02, 0.05, 0, -0.33, z)
        for q in range(3):
            x0, kind = -1.17 + 0.8 * q, (i + q) % 3
            if kind == 0:
                for a in range(3):
                    loaf(k, x0 + 0.14 + 0.25 * a, -0.17, z, 0.24, 0.22, 0.16, k.between(-10, 10))
            elif kind == 1:
                for a in range(5):
                    loaf(k, x0 + 0.09 + 0.145 * a, -0.19, z, 0.25, 0.13, 0.12, 82 + k.between(-6, 6))
            else:
                for _ in range(22):
                    with k.ink(k.some(*CRUST), rough=0.6):
                        soft(k, 0.1, 0.08, 0.06, x0 + k.between(0.05, 0.7), -0.17 + k.between(-0.1, 0.1), z + k.between(0, 0.1), 0.8, 8)
    k.card(1.0, 0.36, -0.55, -0.03, 2.08, P.board(100, 36, "KENYÉR", 3, "#3a2a1c", rows=3)), k.card(1.0, 0.36, 0.55, -0.03, 2.08, P.board(100, 36, "PÉKSÜTI", 6, "#3a2a1c", rows=3))


@thing("back_tiles", USUAL, seed=2, **HERE)
def back_tiles(k):
    """A butcher's wall: white tiles, a rail with sausages and hams, a chopping block."""
    with k.ink("#eceeec", rough=0.2, pattern="tiles", size=(0.15, 0.15), colour2="#c3c8c6"):
        k.box(2.5, 0.02, 2.05, 0, 0, 0.0)
    with k.ink("#a83232", rough=0.3):
        k.box(2.5, 0.022, 0.07, 0, -0.001, 1.98)
    with k.ink(STEEL, rough=0.25, metal=1.0):
        k.tube([(-1.2, -0.14, 1.88), (1.2, -0.14, 1.88)], 0.014, 7)
    x = -1.12
    while x < 1.1:
        t = k.rng.random()
        if t < 0.55:
            for s in (-0.022, 0.022):
                sausage(k, x + s, -0.14, 1.87, k.between(0.4, 0.55), 0.02, k.some("#8a3324", "#7a2a1c", "#9c4a2a"), s * 1.5)
            x += 0.09
        elif t < 0.82:
            sausage(k, x + 0.03, -0.14, 1.83, k.between(0.42, 0.55), 0.04, k.some("#e3dccd", "#5a2a22", "#c9b9a0"))
            x += 0.12
        else:
            with k.ink("#9c5a38", rough=0.5):
                k.lathe([(0, -0.62), (0.08, -0.56), (0.115, -0.42), (0.095, -0.26), (0.035, -0.1), (0.02, 0)], 14, x + 0.12, -0.14, 1.85)
            x += 0.26
    with k.ink("#c9a878", rough=0.8):
        k.box(0.7, 0.4, 0.18, 0.65, -0.25, 0.72, bottom=True), k.box(0.55, 0.32, 0.72, 0.65, -0.25, 0)
    with k.ink("#a3262a", rough=0.4):
        soft(k, 0.3, 0.2, 0.09, 0.6, -0.25, 0.9, 0.7)
    k.card(0.9, 0.34, -0.6, -0.02, 1.02, P.board(90, 34, "HÚS", 2, "#7a1f22", "#f6efe0", "heavy", 3))


@thing("back_pharmacy", USUAL, glow=0.2, seed=3, **HERE)
def back_pharmacy(k):
    """White cupboards with many small drawers, above them boards with boxes and bottles, a green cross that shines."""
    with k.ink("#f1f3f1", rough=0.4):
        k.box(2.4, 0.4, 0.95, 0, -0.2), k.box(2.4, 0.02, 1.4, 0, 0, 0.95), k.box(2.4, 0.26, 0.05, 0, -0.13, 2.3)
        for x in (-1.2, -0.4, 0.4, 1.2):
            k.box(0.04, 0.24, 1.4, x, -0.12, 0.95)
        for z in (1.25, 1.55, 1.85, 2.12):
            k.box(2.4, 0.22, 0.02, 0, -0.12, z - 0.02, bottom=True)
    with k.ink("#c3c9c6", rough=0.4):
        for i in range(12):
            for j in range(5):
                k.box(0.17, 0.006, 0.13, -1.09 + 0.198 * i, -0.402, 0.12 + 0.16 * j)
    with k.ink("#2f8f5b", rough=0.3):
        for i in range(12):
            for j in range(5):
                k.box(0.04, 0.012, 0.015, -1.09 + 0.198 * i, -0.405, 0.2 + 0.16 * j)
    tones = ["#2f8f5b", "#3a7fc1", "#e08a2c", "#c8413a", "#8bbf4a", "#5aa7b5", "#8a5aa3"]
    for z in (0.97, 1.25, 1.55, 1.85):
        for q in range(3):
            if q == 1 and z > 1.2 and z < 1.9:
                continue
            x = -1.17 + 0.8 * q
            while x < -0.45 + 0.8 * q:
                w, h, c = k.between(0.05, 0.11), k.between(0.1, 0.2), k.some(*tones)
                with k.ink("#fbfbf9", rough=0.35):
                    k.box(w, 0.12, h, x + w / 2, -0.13, z)
                with k.ink(c, rough=0.35):
                    k.box(w * 1.01, 0.122, h * 0.35, x + w / 2, -0.13, z + h * 0.12, bottom=True)
                x += w + 0.006
    with k.ink("#4ad07f", kind="light", bright=1.2):
        k.box(0.13, 0.03, 0.42, 0, -0.08, 1.42), k.box(0.42, 0.03, 0.13, 0, -0.08, 1.565)


@thing("back_salon", USUAL, glow=0.35, seed=2, **HERE)
def back_salon(k):
    """Two places for the hair to be washed, mirrors with bulbs around them, bottles on boards."""
    for x in (-0.72, 0.72):
        with k.ink("#f2ece2", rough=0.4):
            k.box(0.74, 0.04, 1.15, x, -0.02, 0.95)
        with k.ink("#a9b4b6", rough=0.04, metal=1.0):
            k.box(0.56, 0.01, 0.95, x, -0.045, 1.05)
        with k.ink("#fff1d2", kind="light", bright=2.0):
            for i in range(5):
                for s in (-0.32, 0.32):
                    ball(k, 0.028, x + s, -0.06, 1.1 + 0.215 * i, 1, 8)
        with k.ink("#d9c3a5", rough=0.4):
            k.box(0.8, 0.3, 0.05, x, -0.15, 0.82)
        for q in np.linspace(-0.3, 0.3, 6):
            bottle(k, x + q, -0.14, 0.87, k.between(0.14, 0.22), 0.026, k.some("#20202a", "#e9e4da", "#b8425a", "#4d8a96", "#c9a24a"), None, "#d9d9d6", 0.12)
    with k.ink("#d9c3a5", rough=0.4):
        for z in (1.1, 1.42, 1.74):
            k.box(0.5, 0.2, 0.025, 0, -0.1, z - 0.025, bottom=True)
    for z in (1.1, 1.42, 1.74):
        for q in np.linspace(-0.2, 0.2, 6):
            bottle(k, q, -0.1, z, k.between(0.15, 0.24), 0.028, k.some("#20202a", "#e9e4da", "#b8425a", "#4d8a96", "#c9a24a"), None, k.some("#d9d9d6", BLACK), 0.12)
    im, d, w, h = P.canvas(50, 40, "#f4f0ea")
    P.words(d, "HAJ", (w * 0.1, h * 0.1, w * 0.9, h * 0.8), "script", "#7b2f36")
    k.card(0.5, 0.4, 0, -0.01, 1.98, P.small(im))


@thing("back_office", USUAL, seed=2, **HERE)
def back_office(k):
    """Cupboards with binders, a plan of the town, a clock, a door."""
    with k.ink("#d9d4c8", rough=0.5):
        k.box(1.5, 0.4, 0.8, -0.42, -0.2)
        for z in (0.8, 1.17, 1.54, 1.9):
            k.box(0.9, 0.32, 0.025, -0.72, -0.16, z - 0.025, bottom=True)
        for x in (-1.17, -0.27):
            k.box(0.025, 0.32, 1.12, x, -0.16, 0.8)
    with k.ink("#a9a498", rough=0.4):
        for x in (-0.92, -0.42, 0.08):
            k.box(0.012, 0.012, 0.7, x, -0.4, 0.06)
    for z in (0.8, 1.17, 1.54):
        x = -1.13
        while x < -0.35:
            with k.ink(k.some("#2d4a7a", "#22252a", "#2d4a7a", "#8a2f35", "#3b6b4a", "#d9d4c8"), rough=0.5):
                k.box(0.068, 0.26, 0.31, x + 0.034, -0.16, z)
            with k.ink("#f4f2ea"):
                k.box(0.042, 0.002, 0.11, x + 0.034, -0.291, z + 0.15, bottom=True)
            x += 0.072 if k.rng.random() < 0.9 else 0.15
    im, d, w, h = P.canvas(70, 52, "#e9e6d6")
    rng = np.random.default_rng(3)
    for _ in range(16):
        a, b = rng.uniform(0, w, 2), rng.uniform(0, h, 2)
        d.line((a[0], b[0], a[1], b[1]), fill="#f6d26b" if rng.random() < 0.4 else "#ffffff", width=6)
    d.line([(w * 0.42, 0), (w * 0.36, h * 0.35), (w * 0.44, h * 0.65), (w * 0.4, h)], fill="#8db8d6", width=int(w * 0.055)), d.ellipse((w * 0.4, h * 0.05, w * 0.46, h * 0.24), fill="#a9c78f")
    frame(k, 0.76, 0.58, 0.3, -0.01, 1.22, P.small(im), "#8f959a", 0.02)
    with k.ink("#2b2d30"):
        k.mesh([[0.3 + 0.14 * math.cos(t), -0.02, 2.05 + 0.14 * math.sin(t)] for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)], [[0, i, i + 1] for i in range(1, 19)])
    with k.ink("#f4f4f0"):
        k.mesh([[0.3 + 0.12 * math.cos(t), -0.024, 2.05 + 0.12 * math.sin(t)] for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)], [[0, i, i + 1] for i in range(1, 19)])
    with k.ink(BLACK):
        k.box(0.012, 0.004, 0.09, 0.3, -0.028, 2.05), k.box(0.065, 0.004, 0.012, 0.33, -0.028, 2.044)
    _door(k, 0.95)


def _door(k, x, ink="#b58a5a"):
    with k.ink("#efeae0", rough=0.5):
        k.box(0.08, 0.06, 2.12, x - 0.45, -0.02), k.box(0.08, 0.06, 2.12, x + 0.45, -0.02), k.box(0.98, 0.06, 0.09, x, -0.02, 2.08)
    with k.ink(ink, rough=0.5, pattern="grain_v", size=(1, 1), colour2="#96703f"):
        k.box(0.82, 0.035, 2.08, x, 0)
    with k.ink("#a9803f" if ink == "#b58a5a" else ink, rough=0.5):
        for z in (0.25, 1.12):
            k.box(0.56, 0.012, 0.72, x, -0.02, z)
    with k.ink(STEEL, rough=0.25, metal=1.0):
        k.box(0.12, 0.03, 0.02, x + 0.3, -0.05, 1.05)


@thing("back_door", USUAL, glow=0.25, **HERE)
def back_door(k):
    """An inner door, a window to the courtyard with light behind it, a fuse box: the back of an empty shop or a workshop."""
    _door(k, -0.7, "#d9d2c2")
    with k.ink("#cfdbe2", kind="light", bright=0.85):
        k.box(0.86, 0.01, 1.0, 0.62, 0, 1.05)
    with k.ink("#e6e0d2", rough=0.5):
        for x in (0.17, 0.62, 1.07):
            k.box(0.05, 0.05, 1.06, x, -0.02, 1.02)
        for z in (1.02, 1.72, 2.05):
            k.box(0.95, 0.05, 0.05, 0.62, -0.02, z)
        k.box(1.05, 0.16, 0.04, 0.62, -0.08, 0.98)
    with k.ink("#a9a69c", rough=0.6):
        k.box(0.3, 0.1, 0.4, -0.08, -0.05, 1.5), k.box(0.03, 0.03, 0.5, -0.08, -0.02, 1.9)
    with k.ink("#d9d5c8", rough=0.6):
        for i in range(9):
            k.box(0.055, 0.09, 0.6, 0.38 + 0.062 * i, -0.06, 0.2)


@thing("back_tools", USUAL, seed=2, **HERE)
def back_tools(k):
    """A board with holes on which tools hang, drawers with screws below."""
    with k.ink("#c9b28a", rough=0.8):
        k.box(2.4, 0.02, 1.35, 0, 0, 0.92)
    with k.ink("#4a5560", rough=0.5):
        k.box(2.4, 0.4, 0.9, 0, -0.2)
    for i in range(14):
        for j in range(5):
            with k.ink(k.some("#c8231f", "#d9a02b", "#2d62a3"), rough=0.4):
                k.box(0.14, 0.01, 0.12, -1.1 + 0.169 * i, -0.405, 0.1 + 0.155 * j)
    for i, x in enumerate(np.linspace(-1.1, 1.1, 14)):
        c = ["#c8231f", "#d9a02b", "#2d62a3", "#26282b"][i % 4]
        kind, z = i % 7, 2.1
        with k.ink("#a9adb0", rough=0.3, metal=1.0):
            if kind in (0, 4):                                      # hammer
                k.box(0.13, 0.03, 0.035, x, -0.04, z - 0.04)
            elif kind == 1:                                         # spanner
                k.beam((x, -0.03, z - 0.3), (x, -0.03, z), 0.028), k.box(0.06, 0.02, 0.06, x, -0.03, z - 0.03), k.box(0.06, 0.02, 0.06, x, -0.03, z - 0.34)
            elif kind == 2:                                         # saw
                k.face([(x - 0.06, -0.03, z), (x - 0.03, -0.03, z - 0.45), (x + 0.03, -0.03, z - 0.45), (x + 0.05, -0.03, z)])
            elif kind == 3:                                         # spade
                k.face([(x - 0.08, -0.03, z - 0.05), (x + 0.08, -0.03, z - 0.05), (x + 0.07, -0.03, z - 0.26), (x, -0.03, z - 0.3), (x - 0.07, -0.03, z - 0.26)][::-1])
            else:
                k.beam((x, -0.03, z - 0.22), (x, -0.03, z), 0.014)
        with k.ink(c if kind != 3 else "#b48a55", rough=0.5):
            if kind in (0, 4):
                k.beam((x, -0.04, z - 0.36), (x, -0.04, z - 0.02), 0.03)
            elif kind == 2:
                k.box(0.11, 0.025, 0.12, x, -0.03, z)
            elif kind == 3:
                k.beam((x, -0.03, z - 0.05), (x, -0.03, z + 0.12), 0.03)
            elif kind in (5, 6):
                k.box(0.035, 0.03, 0.12, x, -0.03, z)
        for q, zz in enumerate((1.55, 1.3)):                        # small things in bags on hooks
            if (i + q) % 3:
                with k.ink(k.some(*WRAPS), rough=0.4):
                    k.box(0.12, 0.03, 0.14, x, -0.04, zz)
    for i in range(6):
        with k.ink(k.some(*WRAPS), rough=0.5):
            k.box(0.3, 0.3, 0.2, -1.0 + 0.4 * i, -0.2, 0.92)


@thing("back_school", USUAL, seed=2, **HERE)
def back_school(k):
    """A green board with writing, drawings of children on a line, a shelf with books."""
    im, d, w, h = P.canvas(140, 80, "#2c4f3e")
    P.words(d, "A  Á  B  C  Cs  D", (w * 0.05, h * 0.08, w * 0.7, h * 0.26), "script", "#eef0e6"), P.words(d, "2 + 3 = 5", (w * 0.08, h * 0.42, w * 0.4, h * 0.6), "plain", "#eef0e6")
    P.lines(d, np.random.default_rng(2), w * 0.5, h * 0.42, w * 0.94, h * 0.86, h * 0.11, "#d9e0d0", (0.4, 0.95), 0.22)
    frame(k, 1.55, 0.95, -0.3, -0.01, 0.98, P.small(im), "#b58a5a", 0.04)
    with k.ink("#b9b4a8"):
        k.tube([(-1.15, -0.03, 2.28), (0.0, -0.03, 2.22), (1.15, -0.03, 2.28)], 0.006, 4)
    for i in range(9):
        im = np.full((26, 20, 3), 244, np.uint8)
        c = [(217, 68, 47), (45, 127, 193), (59, 154, 74), (230, 181, 44), (140, 80, 160)][i % 5]
        yy, xx = np.mgrid[:26, :20]
        im[(yy - 9) ** 2 + (xx - 10) ** 2 < 34] = c
        im[18:23, 3:17] = [(59, 154, 74), (45, 127, 193), (217, 68, 47)][i % 3]
        k.card(0.19, 0.25, -1.02 + 0.255 * i, -0.04, 1.99, im)
    with k.ink("#c9a878", rough=0.5):
        k.box(0.6, 0.3, 0.03, 0.9, -0.15, 0.5), k.box(0.6, 0.3, 0.03, 0.9, -0.15, 0.9), k.box(0.6, 0.3, 0.03, 0.9, -0.15, 1.3)
        for x in (0.6, 1.2):
            k.box(0.03, 0.3, 1.33, x, -0.15)
    for z in (0.53, 0.93):
        spines(k, 0.63, 1.17, -0.15, z, 0.26)
    with k.ink("#4d8ac2", rough=0.3):
        ball(k, 0.12, 0.9, -0.15, 1.47, 1, 14)


@thing("back_screens", USUAL, glow=0.5, seed=2, **HERE)
def back_screens(k):
    """An electrical shop: television sets on the wall, boxes on boards, telephones in a case."""
    for i, (x, z, w, h) in enumerate(((-0.72, 1.55, 0.92, 0.53), (0.3, 1.62, 0.8, 0.46), (1.0, 1.66, 0.42, 0.4), (-0.95, 1.12, 0.5, 0.3), (-0.35, 1.1, 0.5, 0.3))):
        with k.ink("#141518", rough=0.25):
            k.box(w + 0.03, 0.05, h + 0.03, x, -0.03, z - 0.015)
        k.card(w, h, x, -0.06, z, P.screen(int(w * 90), int(h * 90), i + 3, [0, 2, 3, 0, 3][i]), kind="light", bright=0.95)
    with k.ink("#cfd2d4", rough=0.4):
        for z in (0.3, 0.68, 1.06):
            k.box(1.15, 0.3, 0.025, 0.62, -0.15, z - 0.025, bottom=True)
        k.box(1.1, 0.4, 0.95, -0.65, -0.2, 0)
    for z in (0.3, 0.68, 1.06):
        stock(k, 0.08, 1.16, -0.14, z, 0.34, ("big", "box", "big"), 0.24)
    with k.ink("#f3fbff", kind="light", bright=1.2):
        k.box(1.04, 0.01, 0.2, -0.65, -0.405, 0.66)
    for x in np.linspace(-1.08, -0.22, 9):
        with k.ink("#111215", rough=0.2):
            k.box(0.06, 0.012, 0.13, x, -0.415, 0.69)


@thing("back_gym", USUAL, seed=2, **HERE)
def back_gym(k):
    """A mirror along the wall, a barre, balls, mats."""
    with k.ink("#9aa6a9", rough=0.04, metal=1.0):
        k.box(2.4, 0.01, 1.75, 0, 0, 0.3)
    with k.ink("#6d777a"):
        for x in (-0.6, 0.0, 0.6):
            k.box(0.008, 0.004, 1.75, x, -0.006, 0.3)
    with k.ink("#c9a878", rough=0.4):
        k.tube([(-1.2, -0.14, 1.0), (1.2, -0.14, 1.0)], 0.022, 8)
    for x, r, c in ((-0.9, 0.3, "#c8352b"), (-0.35, 0.27, "#2d62a3"), (0.2, 0.3, "#8fae3a")):
        with k.ink(c, rough=0.35):
            ball(k, r, x, -0.35, r, 0.97, 18)
    for i in range(5):
        with k.at(0.75 + 0.1 * i, -0.12, 0), k.ink(["#5b7f86", "#8d5a75", "#c8352b", "#26282b", "#3b6b4a"][i], rough=0.9):
            k.lathe([(0.055, 0), (0.055, 0.62), (0.02, 0.63)], 12)


@thing("back_optic", USUAL, glow=0.3, seed=2, **HERE)
def back_optic(k):
    """White boards with spectacles lit from behind, a mirror, the letters of an eye test."""
    with k.ink("#f3f4f2", rough=0.4):
        k.box(2.4, 0.03, 1.65, 0, 0, 0.6), k.box(2.4, 0.36, 0.6, 0, -0.18, 0)
    for i in range(6):
        z = 0.82 + 0.22 * i
        with k.ink("#fff8e8", kind="light", bright=1.15):
            for x, w in ((-0.75, 0.82), (0.78, 0.78)):
                k.box(w, 0.1, 0.018, x, -0.06, z, bottom=True)
        for x in np.concatenate([np.linspace(-1.07, -0.43, 5), np.linspace(0.48, 1.08, 5)]):
            spectacles(k, x, -0.12, z + 0.05, k.some("#17171a", "#5a3420", "#7a1f28", "#27405f", "#17171a"), k.rng.random() < 0.4, 1.25)
    im, d, w, h = P.canvas(50, 74, "#fbfbf8")
    for i, t in enumerate(("E", "F P", "T O Z", "L P E D", "P E C F D")):
        q = 0.3 - 0.052 * i
        y = [0.04, 0.35, 0.57, 0.74, 0.87][i]
        P.words(d, t, (w * 0.1, h * y, w * 0.9, h * (y + q * 0.85)), "plain", "#141414")
    k.card(0.52, 0.77, 0.03, -0.03, 1.2, P.small(im))
    with k.ink("#d9dcdc", rough=0.3):
        k.box(0.58, 0.02, 0.83, 0.03, -0.008, 1.17)


@thing("back_toys", USUAL, seed=2, **HERE)
def back_toys(k):
    """Boards in many colours with boxes, soft animals and balls."""
    for z in (0.35, 0.75, 1.15, 1.55, 1.95):
        with k.ink("#f2efe8", rough=0.5):
            k.box(2.4, 0.3, 0.03, 0, -0.15, z - 0.03, bottom=True)
        x = -1.12
        while x < 1.1:
            t = k.rng.random()
            if t < 0.45:
                w = k.between(0.18, 0.32)
                packet(k, w, 0.22, k.between(0.18, 0.3), x + w / 2, -0.15, z)
                x += w + 0.02
            elif t < 0.75:
                c = k.some("#a5713c", "#e3c9a0", "#8d8a84", "#d98fa0", "#f2efe8", "#5b7f86")
                with k.ink(c, rough=1.0):
                    soft(k, 0.15, 0.14, 0.15, x + 0.08, -0.15, z, 0.85, 8), soft(k, 0.13, 0.13, 0.12, x + 0.08, -0.17, z + 0.13, 0.9, 8), ball(k, 0.026, x + 0.03, -0.16, z + 0.25, 1, 6), ball(k, 0.026, x + 0.13, -0.16, z + 0.25, 1, 6)
                with k.ink(BLACK):
                    ball(k, 0.009, x + 0.055, -0.23, z + 0.2, 1, 5), ball(k, 0.009, x + 0.105, -0.23, z + 0.2, 1, 5)
                x += 0.19
            else:
                with k.ink(k.some("#c8231f", "#2d62a3", "#e6b52c", "#3b8a4a"), rough=0.4):
                    ball(k, 0.09, x + 0.1, -0.15, z + 0.09, 1, 12)
                x += 0.2
    with k.ink("#e9c94a", rough=0.6):
        for x in (-1.2, 0.0, 1.2):
            k.box(0.04, 0.3, 2.3, x, -0.15)


@thing("back_gifts", USUAL, seed=4, **HERE)
def back_gifts(k):
    """Boards of light wood with presents: vases, mugs, plates on stands, boxes with ribbons, candles, small pictures."""
    for z in (0.35, 0.75, 1.15, 1.55, 1.95):
        with k.ink("#cbb084", rough=0.5):
            k.box(2.4, 0.3, 0.03, 0, -0.15, z - 0.03, bottom=True)
        x = -1.1
        while x < 1.04:
            t, tone = k.rng.random(), k.some("#c0504a", "#e6dcc2", "#3f6f8a", "#d9a441", "#7a9a6a", "#e9e7e1", "#8a5a7a", "#2f4a5f")
            if t < 0.22:                                            # vases
                r, h = k.between(0.05, 0.08), k.between(0.18, 0.3)
                with k.ink(tone, rough=0.15):
                    k.lathe([(r * 0.6, 0), (r, h * 0.35), (r * 0.9, h * 0.6), (r * 0.4, h * 0.85), (r * 0.55, h)], 16, x + 0.08, -0.15, z)
                x += 0.19
            elif t < 0.42:                                          # mugs, two rows
                for i in range(3):
                    with k.ink(k.some(tone, "#e9e7e1"), rough=0.2):
                        for q in (0, 0.1):
                            k.lathe([(0.036, 0), (0.038, 0.09), (0.034, 0.09), (0, 0.01)], 12, x + 0.05 + 0.09 * i, -0.18, z + q)
                x += 0.3
            elif t < 0.6:                                           # a plate on a stand
                with k.at(x + 0.12, -0.12, z + 0.125, pitch=78), k.ink(tone, rough=0.2):
                    k.lathe([(0.12, 0.012), (0.085, 0), (0, 0)], 22)
                with k.at(x + 0.12, -0.127, z + 0.126, pitch=78), k.ink("#f2efe6", rough=0.2):
                    k.lathe([(0.08, 0.002), (0, 0.002)], 22)
                x += 0.27
            elif t < 0.82:                                          # boxes with a ribbon
                w, h = k.between(0.14, 0.26), k.between(0.1, 0.24)
                with k.ink(tone, rough=0.6):
                    k.box(w, 0.2, h, x + w / 2, -0.15, z)
                with k.ink("#f2e9d2", rough=0.4):
                    k.box(0.02, 0.204, h + 0.004, x + w / 2, -0.15, z)
                x += w + 0.03
            else:                                                   # candles
                for i in range(3):
                    with k.ink(["#f0e6d0", tone, "#f0e6d0"][i], rough=0.5):
                        k.lathe([(0.03, 0), (0.03, 0.1 + 0.05 * i), (0, 0.1 + 0.05 * i)], 12, x + 0.05 + 0.07 * i, -0.16, z)
                x += 0.25
    with k.ink("#b8996a", rough=0.6):
        for x in (-1.2, 0.0, 1.2):
            k.box(0.04, 0.3, 2.3, x, -0.15)


@thing("back_keys", USUAL, **HERE)
def back_keys(k):
    """The wall of a cobbler who cuts keys: a board full of them, boards with shoes and bags that wait for their owners below."""
    with k.ink("#4a3826", rough=0.7):
        k.box(2.4, 0.02, 0.98, 0, 0, 1.2)
    for i in range(52):
        for j in range(8):
            if (i + 3) % 13:
                key(k, -1.15 + 0.045 * i, -0.02, 2.12 - 0.118 * j, k.some(*KEYS), 1.6)
    for i in range(3):
        z = 0.1 + 0.36 * i
        with k.ink("#a07848", rough=0.6):
            k.box(2.4, 0.3, 0.03, 0, -0.15, z - 0.03, bottom=True)
        x = -1.08
        while x < 1.1:
            if k.rng.random() < 0.18:
                with k.ink(k.some(*LEATHER), rough=0.5):
                    soft(k, 0.28, 0.13, 0.21, x + 0.06, -0.14, z, 0.35, 8), k.tube([(x - 0.01, -0.14, z + 0.2), (x + 0.02, -0.14, z + 0.29), (x + 0.1, -0.14, z + 0.29), (x + 0.13, -0.14, z + 0.2)], 0.008, 5)
                x += 0.34
            else:
                ink = k.some(*LEATHER)
                shoe(k, x, -0.13, z, 6, ink), shoe(k, x + 0.105, -0.13, z, 2, ink)
                x += k.between(0.24, 0.3)


@thing("back_cleaned", USUAL, **HERE)
def back_cleaned(k):
    """Clothes on hangers under thin film, close together on a long high rail, with paper tickets; folded parcels on a board below."""
    with k.ink("#8d9094", rough=0.3, metal=0.8):
        k.tube([(-1.2, -0.3, 2.12), (1.2, -0.3, 2.12)], 0.016, 8)
        for s in (-1.15, 0, 1.15):
            k.tube([(s, -0.3, 2.12), (s, 0, 2.2)], 0.01, 6)
    x = -1.1
    while x < 1.12:
        w, l, turn = k.between(0.4, 0.46), k.between(0.8, 1.25), k.between(38, 62)
        garment(k, x, -0.3, 2.04, w, l, k.some(*CLOTHES), 0.4, turn)
        with k.ink("#f2f7fa", rough=0.05, kind="glass"), k.at(x, -0.3, 2.06 - l - 0.08, yaw=turn):
            k.box(w + 0.1, 0.17, l + 0.08)
        with k.ink(k.some("#f0d77e", "#f2b8b0", "#ffffff"), rough=0.8):
            k.box(0.05, 0.004, 0.08, x - 0.02, -0.42, 1.93, bottom=True)
        x += k.between(0.13, 0.19)
    with k.ink("#d8d4ca", rough=0.5):
        k.box(2.4, 0.36, 0.03, 0, -0.18, 0.5, bottom=True), k.box(2.4, 0.36, 0.46, 0, -0.18)
    x = -1.05
    while x < 1.0:
        folded(k, x + 0.14, -0.18, 0.53, int(k.rng.integers(1, 4)), 0.27, 0.26, ["#eef1f3", "#dfe6ea", "#cfd8e2", "#f0ece2"])
        x += 0.34


@thing("back_polish", USUAL, **HERE)
def back_polish(k):
    """White boards with nail polish in all colours, lit from above; rolled towels in a low cupboard."""
    with k.ink("#f1ede8", rough=0.5):
        k.box(2.2, 0.015, 1.3, 0, 0, 0.92), k.box(2.2, 0.36, 0.5, 0, -0.18), k.box(2.24, 0.38, 0.03, 0, -0.19, 0.8, bottom=True)
        for s in (-1.09, 0, 1.09):
            k.box(0.03, 0.36, 0.32, s, -0.18, 0.5)
    for i in range(5):
        z = 1.0 + 0.23 * i
        with k.ink("#ffffff", rough=0.3):
            k.box(2.14, 0.09, 0.016, 0, -0.055, z - 0.016, bottom=True)
        with k.ink("#fff4e4", kind="light", bright=1.3):
            k.box(2.1, 0.012, 0.008, 0, -0.094, z - 0.024, bottom=True)
        for q in range(46):
            shade = ["#7a1522", "#b01c2c", "#d8343c", "#e8697a", "#f0a4a8", "#f3cfc4", "#d9b48a", "#a8763e", "#6d2f5c", "#93529a", "#3a4a8c", "#3f8aa8", "#3f7a5a", "#26282b"][min(13, int(q / 46 * 14 + i * 0.7) % 14)]
            with k.ink(shade, rough=0.1):
                k.box(0.03, 0.028, 0.05, -1.03 + 0.0458 * q, -0.055, z)
            with k.ink("#1b1b1d", rough=0.3):
                k.box(0.014, 0.014, 0.045, -1.03 + 0.0458 * q, -0.055, z + 0.05)
    for i in range(14):
        for j in range(2):
            with k.ink(["#f0e6e0", "#d9b3b0", "#c9d3cf"][(i // 3) % 3], rough=1.0):
                k.tube([(-1.0 + 0.153 * i, -0.33, 0.565 + 0.115 * j), (-1.0 + 0.153 * i, -0.05, 0.565 + 0.115 * j)], 0.055, 10)
