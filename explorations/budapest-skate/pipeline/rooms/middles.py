"""Furniture and people, 1.2 to 4 m behind the glass, on the floor of the room.

Paints: A cloth, B wood, C light things (china, metal, plastic); which colours they are, the game decides for each shop.  Things with people or goods in them have their true colours.
"""
import math

import numpy as np

import prints as P
from fronts import CRUST, FRUIT, bucket, cake, loaf, sausage, shoe
from parts import (BLACK, BRASS, CLOTHES, CREAM, STEEL, WHITE, WRAPS, ball, bentwood, book, bottle, cloth, crate, cup, folded, garment, glass_counter, heap, laid, leaves, packet, padded_chair, pane, plain_chair, plate, pot_plant,
                   round_table, shell_chair, shelves, siphon, soft, spines, square_table, stock, stool, tumbler, vase, wineglass)
from thing import person, thing

HERE = dict(distance=6.0, eye=1.6)                                 # seen from about 4.5 m before the glass
USUAL = 105                                                        # texels per metre
SKIN = "#d9a584"
CHEQUER = dict(pattern="chequer", size=(0.05, 0.05), colour2="A0.85")


def someone(k, who, parts, top, bottom="#2a2f3a", hair="#3a2517", clip="stand", moment=0.1, skin=SKIN, shoes="#1d1a19", inner="#e9e6de", extra="#7b2f36", **at):
    person(k, who, parts, dict(skin=skin, hair=hair, top=top, bottom=bottom, shoes=shoes, inner=inner, extra=extra, sole="#141414", metal="#b8bcc0"), clip, moment, **at)


# ---- tables of restaurants, canteens, bars ----
@thing("table_cloth", USUAL, paint=True, **HERE)
def table_cloth(k):
    """Two chairs at a table with a white cloth, a coloured one across it, plates, napkins, wine glasses, a vase."""
    square_table(k, 0.8, 0.8)
    cloth(k, 0.82, 0.82, 0.748, 0.3), cloth(k, 0.6, 0.6, 0.752, 0.13, ink="A", yaw=45, wave=0.006)
    laid(k, 0.758, [(-0.27, 0, 1, 0), (0.27, 0, -1, 0)], ink="C1.0")
    vase(k, 0, 0.1, 0.758, "C0.9", colours=("A0.9", "C1.0"), leaf="B0.7")
    padded_chair(k, -0.68, 0.02, 90, "A0.8", "B0.7"), padded_chair(k, 0.68, 0.02, -90, "A0.8", "B0.7")


@thing("table_round", USUAL, paint=True, **HERE)
def table_round(k):
    """A round table with a long cloth and three chairs."""
    round_table(k, 0.5, 0.745)
    cloth(k, 1.02, 1.02, 0.748, 0.42, round_=1.0, wave=0.02)
    laid(k, 0.755, [(-0.3, -0.1, 1, 0.2), (0.3, -0.1, -1, 0.2), (0, 0.32, 0, -1)], ink="C1.0")
    with k.ink("C0.85", rough=0.3):
        k.lathe([(0.03, 0), (0.012, 0.03), (0.012, 0.16), (0.02, 0.17)], 12, 0, 0, 0.755)
    with k.ink("C1.0"):
        k.lathe([(0.011, 0), (0.011, 0.14), (0, 0.145)], 8, 0, 0, 0.925)
    bentwood(k, -0.72, -0.12, 100), bentwood(k, 0.74, -0.06, -96), bentwood(k, 0.05, 0.72, 0)


@thing("table_chequer", USUAL, paint=True, **HERE)
def table_chequer(k):
    """The table of a traditional etkezde: a chequered cloth, a soda siphon, salt, paprika, bread in a basket, plain wooden chairs."""
    square_table(k, 0.8, 0.72)
    cloth(k, 0.82, 0.74, 0.748, 0.24, ink="C0.95", more=CHEQUER)
    siphon(k, 0.06, 0.12, 0.753), siphon(k, -0.07, 0.17, 0.753, "C0.6")
    for x in (-0.05, 0.0):
        with k.ink("C0.85", rough=0.1):
            k.lathe([(0.018, 0), (0.02, 0.05), (0.012, 0.07), (0, 0.075)], 10, x - 0.1, 0.02, 0.753)
    with k.ink("B0.9", rough=0.9):
        k.lathe([(0.09, 0), (0.12, 0.06), (0.11, 0.06), (0.08, 0.015)], 16, 0.2, 0.08, 0.753)
    with k.ink("B1.0", rough=0.8):
        for i in range(5):
            soft(k, 0.1, 0.03, 0.09, 0.14 + 0.03 * i, 0.08, 0.77, 0.6, 7)
    for s in (-1, 1):
        plate(k, s * 0.26, -0.1, 0.753, 0.12, "C1.0"), tumbler(k, s * 0.14, -0.16, 0.753, 0.1, "C0.95")
    plain_chair(k, -0.66, 0.0, 90), plain_chair(k, 0.66, 0.02, -90), plain_chair(k, -0.1, 0.62, 4)


@thing("table_inn", USUAL, paint=True, **HERE)
def table_inn(k):
    """A bare table of thick wood in an old beer house: mugs, a siphon, an ash-coloured mat."""
    with k.ink("B", rough=0.45, pattern="grain_u", size=(1, 1), colour2="B0.7"):
        k.box(1.0, 0.72, 0.05, 0, 0, 0.71, bottom=True)
    with k.ink("B0.85", rough=0.5):
        for s in (-1, 1):
            k.box(0.09, 0.09, 0.71, s * 0.36, 0), k.box(0.1, 0.6, 0.06, s * 0.36, 0, 0), k.box(0.1, 0.62, 0.06, s * 0.36, 0, 0.65)
        k.box(0.7, 0.05, 0.08, 0, 0, 0.3, bottom=True)
    siphon(k, 0.05, 0.12, 0.76)
    for x, y in ((-0.25, -0.12), (0.27, -0.05)):
        with k.ink("B1.0", rough=0.15):
            k.lathe([(0.036, 0), (0.036, 0.1)], 14, x, y, 0.765)
        with k.ink("C1.0", rough=0.6):
            k.lathe([(0.037, 0.1), (0.038, 0.13), (0, 0.135)], 14, x, y, 0.765)
        with k.ink("C0.9", rough=0.05):
            k.tube([(x + 0.036, y, 0.87), (x + 0.07, y, 0.86), (x + 0.07, y, 0.8), (x + 0.036, y, 0.79)], 0.006, 6)
        with k.ink("C0.8"):
            k.lathe([(0.05, 0), (0.05, 0.004), (0, 0.004)], 16, x, y, 0.76)
    plain_chair(k, -0.76, 0.03, 90, slats=2), plain_chair(k, 0.76, -0.03, -92, slats=2), plain_chair(k, -0.2, 0.64, -6, slats=2)


@thing("table_cafe", USUAL, paint=True, **HERE)
def table_cafe(k):
    """A small round table with two bentwood chairs, cups and a menu."""
    round_table(k, 0.33)
    cup(k, -0.13, -0.05, 0.742, "C1.0"), cup(k, 0.14, 0.02, 0.742, "C1.0"), tumbler(k, 0.03, 0.12, 0.742, 0.1, "C0.95")
    with k.ink("A0.8"):
        k.face([(-0.05, 0.05, 0.742), (0.05, 0.03, 0.742), (0.05, 0.055, 0.88), (-0.05, 0.075, 0.88)])
    bentwood(k, -0.6, 0.0, 92), bentwood(k, 0.6, 0.05, -84)


@thing("table_high", USUAL, paint=True, **HERE)
def table_high(k):
    """A high table with three stools."""
    round_table(k, 0.34, 1.08)
    for x, y in ((-0.08, 0.03), (0.13, -0.06)):
        with k.ink("B1.0", rough=0.1):
            k.lathe([(0.028, 0), (0.034, 0.12)], 12, x, y, 1.082)
        with k.ink("C1.0", rough=0.5):
            k.lathe([(0.0345, 0.12), (0.035, 0.15), (0, 0.152)], 12, x, y, 1.082)
    stool(k, -0.56, 0.02, 0.76), stool(k, 0.56, -0.05, 0.76), stool(k, 0.1, 0.52, 0.76)


@thing("table_quick", USUAL, paint=True, **HERE)
def table_quick(k):
    """A table with a plain top and shell chairs, a tray with a paper cup."""
    with k.ink("C0.9", rough=0.3):
        k.box(0.7, 0.7, 0.03, 0, 0, 0.72, bottom=True)
    with k.ink("C0.3", rough=0.3):
        k.lathe([(0.24, 0), (0.24, 0.02), (0.035, 0.04), (0.035, 0.72)], 18)
    with k.ink("A0.7", rough=0.4):
        k.box(0.36, 0.26, 0.015, -0.1, -0.05, 0.752)
    with k.ink("C1.0"):
        k.lathe([(0.03, 0), (0.042, 0.13), (0, 0.13)], 12, -0.2, 0.0, 0.767), soft(k, 0.11, 0.1, 0.07, -0.04, -0.06, 0.767, 0.8, 8)
    shell_chair(k, -0.62, 0.02, 90), shell_chair(k, 0.62, -0.02, -90)


@thing("booth", USUAL, paint=True, **HERE)
def booth(k):
    """Two padded benches with high backs and a table between them."""
    for s in (-1, 1):
        with k.at(s * 0.86, 0, 0, yaw=-90 * s):
            with k.ink("B0.7", rough=0.5):
                k.box(1.15, 0.5, 0.3)
            with k.ink("A", rough=0.45):
                soft(k, 1.13, 0.5, 0.17, 0, -0.02, 0.29, 0.2)
                for i in range(4):
                    soft(k, 0.285, 0.12, 0.72, -0.427 + 0.285 * i, 0.2, 0.43, 0.3, 8)
            with k.ink("B", rough=0.4):
                k.box(1.17, 0.06, 1.2, 0, 0.285)
    square_table(k, 0.68, 1.05, 0.75)
    plate(k, -0.15, -0.3, 0.75, 0.12, "C1.0"), plate(k, 0.17, -0.25, 0.75, 0.12, "C1.0"), tumbler(k, 0.02, -0.38, 0.75, 0.12, "C0.95"), tumbler(k, 0.04, -0.12, 0.75, 0.12, "C0.95")


@thing("guests_cloth", USUAL, open_only=True, **HERE)
def guests_cloth(k):
    """A couple at a laid table."""
    square_table(k, 0.8, 0.8, top="#5b3820", legs="#4a2c18")
    cloth(k, 0.82, 0.82, 0.748, 0.3, ink="#efece4")
    laid(k, 0.755, [(-0.26, 0, 1, 0), (0.26, 0, -1, 0)], napkin="#efece4")
    with k.ink("#6d1220", rough=0.05):
        k.lathe([(0.026, 0.112), (0.033, 0.14), (0, 0.14)], 12, -0.09, 0.09, 0.755), k.lathe([(0.026, 0.112), (0.033, 0.14), (0, 0.14)], 12, 0.07, -0.09, 0.755)
    bottle(k, 0.02, 0.2, 0.755)
    plain_chair(k, -0.68, 0.02, 90, "#4a2c18", "#5b3820"), plain_chair(k, 0.68, 0.02, -90, "#4a2c18", "#5b3820")
    someone(k, "woman", ["head_long", "top_shirt", "bottom_slim"], "#8d2f3d", "#23262f", "#5a3418", "sit_talk", 0.18, x=-0.62, y=0.02, yaw=84), someone(k, "man", ["head_short", "top_blazer", "bottom_straight"], "#2b3347", "#22262e", "#2a1b12", "sit_cup", 0.05, x=0.64, y=0.02, yaw=-84)


@thing("guests_cafe", USUAL, open_only=True, **HERE)
def guests_cafe(k):
    """Two friends at a small round table."""
    round_table(k, 0.34, top="#6d4526", leg="#1e1e20")
    cup(k, -0.12, -0.05, 0.742), cup(k, 0.12, 0.03, 0.742), tumbler(k, 0.0, 0.12, 0.742, 0.1)
    bentwood(k, -0.6, 0.0, 92, "#3a2114", "#4a2c1a"), bentwood(k, 0.6, 0.04, -86, "#3a2114", "#4a2c1a")
    someone(k, "woman", ["head_tail", "top_jumper", "bottom_slim"], "#d9b65b", "#34445e", "#7a4a22", "sit_cup", 0.02, x=-0.56, y=0.0, yaw=88), someone(k, "man", ["head_curly", "top_hoodie", "bottom_jeans"], "#4d6b58", "#33415a", "#1f1712", "sit_talk", 0.3, x=0.57, y=0.04, yaw=-80)


@thing("guests_etkezde", USUAL, open_only=True, **HERE)
def guests_etkezde(k):
    """Two regulars at a chequered table: an old man over his soup and a woman."""
    square_table(k, 0.8, 0.72, top="#5b3820", legs="#4a2c18")
    cloth(k, 0.82, 0.74, 0.748, 0.24, ink="#efeae0", more=dict(pattern="chequer", size=(0.05, 0.05), colour2="#b3282a"))
    siphon(k, 0.03, 0.14, 0.753, "#7d96a3", STEEL)
    for s in (-1, 1):
        plate(k, s * 0.24, -0.02, 0.753, 0.13)
        with k.ink("#b5451f", rough=0.15):
            k.lathe([(0.095, 0.0135), (0, 0.0137)], 18, s * 0.24, -0.02, 0.753)
        tumbler(k, s * 0.12, -0.16, 0.753, 0.1)
    with k.ink("#a57a45", rough=0.9):
        k.lathe([(0.09, 0), (0.12, 0.06), (0.11, 0.06), (0.08, 0.015)], 16, -0.12, 0.2, 0.753)
    with k.ink("#e6c796"):
        for i in range(4):
            soft(k, 0.1, 0.03, 0.09, -0.16 + 0.03 * i, 0.2, 0.77, 0.6, 7)
    plain_chair(k, -0.66, 0.0, 90, "#6b4426", "#7d5230"), plain_chair(k, 0.66, 0.02, -90, "#6b4426", "#7d5230")
    someone(k, "man", ["head_parted", "top_jumper", "bottom_straight", "glasses"], "#6d5a48", "#3a3a3e", "#c9c7c2", "sit_cup", 0.0, x=-0.6, y=0.0, yaw=86), someone(k, "woman", ["head_bob", "top_shirt", "bottom_skirt"], "#5d7d99", "#3b3f4d", "#a8a29a", "sit_talk", 0.42, x=0.6, y=0.02, yaw=-86)


# ---- people who stand ----
def apron(k, x, y, ink="#1b1b1d", low=0.42, wide=0.36):
    a = np.linspace(-1, 1, 9)
    rows = [np.column_stack([x + a * wide / 2 * (0.95 if z > 0.9 else 1.05), y - 0.135 - 0.03 * (1 - a * a), np.full(9, z)]) for z in (low, 0.72, 0.98)]
    v = np.concatenate(rows)
    with k.ink(ink, rough=0.9):
        k.mesh(v, [t for r in range(2) for i in range(8) for t in ([r * 9 + i, r * 9 + i + 1, r * 9 + i + 10], [r * 9 + i, r * 9 + i + 10, r * 9 + i + 9])])


@thing("waiter", USUAL, open_only=True, **HERE)
def waiter(k):
    someone(k, "man", ["head_short", "top_rolled", "bottom_straight"], "#eceae4", "#1b1c20", "#2a1b12", "talk", 0.3), apron(k, 0, 0.0)


@thing("assistant", USUAL, open_only=True, **HERE)
def assistant(k):
    someone(k, "woman", ["head_tail", "top_shirt", "bottom_slim"], "#dfe5ea", "#262a35", "#6b4020", "listen", 0.4)


@thing("customer_woman", USUAL, open_only=True, **HERE)
def customer_woman(k):
    someone(k, "woman", ["head_bob", "top_coat", "bottom_boots", "shoulder_bag"], "#7a5a48", "#2a2c34", "#3a2517", "stand", 0.3, extra="#2a1b14", yaw=150)


@thing("customer_man", USUAL, open_only=True, **HERE)
def customer_man(k):
    someone(k, "man", ["head_parted", "top_puffer", "bottom_jeans", "tote"], "#34506b", "#3a4a66", "#4a3018", "stand", 0.6, extra="#d9cfb8", yaw=205)


@thing("white_coat", USUAL, open_only=True, **HERE)
def white_coat(k):
    """A pharmacist or a doctor."""
    someone(k, "woman", ["head_bun", "top_coat", "bottom_slim", "glasses"], "#f4f5f3", "#dfe3e6", "#4a2c18", "stand", 0.15, shoes="#eceae6")


# ---- counters ----
def till(k, x, y, z, ink="C0.35"):
    with k.ink(ink, rough=0.4):
        k.box(0.3, 0.32, 0.1, x, y, z), k.beam((x, y + 0.05, z + 0.1), (x, y + 0.08, z + 0.26), 0.04)
        with k.at(x, y + 0.06, z + 0.2, pitch=14):
            k.box(0.3, 0.03, 0.22)


@thing("counter_cakes", USUAL, **HERE)
def counter_cakes(k):
    """A lit glass case with cakes and slices, a coffee machine on it."""
    low, high, y = glass_counter(k, 1.6, 1.25, 0.75, "#5b3a22")
    for i, x in enumerate(np.linspace(-0.62, 0.62, 4)):
        cake(k, x, y + 0.17, low, 0.13, 0.085, *[("#f7efe2", "#c22b3a", "#ffffff"), ("#6d3b22", "#4a2413", "#f3e3c2"), ("#f1d9a6", "#c9862c", "#fff4dc"), ("#f3ece2", "#e9e4da", "#d98cab")][i], 26 * (i % 2))
    for x in np.linspace(-0.68, 0.68, 11):
        k_ = int(k.rng.integers(3))
        for q in range(4):
            with k.ink([("#6b3b20", "#f3dfba"), ("#e9c98a", "#fff4dc"), ("#b8323f", "#f7e6dc")][k_][q % 2], rough=0.5):
                k.box(0.075, 0.11, 0.018, x, y + 0.13, high + 0.02 * q)
    with k.ink("#c9ccce", rough=0.2, metal=1.0):
        k.box(0.6, 0.38, 0.34, 0.36, 0.1, 1.29)
    with k.ink("#26282b", rough=0.3):
        k.box(0.5, 0.04, 0.16, 0.36, -0.1, 1.38), k.box(0.62, 0.4, 0.05, 0.36, 0.1, 1.25)
        for x in (0.22, 0.36, 0.5):
            k.box(0.05, 0.14, 0.05, x, -0.13, 1.42)
    for x in (0.14, 0.24, 0.34, 0.44, 0.56):
        cup(k, x, 0.05, 1.63)
    pot_plant(k, -0.58, 0.05, 1.25, 0.2, "#e9e4da", "#4d7a45", "bush", 0.055)


@thing("counter_meat", USUAL, **HERE)
def counter_meat(k):
    """A butcher's case: cuts of meat, sausages, scales on top."""
    low, high, y = glass_counter(k, 1.6, 1.22, 0.8, "#e9e9e6", light=2.4)
    for i, x in enumerate(np.linspace(-0.62, 0.62, 5)):
        with k.ink("#fafaf7", rough=0.3):
            k.box(0.28, 0.36, 0.02, x, y + 0.2, low)
        for _ in range(7):
            with k.ink([k.some("#a3262a", "#8f1f26"), k.some("#d98c86", "#cf7a78"), k.some("#b8444a", "#a83238"), k.some("#e3b7a5", "#dba08f"), k.some("#7a2a1c", "#93402c")][i], rough=0.3, pattern="mottled", size=(0.05, 1), colour2="#eed0c2"):
                soft(k, 0.13, 0.13, 0.05, x + k.between(-0.07, 0.07), y + 0.2 + k.between(-0.1, 0.1), low + 0.02 + k.between(0, 0.05), 0.6, 8)
    for x in np.linspace(-0.7, 0.7, 14):
        with k.ink(k.some("#8a3324", "#a5503a", "#c9806a", "#5a2a22"), rough=0.35):
            k.tube([(x, y + 0.02, high + 0.03), (x + 0.02, y + 0.15, high + 0.05), (x, y + 0.28, high + 0.03)], 0.022, 7)
    with k.ink("#d9dcde", rough=0.25):
        k.box(0.32, 0.3, 0.1, 0.4, 0.05, 1.22), k.box(0.36, 0.3, 0.015, 0.4, 0.05, 1.33), k.beam((0.4, 0.18, 1.3), (0.4, 0.2, 1.62), 0.03), k.box(0.26, 0.05, 0.14, 0.4, 0.2, 1.58)
    k.card(0.2, 0.06, 0.4, 0.17, 1.62, colour="#1f3a2a")


@thing("counter_bread", USUAL, **HERE)
def counter_bread(k):
    """The counter of a bakery: buns and strudel in the case, loaves on top."""
    low, high, y = glass_counter(k, 1.6, 1.15, 0.72, "#b98a55", "#f6ecd6", 2.4)
    for z, n in ((low, 9), (high, 9)):
        for x in np.linspace(-0.68, 0.68, n):
            for d in (0.05, 0.2):
                with k.ink(k.some(*CRUST), rough=0.55):
                    soft(k, 0.12, 0.1, 0.065, x, y + d, z, k.some(0.8, 0.5), 8)
    for x in (-0.58, -0.22, 0.12):
        loaf(k, x, 0.1, 1.15, 0.3, 0.22, 0.13, k.between(-15, 15))
    till(k, 0.56, 0.1, 1.15, "#2e3034")


@thing("counter_shop", USUAL, paint=True, **HERE)
def counter_shop(k):
    """A shop counter with a till and small things for sale."""
    with k.ink("B", rough=0.45, pattern="grain_u", size=(1, 1), colour2="B0.8"):
        k.box(1.5, 0.6, 0.94, 0, 0, 0.06)
    with k.ink("C0.12"):
        k.box(1.44, 0.52, 0.06)
    with k.ink("C0.85", rough=0.3):
        k.box(1.56, 0.66, 0.04, 0, 0, 1.0, bottom=True)
    with k.ink("A", rough=0.6):
        k.box(1.3, 0.012, 0.5, 0, -0.306, 0.28)
    till(k, 0.4, 0.05, 1.04)
    for i in range(3):
        with k.ink(["A0.9", "C0.9", "B0.9"][i], rough=0.4):
            k.box(0.12, 0.12, 0.16 + 0.05 * i, -0.5 + 0.16 * i, 0.0, 1.04)
    with k.ink("C0.95"):
        k.box(0.2, 0.012, 0.28, -0.05, 0.05, 1.04)


@thing("bar_front", USUAL, paint=True, distance=7.5, eye=1.6)
def bar_front(k):
    """A bar of dark wood with a brass rail, beer taps, glasses, three stools before it."""
    with k.ink("B", rough=0.4, pattern="grain_v", size=(1, 1), colour2="B0.75"):
        k.box(2.3, 0.5, 1.06, 0, 0.1)
    with k.ink("B0.8", rough=0.35):
        for i in range(5):
            k.box(0.4, 0.02, 0.66, -0.88 + 0.44 * i, -0.16, 0.2)
        k.box(2.42, 0.66, 0.05, 0, 0.06, 1.06, bottom=True)
    with k.ink("C0.6", rough=0.2):
        k.tube([(-1.15, -0.26, 0.18), (1.15, -0.26, 0.18)], 0.022, 8)
        k.box(0.36, 0.14, 0.03, -0.45, 0.05, 1.11), k.lathe([(0.05, 0), (0.04, 0.3), (0.05, 0.34), (0.03, 0.4), (0, 0.41)], 14, -0.45, 0.05, 1.12)
        for x in (-0.56, -0.45, -0.34):
            k.tube([(x, 0.02, 1.4), (x, -0.09, 1.4), (x, -0.1, 1.34)], 0.012, 6)
            with k.ink("A0.9", rough=0.3):
                k.box(0.03, 0.03, 0.14, x, 0.0, 1.42)
    for x in (0.2, 0.3, 0.42, 0.9, 1.0):
        wineglass(k, x, 0.05, 1.11, ink="C0.95")
    with k.ink("C0.9"):
        k.lathe([(0.1, 0), (0.14, 0.05), (0.13, 0.05), (0, 0.02)], 16, 0.66, 0.02, 1.11)
    for x in (-0.75, 0.0, 0.75):
        stool(k, x, -0.5, 0.78)


@thing("bar_man", USUAL, open_only=True, distance=7.5, eye=1.6)
def bar_man(k):
    """The same with somebody behind it and a guest before it."""
    with k.ink("#3b2415", rough=0.4, pattern="grain_v", size=(1, 1), colour2="#2a190e"):
        k.box(2.3, 0.5, 1.06, 0, 0.1)
    with k.ink("#4a2d1a", rough=0.35):
        for i in range(5):
            k.box(0.4, 0.02, 0.66, -0.88 + 0.44 * i, -0.16, 0.2)
        k.box(2.42, 0.66, 0.05, 0, 0.06, 1.06, bottom=True)
    with k.ink(BRASS, rough=0.2, metal=1.0):
        k.tube([(-1.15, -0.26, 0.18), (1.15, -0.26, 0.18)], 0.022, 8), k.lathe([(0.05, 0), (0.04, 0.3), (0.05, 0.34), (0.03, 0.4), (0, 0.41)], 14, -0.75, 0.05, 1.11)
    someone(k, "man", ["head_short", "top_tee", "bottom_straight"], "#22242a", "#1b1c20", "#2a1b12", "talk", 0.45, x=0.05, y=0.62)
    someone(k, "woman", ["head_long", "top_jumper", "bottom_slim"], "#a8433f", "#2b3142", "#6b3d1c", "sit", 0.2, x=0.72, y=-0.48, z=0.31, yaw=172)
    stool(k, 0.72, -0.48, 0.76, "#4a2c1a", "#8d9094"), stool(k, -0.4, -0.5, 0.76, "#4a2c1a", "#8d9094")
    for x in (-0.3, -0.2, 0.5):
        tumbler(k, x, 0.0, 1.11, 0.14, drink="#d99a2b")


# ---- clothes ----
def rail(k, seed_colours, w=1.5, h=1.5, low=0.6, high=1.0):
    with k.ink("#2a2b2e", rough=0.3):
        k.tube([(-w / 2, 0, h), (w / 2, 0, h)], 0.014, 8)
        for s in (-1, 1):
            k.tube([(s * w / 2, 0, 0.03), (s * w / 2, 0, h)], 0.014, 8), k.beam((s * w / 2, -0.24, 0.02), (s * w / 2, 0.24, 0.02), 0.03)
    x = -w / 2 + 0.05
    while x < w / 2 - 0.05:
        c, n, l = k.some(*seed_colours), int(k.rng.integers(2, 6)), k.between(low, high)
        for _ in range(n):
            if x > w / 2 - 0.05:
                break
            a, t = k.between(-12, 12), k.between(0.035, 0.055)
            with k.at(x, 0, h - 0.06, yaw=a):
                with k.ink(c, rough=0.95):
                    s = np.array([(0.0, 0.0), (0.2, -0.06), (0.235, -0.13), (0.215, -0.5 * l), (0.24, -l), (-0.24, -l), (-0.215, -0.5 * l), (-0.235, -0.13), (-0.2, -0.06)])
                    for q in (-1, 1):
                        k.face([(q * t / 2, y, z) for y, z in (s if q > 0 else s[::-1])])
                    for (y0, z0), (y1, z1) in zip(s, np.roll(s, -1, 0)):
                        k.face([(-t / 2, y0, z0), (t / 2, y0, z0), (t / 2, y1, z1), (-t / 2, y1, z1)][:: 1 if y0 < 0 or y1 < 0 else -1])
                with k.ink(STEEL, rough=0.3):
                    k.tube([(0, 0, 0), (0, 0, 0.065)], 0.0025, 4)
            x += t + 0.012


@thing("rail_a", USUAL, **HERE)
def rail_a(k):
    rail(k, CLOTHES)
    for s in (-0.45, 0.35):
        shoe(k, s, -0.05, 0.0, 20, "#5b3320"), shoe(k, s + 0.11, -0.05, 0.0, 20, "#5b3320")


@thing("rail_b", USUAL, seed=5, **HERE)
def rail_b(k):
    """A shorter rail beside a low table with folded pullovers."""
    with k.at(-0.45, 0, 0):
        rail(k, ["#c98f8a", "#ece7dd", "#8d5a75", "#d9b65b", "#5b7f86", "#ffffff", "#b3423f"], 0.95, 1.55, 0.8, 1.15)
    with k.ink("#c9a878", rough=0.5):
        k.box(0.8, 0.6, 0.04, 0.52, 0, 0.7, bottom=True)
        for a in (-1, 1):
            for b in (-1, 1):
                k.box(0.05, 0.05, 0.7, 0.52 + a * 0.35, b * 0.25)
    for x in (0.32, 0.7):
        for y in (-0.13, 0.15):
            folded(k, x, y, 0.74, int(k.rng.integers(3, 7)))


@thing("table_jumpers", USUAL, seed=3, **HERE)
def table_jumpers(k):
    """A table with piles of folded clothes, a dummy without a head in the middle."""
    with k.ink("#e6e1d6", rough=0.4):
        k.box(1.4, 0.75, 0.05, 0, 0, 0.72, bottom=True), k.box(1.2, 0.6, 0.04, 0, 0, 0.2, bottom=True)
        for a in (-1, 1):
            for b in (-1, 1):
                k.box(0.05, 0.05, 0.72, a * 0.62, b * 0.3)
    for x in np.linspace(-0.52, 0.52, 4):
        for y in (-0.2, 0.17):
            folded(k, x, y, 0.77, int(k.rng.integers(2, 6)))
        folded(k, x, -0.05, 0.24, int(k.rng.integers(3, 7)))
    with k.ink("#3d4a5e", rough=0.9):
        k.lathe([(0.13, 0.1), (0.15, 0.2), (0.13, 0.36), (0.17, 0.52), (0.16, 0.6), (0.06, 0.66), (0.05, 0.7), (0, 0.7)], 20, 0, 0.0, 1.0)


# ---- shelves in the middle of a shop ----
def gondola(k, kinds, w=1.5, h=1.5, levels=4, ink="#e4e4e0"):
    for z in shelves(k, w, h, 0.42, levels, ink):
        stock(k, -w / 2 + 0.03, w / 2 - 0.03, -0.08, z, (h - 0.06) / levels - 0.05, kinds, 0.2)
        with k.ink("#f2d21c", rough=0.5):
            for x in np.arange(-w / 2 + 0.12, w / 2, 0.21):
                k.box(0.06, 0.003, 0.035, x, -0.213, z - 0.033)


@thing("gondola_food", USUAL, **HERE)
def gondola_food(k):
    gondola(k, ("box", "tin", "bag", "jar", "bottle"))


@thing("gondola_drink", USUAL, seed=7, **HERE)
def gondola_drink(k):
    gondola(k, ("bottle", "bottle", "slim", "carton", "big"))


@thing("gondola_care", USUAL, seed=9, **HERE)
def gondola_care(k):
    """Bottles and boxes of a chemist's shop: small, white and in pale colours."""
    gondola(k, ("slim", "slim", "carton", "box", "roll"), levels=5, ink="#fbfbfa")


@thing("gondola_tools", USUAL, seed=11, **HERE)
def gondola_tools(k):
    """Tins of paint, boxes with screws, buckets on top."""
    gondola(k, ("tin", "big", "box", "tin"), h=1.35, levels=3, ink="#c9b28a")
    for x, c in ((-0.45, "#26282b"), (0.0, "#c8231f"), (0.45, "#2d62a3")):
        with k.ink(c, rough=0.4):
            k.lathe([(0.11, 0), (0.15, 0.26), (0.155, 0.26), (0.13, 0.24), (0, 0.2)], 18, x, 0, 1.35)


@thing("stand_fruit", USUAL, seed=2, **HERE)
def stand_fruit(k):
    """A slanting stand with crates of fruit and vegetables."""
    names = list(FRUIT)
    with k.ink("#3f5b3d", rough=0.6):
        k.box(1.62, 0.5, 0.5, 0, 0.1), k.box(1.62, 0.3, 0.82, 0, 0.3), k.box(1.62, 0.06, 1.2, 0, 0.48)
    for row, (y, z) in enumerate(((-0.12, 0.52), (0.18, 0.84))):
        for i in range(4):
            x = -0.6 + 0.4 * i
            crate(k, 0.38, 0.32, 0.12, x, y, z, tilt=20)
            r, c = FRUIT[names[(i + row * 4) % 8]]
            with k.at(x, y, z, pitch=20):
                heap(k, r, 0.36, 0.3, 0, 0, 0.055, c)
    for x in (-0.6, -0.2, 0.2, 0.6):
        k.card(0.14, 0.09, x, 0.445, 1.08, P.sign("%d Ft" % k.some(399, 699, 990), 28, 18, "#1f2a22", "#f6f1e0"))


@thing("stand_flowers", USUAL, seed=2, **HERE)
def stand_flowers(k):
    """Buckets with cut flowers on a stand of three steps."""
    from fronts import BLOOM
    with k.ink("#5b4a38", rough=0.7):
        for i, (y, z) in enumerate(((-0.3, 0.12), (0.02, 0.42), (0.34, 0.74))):
            k.box(1.6, 0.32, z, 0, y)
    for i, (y, z) in enumerate(((-0.3, 0.12), (0.02, 0.42), (0.34, 0.74))):
        for j, x in enumerate(np.linspace(-0.62, 0.62, 5)):
            bucket(k, x, y, z, "#3a4045", 0.1, 0.22, BLOOM[(i * 3 + j) % 7], 20, 0.27)


@thing("table_books", USUAL, seed=2, **HERE)
def table_books(k):
    """A table with piles of books and some that stand."""
    with k.ink("#6b4426", rough=0.45):
        k.box(1.5, 0.8, 0.05, 0, 0, 0.75, bottom=True), k.box(1.4, 0.7, 0.08, 0, 0, 0.67)
        for a in (-1, 1):
            for b in (-1, 1):
                k.box(0.07, 0.07, 0.75, a * 0.68, b * 0.32)
    for y in (-0.27, 0.0, 0.26):
        x = -0.66
        while x < 0.66:
            w, c = k.between(0.13, 0.18), k.some(*WRAPS)
            n = int(k.rng.integers(2, 8 if y < 0.2 else 12))
            for q in range(n):
                with k.ink(c, rough=0.4):
                    k.box(w, 0.22, 0.021, x + w / 2 + k.between(-0.006, 0.006), y, 0.8 + q * 0.0235)
                with k.ink("#f2ecdc"):
                    k.box(w * 0.98, 0.21, 0.0025, x + w / 2, y, 0.821 + q * 0.0235)
            if k.rng.random() < 0.35:
                book(k, x + w / 2, y + 0.05, 0.8 + n * 0.0235, w, w * 1.45, 0.02)
            x += w + 0.03


# ---- hair, health, sport ----
@thing("chair_barber", USUAL, paint=True, **HERE)
def chair_barber(k):
    """The place of a hairdresser: a padded chair on a steel foot before a tall mirror with a small shelf."""
    with k.at(0, 0.42, 0):
        with k.ink("B", rough=0.4):
            k.box(0.86, 0.06, 1.95, 0, 0.05, 0)
        with k.ink("C0.62", rough=0.04, metal=1.0):
            k.box(0.7, 0.012, 1.1, 0, 0.012, 0.8)
        with k.ink("C1.0", kind="light", bright=1.2):
            for s in (-1, 1):
                k.box(0.035, 0.015, 1.1, s * 0.385, 0.01, 0.8)
        with k.ink("B0.9", rough=0.4):
            k.box(0.86, 0.24, 0.035, 0, -0.08, 0.72, bottom=True)
        for i in range(5):
            bottle(k, -0.33 + 0.08 * i, -0.1, 0.755, k.between(0.16, 0.24), 0.026, k.some("A0.9", "C0.9", "C0.3"), None, "C0.8", 0.12)
    _chair_barber(k, "A", "C0.75")


def _chair_barber(k, pad, steel, x=0, y=-0.18, yaw=18):
    with k.at(x, y, 0, yaw=yaw + 180):
        with k.ink(steel, rough=0.15):
            k.lathe([(0.27, 0), (0.27, 0.02), (0.06, 0.05), (0.045, 0.08), (0.045, 0.4)], 20)
            for s in (-1, 1):
                k.tube([(s * 0.29, 0.16, 0.45), (s * 0.29, 0.16, 0.68), (s * 0.29, -0.2, 0.68)], 0.016, 6)
            k.tube([(-0.16, -0.3, 0.4), (-0.16, -0.46, 0.16), (0.16, -0.46, 0.16), (0.16, -0.3, 0.4)], 0.013, 6)
        with k.ink(pad, rough=0.35):
            soft(k, 0.52, 0.5, 0.15, 0, -0.02, 0.4, 0.3)
            with k.at(0, 0.22, 0.52, pitch=-9):
                soft(k, 0.5, 0.12, 0.48, 0, 0, 0, 0.3)
            for s in (-1, 1):
                soft(k, 0.06, 0.34, 0.05, s * 0.29, -0.02, 0.68, 0.4)


@thing("haircut", USUAL, open_only=True, **HERE)
def haircut(k):
    """Somebody has the hair cut: the client under a cape, seen from the side, the hairdresser behind."""
    _chair_barber(k, "#1c1c1f", "#c3c7ca", 0, 0, -88)
    someone(k, "woman", ["head_bob", "top_jumper", "bottom_slim"], "#5b6b86", "#2b3142", "#8a5a2c", "sit", 0.1, x=-0.02, y=0.0, z=0.1, yaw=92)
    with k.ink("#5b6b86", rough=0.8), k.at(0.1, 0, 0.1, pitch=0, yaw=0):                               # cape: over the shoulders and the knees, open at the neck
        k.lathe([(0.36, 0.40), (0.34, 0.52), (0.28, 0.66), (0.24, 0.80), (0.225, 0.98), (0.16, 1.08), (0.075, 1.13)], 24, -0.06, 0, 0)
    with k.ink("#eceae4", rough=0.9):                               # paper round the neck
        k.lathe([(0.078, 1.12), (0.066, 1.17)], 16, -0.0, 0, 0.1)
    someone(k, "man", ["head_curly", "top_tee", "bottom_straight"], "#1d1e22", "#26282e", "#1f1712", "talk", 0.32, x=-0.5, y=0.12, yaw=66)


@thing("desk_clerk", USUAL, open_only=True, **HERE)
def desk_clerk(k):
    """Somebody at a desk behind a screen, a lamp, papers."""
    with k.ink("#d9d2c4", rough=0.4):
        k.box(1.5, 0.72, 0.03, 0, 0, 0.715, bottom=True), k.box(1.3, 0.02, 0.42, 0, 0.28, 0.28)
    with k.ink("#5b5f63", rough=0.4):
        for s in (-1, 1):
            k.box(0.05, 0.66, 0.71, s * 0.7, 0)
    with k.ink("#1b1c1f", rough=0.3):
        k.box(0.56, 0.03, 0.34, 0.24, -0.1, 0.88), k.box(0.05, 0.04, 0.15, 0.24, -0.09, 0.745), k.box(0.24, 0.18, 0.012, 0.24, -0.09, 0.745)
    with k.ink("#f4f3ee"):
        for i in range(4):
            k.box(0.21, 0.29, 0.012, -0.45 + 0.012 * i, -0.08, 0.745 + 0.0125 * i)
    with k.ink("#c8352b", rough=0.4):
        k.lathe([(0.035, 0), (0.038, 0.09), (0.034, 0.09)], 12, -0.18, -0.16, 0.745)
    someone(k, "woman", ["head_long", "top_blazer", "bottom_slim"], "#3c4a63", "#23262f", "#6b4020", "sit", 0.15, x=-0.1, y=0.52, z=0.03)
    with k.ink("#22252a", rough=0.7):
        soft(k, 0.46, 0.09, 0.55, -0.1, 0.72, 0.55, 0.35)


@thing("desk", USUAL, paint=True, **HERE)
def desk(k):
    """A desk with a screen and an empty chair, a cupboard with drawers."""
    with k.ink("B", rough=0.4):
        k.box(1.5, 0.72, 0.03, 0, 0, 0.715, bottom=True), k.box(0.42, 0.6, 0.62, 0.5, 0, 0.06)
    with k.ink("C0.35", rough=0.4):
        k.box(0.05, 0.66, 0.71, -0.7, 0), k.box(0.62, 0.03, 0.36, -0.12, 0.12, 0.88), k.box(0.05, 0.04, 0.15, -0.12, 0.13, 0.745), k.box(0.24, 0.18, 0.012, -0.12, 0.12, 0.745)
    with k.ink("C0.9"):
        k.box(0.44, 0.15, 0.015, -0.12, -0.14, 0.745), k.box(0.22, 0.3, 0.04, 0.45, -0.05, 0.745)
    with k.ink("A", rough=0.85):
        with k.at(-0.15, -0.55, 0, yaw=165):
            soft(k, 0.48, 0.46, 0.1, 0, 0, 0.42, 0.35)
            with k.at(0, 0.23, 0.5, pitch=-8):
                soft(k, 0.44, 0.08, 0.52, 0, 0, 0, 0.35)
    with k.ink("C0.2", rough=0.4):
        k.lathe([(0.03, 0.06), (0.03, 0.44)], 10, -0.15, -0.55)
        for a in range(5):
            t = a * 1.2566
            k.beam((-0.15, -0.55, 0.08), (-0.15 + 0.28 * math.cos(t), -0.55 + 0.28 * math.sin(t), 0.04), 0.035)


@thing("reception", USUAL, paint=True, **HERE)
def reception(k):
    """A reception desk with a lit front, a lamp and a bell."""
    with k.ink("B", rough=0.35, pattern="grain_v", size=(1, 1), colour2="B0.8"):
        k.box(2.0, 0.6, 1.06, 0, 0, 0.06)
    with k.ink("C1.0", kind="light", bright=0.9):
        k.box(1.96, 0.02, 0.03, 0, -0.3, 0.05)
    with k.ink("C0.85", rough=0.2):
        k.box(2.1, 0.7, 0.05, 0, 0, 1.12, bottom=True)
    with k.ink("A", rough=0.6):
        k.box(1.2, 0.015, 0.6, 0, -0.306, 0.3)
    with k.ink("C0.4", rough=0.3):
        k.lathe([(0.09, 0), (0.09, 0.015), (0.012, 0.03), (0.012, 0.3)], 14, 0.72, 0, 1.17), k.box(0.4, 0.03, 0.28, -0.4, 0.12, 1.2)
    with k.ink("C1.0", rough=0.8):
        k.lathe([(0.16, 0.26), (0.1, 0.46)], 18, 0.72, 0, 1.17)
    with k.ink("C0.7", rough=0.15):
        k.lathe([(0.05, 0), (0.05, 0.01), (0.04, 0.035), (0, 0.045)], 14, 0.1, -0.15, 1.17)


@thing("sofa", USUAL, paint=True, **HERE)
def sofa(k):
    """A sofa with cushions, a low table before it."""
    with k.at(0, 0.3, 0):
        with k.ink("A", rough=0.9):
            soft(k, 1.9, 0.82, 0.26, 0, 0, 0.12, 0.15)
            for s in (-1, 1):
                soft(k, 0.82, 0.62, 0.16, s * 0.42, -0.08, 0.34, 0.25), soft(k, 0.2, 0.82, 0.44, s * 0.94, 0, 0.14, 0.25)
                with k.at(s * 0.42, 0.27, 0.4, pitch=-12):
                    soft(k, 0.84, 0.2, 0.46, 0, 0, 0, 0.3)
        with k.ink("C0.95", rough=0.9):
            with k.at(-0.6, 0.06, 0.48, pitch=-20, yaw=12):
                soft(k, 0.4, 0.13, 0.38, 0, 0, 0, 0.5)
        with k.ink("B0.6"):
            for s in (-1, 1):
                k.box(0.05, 0.05, 0.13, s * 0.8, -0.3)
    with k.ink("B", rough=0.35):
        k.box(0.9, 0.5, 0.035, 0.05, -0.55, 0.38, bottom=True)
        for a in (-1, 1):
            for b in (-1, 1):
                k.box(0.04, 0.04, 0.38, 0.05 + a * 0.4, -0.55 + b * 0.2)
    with k.ink("C0.9", rough=0.3):
        k.box(0.22, 0.28, 0.015, 0.2, -0.55, 0.415), k.lathe([(0.07, 0), (0.1, 0.05), (0, 0.03)], 14, -0.18, -0.52, 0.415)


@thing("waiting", USUAL, paint=True, **HERE)
def waiting(k):
    """A row of chairs in a waiting room, magazines on a small table."""
    with k.ink("C0.6", rough=0.3):
        k.box(1.75, 0.05, 0.05, -0.05, 0.0, 0.34, bottom=True)
        for x in (-0.75, 0.6):
            k.box(0.05, 0.05, 0.34, x, 0), k.box(0.05, 0.5, 0.03, x, 0, 0)
    for i in range(3):
        with k.ink("A", rough=0.6):
            soft(k, 0.48, 0.45, 0.08, -0.65 + 0.52 * i, -0.02, 0.39, 0.3)
            with k.at(-0.65 + 0.52 * i, 0.22, 0.48, pitch=-10):
                soft(k, 0.48, 0.06, 0.4, 0, 0, 0, 0.3)
    with k.ink("B", rough=0.4):
        k.box(0.44, 0.44, 0.04, 0.86, 0, 0.4, bottom=True), k.box(0.06, 0.4, 0.4, 0.86, 0)
    for i in range(3):
        with k.ink(["A0.7", "C0.95", "B0.8"][i], rough=0.3):
            k.box(0.21, 0.28, 0.01, 0.84 + 0.02 * i, 0, 0.44 + 0.011 * i)


@thing("school", USUAL, paint=True, **HERE)
def school(k):
    """Two school tables with chairs."""
    for x in (-0.46, 0.46):
        with k.ink("B", rough=0.4):
            k.box(0.75, 0.5, 0.03, x, 0, 0.7, bottom=True)
        with k.ink("A0.8", rough=0.3):
            for s in (-1, 1):
                k.tube([(x + s * 0.33, -0.2, 0.7), (x + s * 0.33, -0.2, 0.02), (x + s * 0.33, 0.2, 0.02), (x + s * 0.33, 0.2, 0.7)], 0.014, 6)
        with k.ink("C0.95"):
            k.box(0.21, 0.29, 0.01, x - 0.1, 0, 0.73), k.box(0.15, 0.2, 0.02, x + 0.17, 0.05, 0.73)
        plain_chair(k, x, 0.5, 0, "A0.8", "B0.95", 2, 0.4, 0.82)


@thing("children", USUAL, **HERE)
def children(k):
    """A kindergarten: a low table with small chairs in bright colours, blocks, a paper sun on a stand."""
    with k.ink("#e3c08a", rough=0.5):
        k.lathe([(0.55, 0.46), (0.56, 0.47), (0.56, 0.49), (0, 0.495)], 28)
        for a in (0.6, 2.2, 3.8, 5.4):
            k.box(0.05, 0.05, 0.46, 0.42 * math.cos(a), 0.42 * math.sin(a))
    for x, y, a, c in ((-0.78, 0.02, 90, "#d9442f"), (0.78, 0.0, -90, "#2d7fc1"), (-0.3, 0.66, 10, "#e6b52c"), (0.35, 0.64, -8, "#3b9a4a")):
        with k.at(x, y, 0, scale=0.68):
            plain_chair(k, 0, 0, a, c, c, 2, 0.35, 0.86)
    for i, (x, z) in enumerate(((-0.15, 0), (-0.06, 0), (0.03, 0), (-0.1, 0.085), (0.0, 0.085), (-0.05, 0.17))):
        with k.ink(WRAPS[(i * 5) % 14], rough=0.5):
            k.box(0.082, 0.082, 0.082, x, -0.1, 0.495 + z)
    with k.ink("#a5713c", rough=1.0):
        soft(k, 0.14, 0.12, 0.16, 0.28, -0.05, 0.49, 0.85, 10), ball(k, 0.06, 0.28, -0.06, 0.69, 0.95, 10), ball(k, 0.022, 0.24, -0.05, 0.745, 1, 6), ball(k, 0.022, 0.32, -0.05, 0.745, 1, 6)


@thing("treadmill", USUAL, **HERE)
def treadmill(k):
    """Two machines of a gym: a treadmill and a bicycle."""
    dark, steel = "#1d1e21", "#8f959a"
    with k.at(-0.5, 0, 0, yaw=-28):
        with k.ink(dark, rough=0.5):
            k.box(0.72, 1.7, 0.16, 0, 0.1), k.box(0.76, 0.16, 0.3, 0, -0.66, 0.0), soft(k, 0.66, 0.1, 0.34, 0, -0.62, 1.12, 0.4)
        with k.ink("#3a3d42"):
            k.box(0.5, 1.4, 0.012, 0, 0.18, 0.16)
        with k.ink(steel, rough=0.3):
            for s in (-1, 1):
                k.beam((s * 0.33, -0.62, 0.1), (s * 0.31, -0.58, 1.25), 0.06), k.tube([(s * 0.32, -0.58, 1.0), (s * 0.34, 0.05, 0.96)], 0.022, 7)
    with k.at(0.62, 0.05, 0, yaw=60):
        with k.ink(steel, rough=0.3):
            k.beam((0, -0.45, 0.04), (0, 0.45, 0.04), 0.07), k.beam((0, -0.3, 0.3), (0, 0.18, 0.62), 0.06), k.beam((0, 0.18, 0.05), (0, 0.25, 0.95), 0.05), k.beam((0, -0.35, 0.05), (0, -0.4, 1.12), 0.05)
            k.box(0.5, 0.06, 0.05, 0, 0.45), k.box(0.5, 0.06, 0.05, 0, -0.45), k.tube([(-0.22, -0.3, 1.18), (-0.1, -0.46, 1.14), (0.1, -0.46, 1.14), (0.22, -0.3, 1.18)], 0.018, 6)
        with k.ink("#c8352b", rough=0.4):
            with k.at(0, -0.3, 0.36, roll=90):
                k.lathe([(0, -0.03), (0.24, -0.03), (0.25, 0), (0.24, 0.03), (0, 0.03)], 24)
        with k.ink(dark):
            soft(k, 0.2, 0.28, 0.08, 0, 0.27, 0.95, 0.6)


@thing("weights", USUAL, **HERE)
def weights(k):
    """A rack of dumb-bells and a bench with a bar."""
    with k.ink("#2a2c30", rough=0.5):
        for z in (0.35, 0.72):
            k.box(1.7, 0.36, 0.04, 0, 0.35, z, bottom=True)
        for s in (-1, 1):
            k.box(0.06, 0.4, 0.95, s * 0.86, 0.35)
    for z in (0.39, 0.76):
        for i in range(6):
            r = 0.05 + 0.007 * i + (0.02 if z < 0.5 else 0)
            for s in (-0.055, 0.055):
                with k.at(-0.68 + 0.27 * i + s, 0.3, z + r, roll=90), k.ink("#17181a", rough=0.5):
                    k.lathe([(0, -0.03), (r, -0.03), (r, 0.03), (0, 0.03)], 12)
            with k.ink(STEEL, rough=0.2):
                k.tube([(-0.76 + 0.27 * i, 0.3, z + r), (-0.6 + 0.27 * i, 0.3, z + r)], 0.013, 6)
    with k.ink("#b3262a", rough=0.4):
        soft(k, 1.15, 0.3, 0.1, 0, -0.3, 0.4, 0.25)
    with k.ink("#8f959a", rough=0.3):
        for s in (-1, 1):
            k.box(0.05, 0.4, 0.04, s * 0.45, -0.3), k.box(0.05, 0.05, 0.4, s * 0.45, -0.3)


# ---- other trades ----
@thing("washers", USUAL, **HERE)
def washers(k):
    """Washing machines in a row, their round doors to the street."""
    for i in range(3):
        x = -0.68 + 0.68 * i
        with k.ink("#eceded", rough=0.3):
            k.box(0.64, 0.6, 1.0, x, 0)
        with k.ink("#c3c7ca", rough=0.25):
            k.box(0.62, 0.012, 0.14, x, -0.306, 0.84)
        with k.at(x, -0.3, 0.45, pitch=90):
            with k.ink("#a9aeb2", rough=0.2, metal=1.0):
                k.lathe([(0.22, 0), (0.22, 0.03), (0.17, 0.045), (0.16, 0.02)], 26)
            with k.ink("#26303a", rough=0.03):
                k.lathe([(0.165, 0.02), (0.1, 0.035), (0, 0.04)], 26)
        with k.ink(["#c8231f", "#2d62a3", "#26282b"][i]):
            k.box(0.12, 0.004, 0.05, x - 0.18, -0.314, 0.885)
    with k.ink("#d9cdb4", rough=0.9):
        k.lathe([(0.2, 0), (0.26, 0.3), (0.24, 0.3), (0.18, 0.05)], 18, 0.35, -0.1, 1.0)
    for _ in range(9):
        with k.ink(k.some("#f2f0ea", "#7b9ab5", "#c98f8a", "#e9e2cf"), rough=1):
            soft(k, 0.2, 0.17, 0.11, 0.35 + k.between(-0.09, 0.09), -0.1 + k.between(-0.09, 0.09), 1.2 + k.between(0, 0.12), 0.8, 8)


@thing("ladder", USUAL, **HERE)
def ladder(k):
    """An empty shop that waits: a ladder, buckets, boards, a sack."""
    with k.ink("#c9ccce", rough=0.35):
        for s in (-1, 1):
            k.beam((-0.25 + s * 0.24, -0.3, 0), (-0.25 + s * 0.17, 0.0, 1.85), 0.05, 0.025), k.beam((-0.25 + s * 0.24, 0.4, 0), (-0.25 + s * 0.17, 0.05, 1.8), 0.04, 0.02)
        for i in range(6):
            t = (i + 0.7) / 6.6
            k.box(0.42 - 0.12 * t, 0.09, 0.025, -0.25, -0.3 + 0.3 * t, 1.85 * t, bottom=True)
    for x, y, c in ((0.3, -0.2, "#e9e6df"), (0.56, -0.05, "#26282b")):
        with k.ink(c, rough=0.5):
            k.lathe([(0.12, 0), (0.15, 0.28), (0.155, 0.28), (0.13, 0.25), (0, 0.22)], 18, x, y)
    with k.ink("#b48a55", rough=0.8):
        for i in range(4):
            with k.at(0.42 + 0.07 * i, 0.45 + 0.012 * i, 0, roll=5):
                k.box(0.14, 0.02, 1.7 - 0.15 * i)
    with k.ink("#cfc6b2", rough=0.9):
        soft(k, 0.44, 0.28, 0.2, 0.72, 0.1, 0, 0.55)


@thing("palm", USUAL, **HERE)
def palm(k):
    """A large plant in a pot."""
    pot_plant(k, 0, 0, 0, 1.45, "#5b5148", "#3a6b38", "palm", 0.17)


@thing("rubber_tree", USUAL, seed=4, **HERE)
def rubber_tree(k):
    with k.ink("#e4e1da", rough=0.5):
        k.lathe([(0.15, 0), (0.19, 0.34), (0.17, 0.34), (0, 0.31)], 20)
    with k.ink("#6b5038"):
        k.tube([(0, 0, 0.3), (0.02, 0, 1.0), (-0.02, 0, 1.6)], [0.02, 0.016, 0.012], 6)
    with k.ink("#2f5a34", rough=0.35):
        for i in range(30):
            z = 0.5 + 1.15 * i / 30
            leaves(k, 0.0, 0.0, z, 2, 0.3, 0.02, 0.5)


@thing("showcase", USUAL, **HERE)
def showcase(k):
    """An upright glass case with lit boards: jewels, china, gifts."""
    with k.ink("#3b2a1e", rough=0.35):
        k.box(1.3, 0.45, 0.5), k.box(1.3, 0.45, 0.08, 0, 0, 1.82, bottom=True), k.box(1.3, 0.02, 1.32, 0, 0.21, 0.5)
        for s in (-1, 1):
            k.box(0.03, 0.45, 1.34, s * 0.635, 0, 0.5)
    with k.ink("#fff0cf", kind="light", bright=2.6):
        k.box(1.2, 0.05, 0.015, 0, -0.15, 1.8, bottom=True)
    for z in (0.5, 0.92, 1.36):
        if z > 0.6:
            with k.ink("#cfe0de", rough=0.05):
                k.box(1.24, 0.38, 0.012, 0, 0, z)
        for x in np.linspace(-0.5, 0.5, 6):
            t, c = int(k.rng.integers(4)), k.some("#f1ece0", "#2f5c94", "#c9a24a", "#8a2f35", "#dfe3e6", "#3d6b45")
            with k.ink(c, rough=0.15, metal=1.0 if c == "#c9a24a" else 0.0):
                if t == 0:
                    k.lathe([(0.03, 0), (0.06, 0.06), (0.03, 0.15), (0.045, 0.2)], 16, x, 0, z + 0.012)
                elif t == 1:
                    k.lathe([(0.04, 0), (0.012, 0.03), (0.012, 0.08), (0.055, 0.12), (0.05, 0.16)], 16, x, 0, z + 0.012)
                elif t == 2:
                    with k.at(x, 0.05, z + 0.012, pitch=75):
                        plate(k, 0, 0.09, 0, 0.09, c)
                else:
                    ball(k, 0.05, x, 0, z + 0.06, 1.0, 12)
    pane(k, 1.24, 1.3, 0, -0.22, 0.5)


@thing("fridge", USUAL, glow=0.6, seed=6, **HERE)
def fridge(k):
    """A tall cooler with a glass door, lit inside, full of drinks."""
    with k.ink("#d9dcde", rough=0.3):
        k.box(1.3, 0.6, 0.14), k.box(1.3, 0.6, 0.2, 0, 0, 1.8), k.box(1.3, 0.03, 1.7, 0, 0.29, 0.12)
        for s in (-1, 0, 1):
            k.box(0.05, 0.6, 1.7, s * 0.63, 0, 0.13)
    k.card(1.2, 0.14, 0, -0.305, 1.83, P.sign("HIDEG ITALOK", 240, 28, "#1f5fa8", "#ffffff"), kind="light", bright=0.9)
    with k.ink("#f3fbff", kind="light", bright=3.0):
        for x in (-0.6, -0.03, 0.03, 0.6):
            k.box(0.02, 0.02, 1.6, x, -0.18, 0.16)
    for i in range(5):
        z = 0.15 + 0.325 * i
        with k.ink("#eef2f4", rough=0.4):
            k.box(1.2, 0.45, 0.012, 0, 0.05, z)
        stock(k, -0.59, -0.04, -0.02, z + 0.012, 0.3, ("bottle", "slim", "tin", "carton"), 0.08), stock(k, 0.04, 0.59, -0.02, z + 0.012, 0.3, ("bottle", "slim", "tin"), 0.08)
    pane(k, 0.56, 1.64, -0.31, -0.27, 0.14, "#e4f2f6"), pane(k, 0.56, 1.64, 0.31, -0.27, 0.14, "#e4f2f6")


@thing("bikes", USUAL, seed=2, **HERE)
def bikes(k):
    """Bicycles in a row, turned a little."""
    import small
    for x, a in ((-0.45, 62), (0.25, 60)):
        with k.at(x, 0.0, 0, yaw=a):
            small.bike(k)


@thing("cages", USUAL, glow=0.35, **HERE)
def cages(k):
    """A pet shop: an aquarium with light, cages above, sacks below."""
    with k.ink("#2b2d31", rough=0.5):
        k.box(1.4, 0.45, 0.72), k.box(1.4, 0.45, 0.05, 0, 0, 1.24, bottom=True)
    with k.ink("#2f86a8", kind="light", bright=0.75):
        k.box(1.34, 0.02, 0.46, 0, 0.16, 0.74)
    with k.ink("#d9c795", rough=0.9):
        k.box(1.34, 0.36, 0.05, 0, -0.02, 0.73)
    with k.ink("#3f8a4a", rough=0.6):
        for x in (-0.5, -0.4, 0.1, 0.5):
            leaves(k, x, 0.05, 0.88, 14, 0.14, 0.09, 1.2)
    for _ in range(12):
        with k.ink(k.some("#f07a24", "#f2c832", "#d8dde2", "#d9442f"), rough=0.3):
            x, z = k.between(-0.6, 0.6), k.between(0.85, 1.14)
            soft(k, 0.06, 0.02, 0.032, x, -0.05, z, 0.8, 7), k.face([(x + 0.026, -0.05, z + 0.016), (x + 0.05, -0.05, z), (x + 0.05, -0.05, z + 0.034)])
    with k.ink("#dff0f2", rough=0.02, kind="glass"):
        k.mesh([[-0.68, -0.21, 0.73], [0.68, -0.21, 0.73], [0.68, -0.21, 1.23], [-0.68, -0.21, 1.23]], [[0, 1, 2], [0, 2, 3]])
    for x in (-0.36, 0.36):
        with k.ink("#b9bdc0", rough=0.3):
            for i in range(13):
                k.box(0.004, 0.004, 0.5, x - 0.3 + 0.05 * i, -0.18, 1.3)
            for z in (1.3, 1.55, 1.8):
                k.box(0.62, 0.006, 0.006, x, -0.18, z, bottom=True)
        with k.ink("#8a8f94"):
            k.box(0.64, 0.4, 0.04, x, 0, 1.28), k.box(0.64, 0.4, 0.03, x, 0, 1.8), k.box(0.62, 0.01, 0.5, x, 0.19, 1.3)
        with k.ink(["#e6c52c", "#5aa34a"][int(x > 0)]):
            soft(k, 0.05, 0.09, 0.07, x, 0, 1.52, 0.8, 8), ball(k, 0.024, x, -0.03, 1.605, 1, 8)
    for x, c in ((-0.42, "#b8341f"), (0.05, "#3b8a4a"), (0.45, "#2d62a3")):
        with k.ink(c, rough=0.45):
            soft(k, 0.36, 0.16, 0.5, x, -0.31, 0, 0.35)
        k.card(0.24, 0.24, x, -0.395, 0.13, P.sign("TÁP", 40, 40, "#f2efe6", c))


@thing("sideboard", USUAL, paint=True, **HERE)
def sideboard(k):
    """A furniture shop: a low cupboard with a lamp and a mirror above, a rug in front."""
    with k.ink("B", rough=0.4, pattern="grain_u", size=(1, 1), colour2="B0.75"):
        k.box(1.6, 0.45, 0.6, 0, 0.1, 0.18)
    with k.ink("B0.6", rough=0.4):
        for x in (-0.27, 0.27):
            k.box(0.01, 0.01, 0.56, x, -0.13, 0.2)
        for a in (-1, 1):
            for b in (-1, 1):
                k.lathe([(0.014, 0), (0.022, 0.18)], 8, a * 0.7, 0.1 + b * 0.17)
    with k.ink("C0.85", rough=0.3):
        k.lathe([(0.07, 0), (0.09, 0.1), (0.03, 0.22), (0.02, 0.26)], 18, -0.52, 0.1, 0.78)
    with k.ink("C1.0", rough=0.9):
        k.lathe([(0.19, 0.24), (0.13, 0.48)], 22, -0.52, 0.1, 0.78)
    with k.ink("B", rough=0.35):
        a = np.linspace(0, 2 * math.pi, 31)
        k.tube(np.column_stack([0.2 + 0.35 * np.cos(a), np.full(31, 0.33), 1.35 + 0.35 * np.sin(a)]), 0.022, 7)
    with k.ink("C0.55", rough=0.05, metal=1.0):
        k.mesh([[0.2 + 0.34 * math.cos(t), 0.33, 1.35 + 0.34 * math.sin(t)] for t in a[:-1]], [[0, i, i + 1] for i in range(1, 29)])
    for i, x in enumerate((0.3, 0.42, 0.52)):
        with k.ink(["A0.9", "C0.9", "A0.6"][i], rough=0.3):
            k.lathe([(0.03, 0), (0.05, 0.05 + 0.03 * i), (0.02, 0.14 + 0.05 * i), (0.028, 0.17 + 0.05 * i)], 14, x, 0.05, 0.78)


@thing("bed", USUAL, paint=True, **HERE)
def bed(k):
    """A bed with cushions and a cover."""
    with k.ink("B", rough=0.45):
        k.box(1.7, 0.08, 1.0, 0, 1.0), k.box(1.7, 2.0, 0.3, 0, 0, 0.06)
    with k.ink("C1.0", rough=0.95):
        soft(k, 1.66, 1.96, 0.24, 0, 0, 0.32, 0.15)
        for s in (-1, 1):
            soft(k, 0.72, 0.42, 0.2, s * 0.4, 0.7, 0.52, 0.45)
    with k.ink("A", rough=0.95):
        soft(k, 1.72, 1.15, 0.27, 0, -0.42, 0.31, 0.12)


@thing("copier", USUAL, paint=True, **HERE)
def copier(k):
    """A large photocopier beside a cupboard with reams of paper."""
    with k.at(-0.42, 0, 0):
        with k.ink("C0.85", rough=0.4):
            k.box(0.64, 0.62, 0.6, 0, 0, 0.05), k.box(0.64, 0.1, 0.2, 0, 0.26, 0.65), k.box(0.1, 0.62, 0.2, 0.27, 0, 0.65), k.box(0.68, 0.64, 0.2, 0, 0, 0.83, bottom=True)
        with k.ink("C0.3", rough=0.4):
            k.box(0.66, 0.6, 0.09, 0, 0.0, 1.035), k.box(0.4, 0.34, 0.07, -0.08, 0.05, 1.125)
        with k.ink("C0.55", rough=0.5):
            for i in range(3):
                k.box(0.62, 0.01, 0.008, 0, -0.312, 0.18 + 0.15 * i, bottom=True), k.box(0.16, 0.012, 0.018, 0, -0.314, 0.27 + 0.15 * i - 0.05, bottom=True)
        with k.ink("C1.0", rough=0.8):
            k.box(0.3, 0.42, 0.03, -0.08, -0.06, 0.65)
        with k.ink("C0.12", rough=0.2), k.at(0.12, -0.33, 0.98, pitch=-35):
            k.box(0.3, 0.02, 0.13)
        with k.ink("A", kind="light", bright=1.0), k.at(0.08, -0.345, 0.99, pitch=-35):
            k.box(0.15, 0.004, 0.09, 0, -0.004, 0.02, bottom=True)
        with k.ink("C0.6", rough=0.5):
            k.box(0.26, 0.4, 0.015, -0.46, 0, 0.74, bottom=True)
        with k.ink("C1.0", rough=0.8):
            k.box(0.2, 0.3, 0.02, -0.46, 0, 0.755)
    with k.ink("B", rough=0.5):
        k.box(0.78, 0.5, 0.82, 0.42, 0.04)
    with k.ink("B0.7", rough=0.5):
        k.box(0.01, 0.006, 0.76, 0.42, -0.213, 0.03)
    for i in range(3):
        for j in range(int(k.rng.integers(2, 5))):
            with k.ink(["C1.0", "A0.9", "C0.85"][(i + j) % 3], rough=0.6):
                k.box(0.215, 0.3, 0.052, 0.17 + 0.25 * i, 0.02, 0.82 + 0.054 * j)


@thing("table_nails", USUAL, **HERE)
def table_nails(k):
    """A narrow white table with a lamp, a cushion for the hand and small bottles, a chair on either side."""
    with k.ink("#eeeae4", rough=0.25):
        k.box(1.0, 0.44, 0.035, 0, 0, 0.72, bottom=True), k.box(0.03, 0.4, 0.72, -0.47, 0), k.box(0.03, 0.4, 0.72, 0.47, 0), k.box(0.9, 0.02, 0.4, 0, 0.18, 0.32)
    with k.ink("#c9b08a", rough=0.3, metal=0.6):                     # lamp
        k.lathe([(0.06, 0), (0.06, 0.012), (0, 0.016)], 16, 0.32, 0.1, 0.755), k.tube([(0.32, 0.1, 0.77), (0.36, 0.1, 1.05), (0.12, 0.04, 1.17)], 0.008, 6)
    with k.ink("#fff6ea", kind="light", bright=1.6):
        k.box(0.3, 0.05, 0.015, 0.02, 0.03, 1.15, bottom=True)
    with k.ink("#c98f9a", rough=0.9):
        soft(k, 0.26, 0.11, 0.06, 0.0, -0.05, 0.755, 0.5)
    for j in range(2):
        for i in range(8):
            with k.ink(k.some("#c8231f", "#d9455a", "#7c2f5c", "#f0b8b0", "#e6b52c", "#4aa3b8", "#2a3550", "#d98fa0"), rough=0.1):
                k.lathe([(0.011, 0), (0.013, 0.035), (0.005, 0.042)], 8, -0.43 + 0.032 * i, 0.12 - 0.04 * j, 0.755)
            with k.ink("#1b1b1d", rough=0.3):
                k.lathe([(0.006, 0.042), (0.005, 0.075), (0, 0.075)], 6, -0.43 + 0.032 * i, 0.12 - 0.04 * j, 0.755)
    for s in (-1, 1):
        padded_chair(k, s * 0.78, -0.02, -90 * s, "#b98a8f", "#c9b08a", 0.84, 0.46)
