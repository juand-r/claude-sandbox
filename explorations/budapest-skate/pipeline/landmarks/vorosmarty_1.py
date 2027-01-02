"""Vörösmarty tér 1, the office and shopping house of 2007 on the south-western side of the square: a skin of glass hung into a net of steel tubes that cross each other, which bends inwards over the terrace
of the top storey like a row of pointed arches; slanting struts stand before the shop windows; behind the glass a hall with tall pale columns.

Sources: outline, height (26.2 m) and year from the map (w239339482). Everything else from the photograph of 12 June 2026 (Globetrotter19, CC BY-SA 4.0, front) and from street photographs of KartaView
(CC BY-SA 4.0): 24 April 2026 (corner to Váci utca), 30 October 2026 (front and side to Vigadó), 30 September 2025 (struts before the shops); all only looked at.
Measured on the first photograph, camera 25 m in front of the wall: the crossings lie 1.8 m apart and each row of them is 1.9 m high, two rows to a storey; the dark beam over the shops lies at 5.3 m, the net
bends inwards from 20.4 m on. Error about half a metre.
Guessed: the back, the roof behind the terrace, how far the net goes along the two sides (here to their ends).

Frame: origin in the middle of the front to the square, which lies in y = 0 and looks to -y (east-north-east). On the right (+x) lies the way to the Danube, on the left Váci utca.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from landmarks import shared_group8 as s8  # noqa: E402
from landmarks import shared_known_city as v  # noqa: E402
from landmarks.szervita_square import sides  # noqa: E402

IDS, FRONT, E, N = ["w239339482"], 59.0, 760.5, -179.0
SITE, OUTLINE = v.place(IDS[0], E, N, FRONT)
BODY = OUTLINE.buffer(-4.5).buffer(4.5, quad_segs=3).simplify(0.1)
BODIES = [BODY, BODY, BODY.simplify(0.9)]                                                        # fewer sides for the level seen from far
STEP, ROW, LOW, ROWS = 1.78, 1.89, 5.3, 8                                                        # net: distance of the crossings, height of a row; lower edge of the glass; rows up to the terrace
TOP = LOW + ROW * ROWS                                                                           # 20.4, floor of the terrace
BEND = [(0.0, TOP), (0.18, TOP + 1.9), (0.85, TOP + 3.7), (2.0, TOP + 5.1), (3.7, TOP + 5.9)]    # the net over the terrace: how far inwards, how high
ROOF, WALL = TOP + 5.9, 5.0                                                                      # upper edge of the house; distance of the wall behind the terrace
HALL = 15.5                                                                                      # half width of the hall behind the front
GLASS = 0.28                                                                                     # the glass hangs behind the net


def materials(k):
    k.material("hall", "#2f4044", rough=0.05, kind="window", pattern="panes", size=(3.56, 3.78), color2="#5f7278", line=0.035, lit=0.9, inside="hall")
    k.material("office", "#3a525c", rough=0.05, kind="window", pattern="panes", size=(3.56, 3.3), color2="#70858c", line=0.035, lit=0.5, inside="hall")
    k.material("slab", "#74868b", rough=0.08, kind="glass")
    k.material("shaft", "#6d7c7e", rough=0.08, kind="glass")
    k.material("shop", "#1f2729", rough=0.06, kind="window", pattern="panes", size=(3.56, 4.0), color2="#2c2f30", line=0.1, lit=1.0, inside="hall")
    k.material("steel", "#c3c8c9", rough=0.35, metal=0.2)
    k.material("node", "#e2e5e4", rough=0.3, metal=0.3)
    k.material("net", "#c3c8c9", rough=0.35, metal=0.2, pattern="lattice", size=(1.78, 1.89), line=0.12)
    k.material("beam", "#3c4143", rough=0.5, metal=0.3)
    k.material("orange", "#b0764a", rough=0.7, pattern="paving", size=(1.2, 0.6), line=0.012, color2="#8d5d3a", vary=0.1)
    k.material("pale", "#b9ada3", rough=0.7, pattern="paving", size=(1.2, 0.6), line=0.012, color2="#98897f", vary=0.08)
    k.material("loft", "#2b3438", rough=0.08, kind="window", pattern="panes", size=(1.3, 2.3), color2="#8b8f8f", line=0.06, lit=0.5, inside="home")
    k.material("rail", "#aebcbd", rough=0.12, pattern="lattice", size=(1.78, 1.0), line=0.04)
    k.material("terrace", "#a5a199", rough=0.9, vary=0.1)
    k.material("roof", "#7f8586", rough=0.6, metal=0.2, pattern="seams", size=(0.6, 30.0), line=0.03, vary=0.08)
    k.material("plant", "#3f4649", rough=0.6, metal=0.2)
    k.material("soffit", "#8f9594", rough=0.6)


def pane(k, mat, a, b, z0, z1, y=0.0):
    if b - a > 0.02:
        with k.use(mat):
            v.plane(k, s8.box_poly(a, z0, b, z1), y, (a, z0), k.rng.random())


class Skin:
    """The surface of the net: s runs along the outline from its first corner, t upwards, first along the wall and then along BEND."""

    def __init__(self, body):
        c = np.array(body.exterior.coords) if body.exterior.is_ccw else np.array(body.exterior.coords)[::-1]
        i = int(np.argmin(np.hypot(c[:-1, 0] - c[:, 0].min(), c[:-1, 1] - c[:, 1].max())))          # begins at the back left corner
        c = np.roll(c[:-1], -i, axis=0); c = np.vstack([c, c[:1]])
        d = np.diff(c, axis=0); length = np.hypot(*d.T); n = np.column_stack([d[:, 1], -d[:, 0]]) / length[:, None]                      # outward normal of each side
        m = n + np.roll(n, 1, axis=0); m /= (m * n).sum(axis=1)[:, None]                          # at the corners: a step of 1 outwards moves both sides by 1
        self.c, self.s, self.m = c, np.concatenate([[0], np.cumsum(length)]), np.vstack([m, m[:1]])
        b = np.array(BEND); self.b, self.t = b, np.concatenate([[TOP], TOP + np.cumsum(np.hypot(*np.diff(b, axis=0).T))])

    def at(self, s, t, out=0.0):
        """Point in space; out: metres before the net."""
        p = np.array([np.interp(s, self.s, self.c[:, 0]), np.interp(s, self.s, self.c[:, 1])]); m = np.array([np.interp(s, self.s, self.m[:, 0]), np.interp(s, self.s, self.m[:, 1])])
        d, z = (0.0, t) if t <= TOP else (np.interp(t, self.t, self.b[:, 0]), np.interp(t, self.t, self.b[:, 1]))
        return np.array([*(p + m * (out - d)), z])

    def cuts(self, s0, t0, s1, t1):
        """Shares of the way at which a line on the surface bends."""
        u = [0.0, 1.0] + [(q - s0) / (s1 - s0) for q in self.s if abs(s1 - s0) > 1e-6 and 0.01 < (q - s0) / (s1 - s0) < 0.99]
        u += [(q - t0) / (t1 - t0) for q in self.t[:-1] if abs(t1 - t0) > 1e-6 and 0.005 < (q - t0) / (t1 - t0) < 0.995]
        return sorted(set(np.round(u, 4)))


def bar(k, skin, s0, t0, s1, t1, w, both=False):
    """Tube of the net as two faces that meet in an edge, from outside (both: and a flat one from inside)."""
    u = skin.cuts(s0, t0, s1, t1)
    way = math.hypot(s1 - s0, t1 - t0); ns, nt = -(t1 - t0) / way * w / 2, (s1 - s0) / way * w / 2
    for a, b in zip(u[:-1], u[1:]):
        p, q = (s0 + (s1 - s0) * a, t0 + (t1 - t0) * a), (s0 + (s1 - s0) * b, t0 + (t1 - t0) * b)
        l0, l1, r0, r1 = skin.at(p[0] + ns, p[1] + nt), skin.at(q[0] + ns, q[1] + nt), skin.at(p[0] - ns, p[1] - nt), skin.at(q[0] - ns, q[1] - nt)
        m0, m1 = skin.at(*p, 0.05), skin.at(*q, 0.05)
        k.face([r0, r1, m1, m0]); k.face([m0, m1, l1, l0])
        if both:
            k.face([l0, l1, r1, r0])


def net(k, skin):
    """Lines from the lower edge to the roof; they start at every crossing of the beam and lean to both sides."""
    end, high = skin.s[-1], skin.t[-1]
    last = front_range(skin)[1]
    reach = (high - LOW) / ROW * STEP / 2                                                        # how far a line goes sideways on its way up
    n = int(last / STEP)
    with k.use("steel"):
        for i in range(-int(reach / STEP) - 1, n + int(reach / STEP) + 2):
            for side in (-1, 1):
                s0 = i * STEP; s1 = s0 + side * reach; t0, t1 = LOW, high
                lo, hi = 0.0, last                                                               # cut at both ends of the net
                u = [0.0, 1.0]
                for edge in (lo, hi):
                    q = (edge - s0) / (s1 - s0)
                    if s0 < lo or s0 > hi:
                        u[0] = max(u[0], q) if (s0 < lo and edge == lo and side > 0) or (s0 > hi and edge == hi and side < 0) else u[0]
                    if s1 < lo or s1 > hi:
                        u[1] = min(u[1], q) if (s1 < lo and edge == lo and side < 0) or (s1 > hi and edge == hi and side > 0) else u[1]
                if (s0 < lo and side < 0) or (s0 > hi and side > 0) or u[1] - u[0] < 0.01:
                    continue
                f = lambda w: (s0 + (s1 - s0) * w, t0 + (t1 - t0) * w)
                a, b = f(u[0]), f(u[1]); m = (TOP - a[1]) / (b[1] - a[1]) if b[1] > a[1] else 2
                if 0 < m < 1:                                                                    # thicker and seen from both sides over the terrace
                    c = (a[0] + (b[0] - a[0]) * m, TOP)
                    bar(k, skin, *a, *c, 0.085); bar(k, skin, *c, *b, 0.13, True)
                else:
                    bar(k, skin, *a, *b, 0.085 if b[1] <= TOP + 0.01 else 0.13, a[1] >= TOP - 0.01)
        for r in range(1, ROWS + 1):
            bar(k, skin, 0.0, LOW + r * ROW, last, LOW + r * ROW, 0.05)
    with k.use("node"):
        for r in range(1, ROWS + 1):
            for i in range(n + 1):
                s = (i + (r % 2) / 2) * STEP
                if s < last:
                    q = 0.13; f = lambda a, b: skin.at(min(max(s + a, 0), end), LOW + r * ROW + b, 0.1)
                    k.face([f(-q, 0), f(0, -q * 0.6), f(q, 0), f(0, q * 0.6)])


def front_range(skin):
    """Along the outline: start and end of the net, which covers the left side, the front and the right side."""
    c, i = skin.c[:-1], None
    i = int(np.argmin(np.hypot(c[:, 0] - c[:, 0].max(), c[:, 1] - c[:, 1].max())))
    return 0.0, float(skin.s[i])


def glass(k, skin):
    """The panes behind the net: before the hall one dark surface with its columns, beside it storeys with the edges of their floors."""
    last = front_range(skin)[1]
    s = 0.0
    for x, y, a, length in sides(Polygon(skin.c).buffer(-GLASS, join_style="mitre")):
        front = abs(a) < 2 and abs(y - GLASS) < 1.0
        with k.at(x, y, 0, a):
            if k.lod == 2:
                pane(k, "office", 0, length, v.FOOT, TOP)
                continue
            parts = [(0.0, length)]
            if front:
                h0, h1 = -HALL - x, HALL - x
                parts = [(0.0, h0), (h1, length)]
                shafts = [] if k.lod else [h0 + (h1 - h0) * q for q in (0.08, 0.29, 0.5, 0.71, 0.92)]
                edge = [h0] + [q for c in shafts for q in (c - 0.4, c + 0.4)] + [h1]
                for p, q in zip(edge[::2], edge[1::2]):
                    pane(k, "hall", p, q, LOW, TOP)
                with k.use("shaft"):
                    for c in shafts:
                        v.plane(k, s8.box_poly(c - 0.4, LOW, c + 0.4, TOP))
            for p, q in parts:
                for i in range(4):
                    z = LOW + i * 2 * ROW
                    pane(k, "office", p, q, z + 0.42, z + 2 * ROW)
                    with k.use("slab"):
                        v.plane(k, s8.box_poly(p, z, q, z + 0.42))
        s += length


def ground(k, skin):
    """Shop windows under a dark beam, and before them the struts of the net."""
    shape = BODIES[k.lod]
    inner = shape.buffer(-1.0, join_style="mitre")
    for x, y, a, length in sides(inner):
        with k.at(x, y, 0, a):
            pane(k, "shop", 0, length, v.FOOT, LOW - 0.5)
            if k.lod == 0:
                with k.use("beam"):
                    for q in np.arange(3.56, length - 0.5, 3.56):
                        s8.block(k, q - 0.11, q + 0.11, v.FOOT, LOW - 0.5, 0.2)
    with k.use("soffit"):
        k.flat(shape.difference(inner), LOW - 0.5, up=False)
    with k.use("beam"):
        for x, y, a, length in sides(shape):
            with k.at(x, y, 0, a):
                if k.lod == 2:
                    v.plane(k, s8.box_poly(0, LOW - 0.5, length, LOW + 0.06))
                    continue
                s8.block(k, 0, length, LOW - 0.5, LOW + 0.06, 0.12)
                k.face([(0, 0, LOW + 0.06), (length, 0, LOW + 0.06), (length, GLASS + 0.05, LOW + 0.06), (0, GLASS + 0.05, LOW + 0.06)])
    if k.lod == 2:
        return
    last, half = front_range(skin)[1], STEP * 2
    with k.use("steel"):
        for i in range(int(last / (2 * half))):
            foot = (i + 0.5) * 2 * half
            for side in (-1, 1):
                p, q = skin.at(foot + side * 0.12, v.FOOT, 0.12), skin.at(foot + side * (half - 0.25), LOW - 0.3, 0.14)
                k.tube([p, q], 0.11, n=6, caps=False)


def terrace(k, skin):
    shape = BODIES[k.lod]
    wall, roof = shape.buffer(-WALL, join_style="mitre"), shape.buffer(-BEND[-1][0], join_style="mitre")
    with k.use("terrace"):
        k.flat(shape.buffer(-GLASS, join_style="mitre").difference(wall), TOP)
    with k.use("roof"):
        k.flat(roof, ROOF + 0.12)
    with k.use("soffit"):
        k.flat(roof.difference(wall), ROOF - 0.35, up=False)
    with k.use("plant"):
        for x, y, a, length in sides(roof):
            with k.at(x, y, 0, a):
                v.plane(k, s8.box_poly(0, ROOF - 0.35, length, ROOF + 0.12))
        if k.lod < 2:
            for x, y, w, d, h in ((-16, 17, 9, 6, 2.4), (6, 20, 14, 7, 2.9), (20, 30, 7, 9, 2.2)):
                k.box(w, d, h, x, y, ROOF + 0.12)
    for x, y, a, length in sides(wall):
        with k.at(x, y, 0, a):
            if k.lod == 2:
                pane(k, "loft", 0, length, TOP, TOP + 2.75)
                with k.use("orange"):
                    v.plane(k, s8.box_poly(0, TOP + 2.75, length, ROOF - 0.35))
                continue
            n = max(1, round(length / 4.6)); w = length / n
            for i in range(n):                                                                   # one window and one panel each, two colours by turns
                p = i * w
                if length < 3:
                    with k.use("pale"):
                        v.plane(k, s8.box_poly(p, TOP, p + w, ROOF - 0.35))
                    continue
                pane(k, "loft", p + 0.25, p + 2.9, TOP + 0.1, TOP + 2.75)
                with k.use("orange" if i % 3 else "pale"):
                    v.plane(k, s8.box_poly(p, TOP, p + w, ROOF - 0.35).difference(s8.box_poly(p + 0.25, TOP + 0.1, p + 2.9, TOP + 2.75)))
    if k.lod == 2:
        with k.use("net"):
            sheet(k, skin)
        return
    c = np.array(shape.buffer(-0.75, join_style="mitre").exterior.coords)
    v.rail(k, [tuple(q) for q in (c if not shape.buffer(-0.75, join_style="mitre").exterior.is_ccw else c[::-1])], 1.05, TOP, bars="rail", top="steel", t=0.05)
    if k.lod == 1:
        with k.use("net"):
            sheet(k, skin)


def sheet(k, skin):
    """The bent part of the net far away: a lattice seen from both sides."""
    last = front_range(skin)[1]
    cuts = [q for q in skin.s if q <= last + 0.01]
    b = skin.t if k.lod == 1 else skin.t[[0, 2, 4]]
    for s0, s1 in zip(cuts[:-1], cuts[1:]):
        for t0, t1 in zip(b[:-1], b[1:]):
            p = [skin.at(s0, t0), skin.at(s1, t0), skin.at(s1, t1), skin.at(s0, t1)]; uv = np.array([(s0, t0), (s1, t0), (s1, t1), (s0, t1)])
            k.face(p, uv); k.face(p[::-1], uv[::-1])


def build(k):
    materials(k)
    skin = Skin(BODIES[k.lod])
    glass(k, skin)
    ground(k, skin)
    terrace(k, skin)
    if k.lod == 0:
        net(k, skin)


if __name__ == "__main__":
    v.main("vorosmarty_1", build, sys.argv, e=E, n=N, front=FRONT, replaces=IDS, info={"name": "Vörösmarty tér 1", "name_en": "Vörösmarty tér 1", "year": 2007, "architect": ""})
