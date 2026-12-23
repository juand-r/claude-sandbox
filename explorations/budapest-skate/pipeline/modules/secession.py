"""Windows of the Art Nouveau houses of Budapest (1898-1914).  Sizes: docs/facades.json, author_file "secession".

What makes these fronts: windows as wide as high, of three lights with small panes in the transom; smooth walls with a few modelled fields instead of frames all around; soft edges.
"""
import math

import numpy as np
import shapely

from kit import arched, rect, segmental
from modules.balconies import SILL, arc, joinery, ledge, moulding, ornament
from modules.base import module

DEEP = 0.15                                                        # how far the windows lie behind the wall


def three_lights(k, p, side, transom, frame=0.07, post=0.10, rail=0.12, bar=0.026, grid=(3, 2), sides=2):
    """Window of three lights: narrow ones at the sides (glass `side` wide), two leaves in the middle, a transom light with small panes over the whole width.
    grid: small panes in each part of the transom light, across and up; sides: panes across a side light."""
    x0, z0, x1, z1 = p.bounds
    t, m = z0 + (z1 - z0) * transom, (x0 + x1) / 2
    at = x0 + frame + side + post / 2                              # middle of the left post
    posts = [(at, post), (2 * m - at, post), (m, frame)]
    bars = []
    if k.level != 1:
        lo, hi = t + rail / 2, z1 - frame
        fields = [(x0 + frame, at - post / 2, sides), (at + post / 2, m - frame / 2, grid[0]), (m + frame / 2, 2 * m - at - post / 2, grid[0]), (2 * m - at + post / 2, x1 - frame, sides)]
        room = p.buffer(-frame, join_style="mitre")
        for a, b, n in fields:
            for i in range(1, n):
                x = a + (b - a) * i / n
                top = room.intersection(shapely.LineString([(x, lo), (x, z1 + 1)])).bounds[3]                # under an arch the bars end at the frame
                bars.append((x - bar / 2, lo, x + bar / 2, top))
            for i in range(1, grid[1]):
                z = lo + (hi - lo) * i / grid[1]
                c = room.intersection(shapely.LineString([(a, z), (b, z)]))
                if c.length > 0.05:
                    bars.append((c.bounds[0], z - bar / 2, c.bounds[2], z + bar / 2))
        joinery(k, p, DEEP, posts, [(t, rail)], frame, bars=bars)
        if k.level == "relief":
            with k.use("frame"):
                k.box(x1 - x0, 0.05, 0.035, m, DEEP - 0.02, t + rail / 2 - 0.04, bottom=True)
    return p


def sill(k, w, out, z, h=0.12):
    if k.level != 1:
        with k.use("trim"):
            ledge(k, w, out, h, z, SILL[k.level])


@module("sec_triple", cell=(3.4, 4.0), role="upper", tags=("secession", "main", "upper"))
def _(k):
    three_lights(k, k.opening(rect(0, 0.85, 1.92, 2.05), DEEP), 0.30, 0.74)
    sill(k, 2.2, 0.13, 0.73)
    if k.level == 1:
        return
    with k.use("trim"):
        ledge(k, 2.3, 0.12, 0.12, 3.12, SILL[k.level])
        for s in (-1, 1):                                          # strips that hang beside the head
            k.box(0.2, 0.08, 0.55, s * 1.16, -0.04, 2.62, bottom=True)
            if k.level == "relief":
                k.box(0.2, 0.10, 0.05, s * 1.16, -0.05, 3.05, bottom=True)
                for i in range(3):
                    k.box(0.035, 0.095, 0.36, s * 1.16 + (i - 1) * 0.06, -0.0475, 2.67, bottom=True)

    def crown(m):
        for s in (-1, 1):
            for i, (a, l) in enumerate(((78, 0.40), (58, 0.42), (38, 0.40), (20, 0.36))):
                m.leaf(s * (0.08 + 0.10 * i), 3.27, 90 - s * (90 - a), l, 0.13, 0.055)
            m.cord([(s * x, z) for x, z in arc(0.62, 3.40, 0.13, 180, -200, 18, 0.05)], 0.022, 0.05)
            m.leaf(s * 0.74, 3.34, 90 - s * 78, 0.20, 0.09, 0.05); m.knob(s * 0.62, 3.40, 0.045, 0.06)
        m.leaf(0, 3.26, 90, 0.47, 0.16, 0.07); m.knob(0, 3.30, 0.07, 0.07)
    ornament(k, -0.96, 3.24, 0.96, 3.75, crown)


@module("sec_segment", cell=(3.4, 4.0), role="upper", tags=("secession", "upper", "main"))
def _(k):
    """The edge of the wall is rounded instead of framed: the hole is 9 cm wider all around than the window, and a quarter round leads from the wall to it."""
    r, w, h, rise = 0.09, 1.92, 2.05, 0.30
    inner = segmental(0, 0.85, w, h, rise=rise, n=8 if k.level != 1 else 4)[0]
    outer = shapely.union_all([inner.buffer(r, join_style="mitre"), shapely.box(-w / 2 - r, 0.85, w / 2 + r, 1.5)]).intersection(shapely.box(-9, 0.85, 9, 9))
    k.opening(outer, DEEP + 0.06)
    if k.level != 1:
        t = np.linspace(0, math.pi / 2, 6 if k.level == "relief" else 3)
        with k.use("wall"):                                        # (distance from the window, height): from the wall inwards
            moulding(k, inner, [(0, -DEEP - 0.05), *[(r - r * math.sin(a), -r + r * math.cos(a)) for a in t[::-1]]])
        with k.at(0, 0.05):
            three_lights(k, inner, 0.30, 0.68)
    sill(k, 2.64, 0.14, 0.73)

    def flower(m):
        m.board(-0.375, 3.18, 0.375, 3.88, 0.03, hollow=0.05)
        for i in range(4):
            a = 45 + 90 * i
            m.leaf(0.16 * math.cos(math.radians(a)), 3.53 + 0.16 * math.sin(math.radians(a)), a, 0.27, 0.15, 0.05)
        m.flower(0, 3.53, 0.23, 8, 0.065)
    ornament(k, -0.40, 3.16, 0.40, 3.90, flower)


@module("sec_tall", cell=(2.9, 4.0), role="upper", tags=("secession", "upper", "main", "top"))
def _(k):
    p = k.opening(rect(0, 0.85, 1.1, 2.25), DEEP)
    if k.level != 1:
        t = 0.85 + 2.25 * 0.73
        joinery(k, p, DEEP, [(0, 0.13)], [(t, 0.15)], 0.06)
        if k.level == "relief":
            with k.use("frame"):
                k.box(1.1, 0.05, 0.035, 0, DEEP - 0.02, t + 0.035, bottom=True)
        with k.use("trim"):
            moulding(k, p, [(0, 0), (0, 0.03), (0.02, 0.03), (0.026, 0.024), (0.074, 0.024), (0.08, 0.03), (0.10, 0.03), (0.10, 0)] if k.level == "relief" else [(0, 0), (0, 0.03), (0.10, 0.03), (0.10, 0)])
    sill(k, 1.38, 0.13, 0.74, 0.11)

    def field(m):
        m.board(-0.65, 3.22, 0.65, 3.74, 0.026, hollow=0.035)
        for s in (-1, 1):                                          # two stems grow from the middle and roll up around a flower
            m.cord([(s * x, z) for x, z in [(0.0, 3.27), (0.10, 3.33), (0.20, 3.44)] + arc(0.38, 3.48, 0.165, 180, -170, 18, 0.09)], 0.018, 0.045)
            m.flower(s * 0.38, 3.48, 0.095, 6, 0.055)
            for x, z, a, l in ((0.12, 3.34, 80, 0.20), (0.24, 3.58, 100, 0.13), (0.50, 3.62, 30, 0.13), (0.50, 3.34, -25, 0.13)):
                m.leaf(s * x, z, 90 - s * (90 - a), l, 0.075, 0.045)
        m.flower(0, 3.52, 0.13, 8, 0.06); m.leaf(0, 3.26, 90, 0.18, 0.09, 0.05)
    ornament(k, -0.66, 3.21, 0.66, 3.75, field)


@module("sec_arch", cell=(3.4, 4.0), role="upper", tags=("secession", "top", "accent"))
def _(k):
    """Round arched window in a horseshoe ring with an inlay of tiles; the ends of the ring roll up."""
    w, h, z0 = 1.55, 2.15, 0.8
    p = k.opening(arched(0, z0, w, h, n=16 if k.level != 1 else 8), DEEP)
    spring, r = z0 + h - w / 2, w / 2
    three_lights(k, p, 0.24, 0.62, grid=(2, 3), sides=2)
    sill(k, 1.95, 0.14, 0.68)
    if k.level == 1:
        return
    ring = lambda a, b, n: shapely.Polygon(arc(0, spring, b, -12, 192, n) + arc(0, spring, a, 192, -12, n))
    with k.use("trim"):
        with k.at(0, -0.06):
            k.plate(ring(r + 0.10, 1.42, 28 if k.level == "relief" else 14), 0.06)
        if k.level == "relief":
            for a, b, out in ((r, r + 0.10, 0.09), (1.18, 1.25, 0.09), (1.36, 1.44, 0.09)):                 # raised rims
                with k.at(0, -out):
                    k.plate(ring(a, b, 40), out)
            for i in range(27):                                    # tiles, 14 cm wide with joints
                a = -10 + 200 * (i + 0.5) / 27
                with k.at(0, -0.075, spring, roll=a), k.at(1.03):
                    k.box(0.24, 0.02, 0.128, 0, 0, -0.064, bottom=True)
        else:
            moulding(k, p, [(0, 0), (0, 0.09), (0.10, 0.09), (0.10, 0.06)])

    def ends(m):
        for s in (-1, 1):
            m.scroll(s * 1.27, spring - 0.42, 0.17, 90 + s * 90, s * 1.6, 0.045)
            m.leaf(s * 1.12, spring - 0.55, 90 + s * 150, 0.30, 0.13, 0.05)
    ornament(k, -1.55, 1.2, 1.55, spring, ends)


# height of the bent hood above its foot, x from the middle: level at the ends, a swing upwards, a round top
def bent(x, half=1.6, rise=0.58):
    t = np.clip(1 - np.abs(x) / (half * 0.72), 0, 1)
    return rise * np.sin(math.pi / 2 * (t * t * (3 - 2 * t)) ** 0.8)


@module("sec_gable_hood", cell=(4.0, 4.1), role="upper", tags=("secession", "upper", "accent"))
def _(k):
    three_lights(k, k.opening(rect(0, 0.85, 2.05, 2.05), DEEP), 0.34, 0.74)
    if k.level != 1:
        with k.use("trim"):
            ledge(k, 2.2, 0.16, 0.17, 0.68, [(0, 0), (0.55, 0.04), (0.85, 0.2), (0.9, 0.38), (0.7, 0.52), (0.72, 0.6), (1, 0.66), (1, 0.92), (0, 1.1)] if k.level == "relief" else SILL[0])
    k.min = 0.0
    n = {"relief": 40, 0: 16, 1: 6}[k.level]
    x = np.linspace(-1.6, 1.6, n + 1)
    z = 3.0 + bent(x)
    prof = {"relief": [(0, 0), (0.05, 0.015), (0.09, 0.05), (0.20, 0.06), (0.21, 0.10), (0.22, 0.14), (0, 0.15)], 0: [(0, 0), (0.09, 0.04), (0.20, 0.05), (0.22, 0.14), (0, 0.15)], 1: [(0, 0.03), (0.22, 0.05), (0.22, 0.14)]}[k.level]
    with k.use("trim"):
        for (o0, u0), (o1, u1) in zip(prof[:-1], prof[1:]):        # the moulding follows the curve
            for i in range(n):
                k.face([[x[i], -o0, z[i] + u0], [x[i + 1], -o0, z[i + 1] + u0], [x[i + 1], -o1, z[i + 1] + u1], [x[i], -o1, z[i] + u1]])
        for s, i in ((-1, 0), (1, n)):                             # its ends
            side = [[x[i], -o, z[i] + u] for o, u in prof]
            k.face(side[::-1] if s > 0 else side)
        if k.level != 1:
            for s in (-1, 1):                                      # what it rests on
                k.box(0.16, 0.12, 0.30, s * 1.45, -0.06, 2.72, bottom=True); k.box(0.11, 0.08, 0.10, s * 1.45, -0.04, 2.62, bottom=True)
        if k.level == "relief":
            with k.at(0, -0.025):
                k.plate(shapely.Polygon([(-1.3, 3.0), (1.3, 3.0), *[(a, 3.0 + b) for a, b in zip(x[::-1], bent(x[::-1])) if abs(a) < 1.3]]), 0.025)

    def gable(m):
        for s in (-1, 1) if k.level == "relief" else ():           # strips beside the window that look sunk: the rim rises gently and falls steeply inwards
            d = np.minimum(0.17 - np.abs(m.x - s * 1.3), np.minimum(m.z - 1.35, 2.85 - m.z))
            m.add(0.02 * np.clip(d / 0.05, 0, 1) * (d < 0.052) + 0.002 * (d >= 0.052))
            m.knob(s * 1.3, 2.68, 0.06, 0.03)
        for s in (-1, 1):
            m.cord([(s * a, b) for a, b in [(0.12, 3.16), (0.35, 3.13), (0.55, 3.15)] + arc(0.66, 3.20, 0.09, 200, 560, 14, 0.03)], 0.02, 0.05)
            m.leaf(s * 0.10, 3.14, 90 - s * 60, 0.34, 0.12, 0.055); m.leaf(s * 0.30, 3.13, 90 - s * 45, 0.22, 0.09, 0.05)
        m.flower(0, 3.28, 0.16, 8, 0.065)
    ornament(k, -1.5, 1.3, 1.5, 3.55, gable)


@module("sec_pair_columns", cell=(3.6, 3.95), role="upper", tags=("secession", "upper", "main"))
def _(k):
    H = 3.95
    for x in (-0.62, 0.62):
        p = k.opening(rect(x, 0.9, 0.9, 2.0), DEEP)
        if k.level != 1:
            joinery(k, p, DEEP, [(x, 0.12)], [(0.9 + 2.0 * 0.73, 0.15)], 0.06)
            if k.level == "relief":
                with k.use("frame"):
                    k.box(0.9, 0.05, 0.035, x, DEEP - 0.02, 0.9 + 2.0 * 0.73 + 0.035, bottom=True)
    if k.level == 1:
        return
    with k.use("trim"):
        ledge(k, 2.6, 0.13, 0.12, 0.78, SILL[k.level])
        r, fine = 0.075, k.level == "relief"
        for x in (-1.24, 0, 1.24):                                 # half round shafts that run through all storeys
            shaft = [(r * 1.35, 0), (r * 1.35, 0.16), (r * 1.1, 0.20), (r * 1.25, 0.25), (r, 0.29), (r * 0.92, H - 0.42)]
            cap = [(r * 0.92, H - 0.42), (r * 1.2, H - 0.40), (r * 1.05, H - 0.36), (r * 1.15, H - 0.22), (r * 1.7, H - 0.10), (r * 1.7, H)]
            k.lathe(shaft + cap[1:] if fine else [shaft[0], shaft[1], shaft[4], shaft[5], cap[3], cap[4], cap[5]], 12 if fine else 5, x, 0, 0, a0=180, a1=360, crease=40)
            for q, z in ((r * 1.35, 0), (r * 1.7, H)):             # closed ends, for the lowest and the highest storey
                k.flat(shapely.Polygon(arc(x, 0, q, 180, 360, 6)), z, up=z > 0)
            if fine:
                for i in range(3):                                 # twist
                    t = np.linspace(0, 1, 90)
                    a = 2 * math.pi * (t * 6 + i / 3)
                    k.tube(np.column_stack([x + r * 0.98 * np.cos(a), r * 0.98 * np.sin(a), 0.30 + t * (H - 0.74)]), 0.011, 5, caps=False)
                for i in range(5):                                 # leaves of the capital
                    a = math.radians(200 + 35 * i)
                    k.sphere(0.045, x + r * 1.25 * math.cos(a), r * 1.25 * math.sin(a), H - 0.20, 8, squash=2.2)

    def fields(m):
        for x in (-0.62, 0.62):
            if k.level == "relief":                                # a raised rim, so that the field looks sunk
                d = np.minimum(0.42 - np.abs(m.x - x), np.minimum(m.z - 0.16, 0.70 - m.z))
                m.add(0.018 * np.clip(d / 0.03, 0, 1) * (d < 0.032) + 0.002 * (d >= 0.032))
            m.flower(x, 0.43, 0.14, 6, 0.04)
            for s in (-1, 1):
                m.leaf(x + s * 0.13, 0.43, 90 - s * 90, 0.22, 0.12, 0.035)
            m.leaf(x, 3.02, 90, 0.34, 0.15, 0.05)
            for s in (-1, 1):
                m.leaf(x + s * 0.04, 3.02, 90 - s * 40, 0.36, 0.13, 0.045); m.scroll(x + s * 0.30, 3.12, 0.085, 90 + s * 90, s * 1.3, 0.03)
    ornament(k, -1.1, 0.14, 1.1, 3.42, fields)
