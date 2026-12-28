"""Lamps that hang from the ceiling.  z = 0 is the lower edge of the lamp; the cord up to the ceiling is drawn by the game (furnish.js).  They are seen from below."""
import math

import numpy as np

from parts import BRASS, ball
from thing import thing

HERE = dict(distance=6.0, eye=-0.7, hang=True, glow=1.0)
USUAL = 105
WARM, COLD = "#ffe3ad", "#f4faff"


@thing("lamp_dome", USUAL, **HERE)
def lamp_dome(k):
    """A dome of green metal, white inside, over the tables of old inns."""
    with k.ink("#23473a", rough=0.3):
        k.lathe([(0.2, 0.0), (0.2, 0.012), (0.17, 0.07), (0.11, 0.125), (0.045, 0.15), (0.035, 0.2), (0, 0.205)], 24)
    with k.ink("#fff2d4", kind="light", bright=0.95):
        k.lathe([(0, 0.1), (0.1, 0.09), (0.15, 0.055), (0.19, 0.004)], 24)
    with k.ink("#fff6e2", kind="light", bright=4):
        ball(k, 0.045, 0, 0, 0.03, 1.1, 12)


@thing("lamp_globe", USUAL, **HERE)
def lamp_globe(k):
    """A ball of milk glass."""
    with k.ink(WARM, kind="light", bright=1.25):
        ball(k, 0.13, 0, 0, 0.13, 1, 20)
    with k.ink(BRASS, rough=0.3):
        k.lathe([(0.05, 0.245), (0.05, 0.27), (0.02, 0.3), (0, 0.3)], 14)


@thing("lamp_shade", USUAL, **HERE)
def lamp_shade(k):
    """A shade of cloth that lets the light through."""
    with k.ink("#f2c98c", kind="light", bright=0.85):
        k.lathe([(0.21, 0), (0.15, 0.24)], 24)
    with k.ink("#fff1d2", kind="light", bright=2.5):
        k.lathe([(0, 0.03), (0.19, 0.02)], 24)
    with k.ink("#6b4a2c"):
        k.lathe([(0.213, 0), (0.213, 0.014)], 24), k.lathe([(0.153, 0.228), (0.153, 0.243)], 24)


@thing("lamp_bulbs", USUAL, **HERE)
def lamp_bulbs(k):
    """Three bare bulbs on cords of different length."""
    for x, z in ((-0.17, 0.06), (0.02, 0.0), (0.19, 0.12)):
        with k.ink("#ffd992", kind="light", bright=1.7):
            ball(k, 0.042, x, 0, z + 0.045, 1.15, 12)
        with k.ink("#1f1f20"):
            k.lathe([(0.018, 0.09), (0.018, 0.14), (0, 0.145)], 10, x, 0, z), k.tube([(x, 0, z + 0.14), (x, 0, 0.42)], 0.005, 5)


@thing("lamp_chandelier", USUAL, **HERE)
def lamp_chandelier(k):
    """A brass chandelier with six arms, as in old cafes and restaurants."""
    with k.ink(BRASS, rough=0.25, metal=1.0):
        k.lathe([(0, 0), (0.03, 0.02), (0.05, 0.07), (0.018, 0.12), (0.03, 0.2), (0.012, 0.27), (0.012, 0.42)], 14)
    for i in range(6):
        a = i * math.pi / 3 + 0.3
        c, s = math.cos(a), math.sin(a)
        with k.ink(BRASS, rough=0.25, metal=1.0):
            k.tube([(0.03 * c, 0.03 * s, 0.1), (0.14 * c, 0.14 * s, 0.04), (0.25 * c, 0.25 * s, 0.08), (0.27 * c, 0.27 * s, 0.15)], 0.009, 6), k.lathe([(0.035, 0.15), (0.04, 0.16), (0, 0.16)], 10, 0.27 * c, 0.27 * s)
        with k.ink(WARM, kind="light", bright=1.6):
            k.lathe([(0.026, 0.165), (0.045, 0.2), (0.04, 0.25), (0.02, 0.27), (0, 0.27)], 12, 0.27 * c, 0.27 * s)


@thing("lamp_tube", 90, **HERE)
def lamp_tube(k):
    """A cold tube in a white box, seen a little from below."""
    with k.ink(COLD, kind="light", bright=1.5):
        k.box(1.2, 0.1, 0.025, 0, 0, 0.0, bottom=True)
    with k.ink("#e6e8e8", rough=0.5):
        k.box(1.26, 0.18, 0.05, 0, 0, 0.025)


@thing("lamp_spots", 100, **HERE)
def lamp_spots(k):
    """A rail with four spots."""
    with k.ink("#2a2b2d", rough=0.4):
        k.box(1.5, 0.035, 0.03, 0, 0, 0.16)
    for x, a in ((-0.62, 20), (-0.2, -15), (0.22, 12), (0.62, -20)):
        with k.at(x, 0, 0.15, roll=a), k.ink("#2a2b2d", rough=0.35):
            k.lathe([(0.045, -0.13), (0.045, -0.02), (0.015, 0), (0, 0)], 14)
        with k.at(x, 0, 0.15, roll=a), k.ink("#fff3da", kind="light", bright=3):
            k.lathe([(0, -0.125), (0.04, -0.13)], 14)


@thing("lamp_ring", 95, **HERE)
def lamp_ring(k):
    """A thin ring of light, as in new offices and salons."""
    a = np.linspace(0, 2 * math.pi, 41)
    with k.ink("#fff8ea", kind="light", bright=1.5):
        k.tube(np.column_stack([0.36 * np.cos(a), 0.36 * np.sin(a), np.full(41, 0.02)]), 0.018, 8)
    with k.ink("#3a3b3d"):
        for t in (0.5, 2.6, 4.7):
            k.tube([(0.36 * math.cos(t), 0.36 * math.sin(t), 0.03), (0, 0, 0.5)], 0.003, 4)
