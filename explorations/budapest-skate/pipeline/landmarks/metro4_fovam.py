"""Metro station Fovam ter (Sporaarchitekten, 2014) as it stands at street level: two skylights of weathering steel and glass, the glass house of the lifts, a flight of steps. No underground hall.

Looked up: outlines, heights (skylights 1.5 m, lift house 5 m) and architects from OpenStreetMap; the lift stands at (-8.0, -4.6) and its door at (-9.5, -5.7).
Photograph 10 is the only one from the street: red-brown steel plates with leaning edges, a dark joint under the top plate, greenish glass with level bars on a steel base, basalt steps beside the steel wall.
Guessed: where exactly the six steps lie (at the end of the northern skylight) and the platform they lead to; which end of the skylights is the higher one; everything inside the lift house.
z = 0 is the ground beside the lift house; it rises to the north, so each corner is set on the terrain.
"""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_g7 as s  # noqa: E402
from kit.site import Site  # noqa: E402

E, N, FRONT, GROUND = 1305.69, -1309.93, 0.0, 106.6
SITE = Site(E, N, FRONT)
# corners of the skylights, counter-clockwise from above, with the height of their top above the ground beside them
SOUTH = [((15.5, -35.3), 0.55), ((10.1, -15.7), 1.7), ((7.6, -12.6), 1.75), ((1.2, -17.6), 1.5)]
NORTH = [((21.4, -44.1), 1.65), ((23.4, -47.0), 1.75), ((30.0, -41.0), 1.55), ((15.6, -22.8), 0.55)]
LIFT = [(-0.2, -11.1), (-7.7, -0.8), (-10.6, -2.8), (-11.8, -3.7), (-9.5, -5.7), (-8.0, -7.1), (-3.3, -13.4)]
RISE, RUN, COUNT = 0.155, 0.36, 6


def ground(p):
    return float(SITE.ground(*p)) - (GROUND - float(SITE.altitude()))


def materials(k):
    k.material("corten", "#6a4c42", rough=0.8, vary=0.2)
    k.material("edge", "#58423a", rough=0.75, vary=0.16)
    k.material("joint", "#241d1b", rough=0.9)
    k.material("glass", "#5f7a76", rough=0.08, kind="window", pattern="panes", size=(1.25, 0.9), color2="#7d8583", line=0.05, lit=0.95)
    k.material("clear", "#6f8d86", rough=0.08, kind="window", pattern="panes", size=(1.6, 0.6), color2="#7d8583", line=0.0, lit=0.95)
    k.material("steel", "#8a8f8e", rough=0.35, metal=0.6, vary=0.06)
    k.material("dark", "#33383a", rough=0.5, metal=0.4)
    k.material("concrete", "#a09b92", vary=0.14)
    k.material("basalt", "#55544f", pattern="ashlar", size=(1.7, 4.0), line=0.008, vary=0.16)
    k.material("floor", "#8f8c86", pattern="paving", size=(0.6, 0.6), line=0.008, vary=0.1)
    k.material("sign", "#2f7d4b", kind="light", lit=0.8)                  # line colour of metro 4
    k.material("lamp", "#eef3ee", kind="light", lit=1.0)


def ccw(points):
    p = list(points)
    return p if Polygon([q[0] for q in p]).exterior.is_ccw else p[::-1]


def skylight(k, corners):
    """Wedge of steel plates that lean outwards at the foot, dark joint, top plate and a glass roof in it."""
    C = ccw(corners)
    flat = Polygon([c[0] for c in C])
    top = [np.array([*c, ground(c) + h]) for c, h in C]
    n = len(C)
    inner = flat.buffer(-0.55, join_style="mitre", mitre_limit=2.0)
    foot = list(flat.buffer(0.22, join_style="mitre", mitre_limit=1.6).exterior.coords)[:-1]
    low = [np.array([*min(foot, key=lambda q: math.dist(q, c)), ground(c) - 1.2]) for c, _ in C]
    # plane through the top (least squares), so that glass and rim stay flat
    A = np.array([[t[0], t[1], 1] for t in top])
    a, b, d = np.linalg.lstsq(A, np.array([t[2] for t in top]), rcond=None)[0]
    z = lambda x, y: a * x + b * y + d
    for i in range(n):
        j = (i + 1) % n
        p, q = top[i], top[j]
        zp, zq = z(*p[:2]), z(*q[:2])
        with k.use("corten"):
            k.face([low[i], low[j], [q[0], q[1], zq - 0.3], [p[0], p[1], zp - 0.3]])
        with k.use("joint"):
            k.face([[p[0], p[1], zp - 0.3], [q[0], q[1], zq - 0.3], [q[0], q[1], zq - 0.26], [p[0], p[1], zp - 0.26]])
        with k.use("edge"):
            k.face([[p[0], p[1], zp - 0.26], [q[0], q[1], zq - 0.26], [q[0], q[1], zq], [p[0], p[1], zp]])
        if k.lod == 0:                                                    # joints between the plates
            L = math.dist(p[:2], q[:2])
            m = int(L / 3.2)
            u = (q[:2] - p[:2]) / L
            nrm = np.array([u[1], -u[0]])
            for g in range(1, m + 1):
                t = g / (m + 1)
                e, f = p[:2] + (q[:2] - p[:2]) * t, low[i][:2] + (low[j][:2] - low[i][:2]) * t
                zt, zb = z(*e) - 0.3, low[i][2] + (low[j][2] - low[i][2]) * t
                with k.use("joint"):
                    e, f = e + nrm * 0.006, f + nrm * 0.006
                    w = u * 0.015
                    k.face([[*(f - w), zb], [*(f + w), zb], [*(e + w), zt], [*(e - w), zt]])
    v, t = s._earcut(flat.difference(inner))
    with k.use("edge"):
        k.mesh(np.column_stack([v, [z(*q) for q in v]]), t)
    v, t = s._earcut(inner)
    with k.use("glass"):
        k.mesh(np.column_stack([v, [z(*q) for q in v]]), t)
    if k.lod < 2:                                                         # bars over the glass, parallel to the shortest side
        (x0, y0), (x1, y1) = max(zip(foot, foot[1:] + foot[:1]), key=lambda e: math.dist(*e))
        L = math.dist((x0, y0), (x1, y1))
        u, w = np.array([x1 - x0, y1 - y0]) / L, np.array([-(y1 - y0), x1 - x0]) / L
        with k.use("edge"):
            for g in range(1, int(L / 1.25)):
                o = np.array([x0, y0]) + u * g * 1.25
                cut = LineString([o - w * 20, o + w * 20]).intersection(inner)
                if not cut.is_empty and cut.length > 0.4 and cut.geom_type == "LineString":
                    p, q = cut.coords
                    k.beam((*p, z(*p)), (*q, z(*q)), 0.07, 0.1, caps=False)
    c = flat.representative_point()
    k.flood(c.x, c.y, z(c.x, c.y) + 2.0, 6)


def lift_house(k):
    """Steel base, glass walls that lean outwards, gabled glass roof; inside a steel cage with two lifts."""
    P = orient(Polygon(LIFT))
    ring = np.array(P.exterior.coords)[:-1]
    c = np.array(P.centroid.coords[0])
    base, eave, ridge = 1.05, 4.1, 5.0
    up = [c + (q - c) * 1.05 for q in ring]                               # the walls lean out by 5 %
    door = (4 if tuple(ring[0]) == LIFT[0] else None)
    n = len(ring)
    axis = (np.array([-1.75, -12.25]), np.array([-9.2, -1.8]))            # ends of the ridge, middle of the short sides
    u = (axis[1] - axis[0]) / np.linalg.norm(axis[1] - axis[0])

    def is_door(a, b):
        m = (a + b) / 2
        return math.dist(m, (-8.75, -6.4)) < 0.6 or math.dist(m, (-10.65, -4.7)) < 0.8

    for i in range(n):
        a, b, A, B = ring[i], ring[(i + 1) % n], up[i], up[(i + 1) % n]
        gate = is_door(a, b)
        L = math.dist(a, b)
        if gate:
            with k.use("corten"):
                k.face([[*a, -2.6], [*b, -2.6], [*b, 0.1], [*a, 0.1]])
        if gate:                                                          # sliding glass doors with a green sign
            with k.use("clear"):
                for f in (1, -1):
                    q = [[*a, 0.1], [*b, 0.1], [*B, eave], [*A, eave]]
                    k.face(q[::f])
            with k.use("sign"):
                w = (b - a) / L
                nn = np.array([w[1], -w[0]]) * 0.2
                p, q = a + (b - a) * 0.1 + nn, a + (b - a) * 0.9 + nn
                k.face([[*p, 2.6], [*q, 2.6], [*q, 3.0], [*p, 3.0]])
            with k.use("dark"):
                m = (a + b) / 2
                k.beam((*m, 0.1), (*m, 2.5), 0.06)
                k.beam((*a, 2.5), (*b, 2.5), 0.08)
        else:
            with k.use("corten"):
                k.face([[*a, -2.6], [*b, -2.6], [*b, base], [*a, base]])
                k.face([[*a, base], [*b, base], [*(b + (c - b) * 0.06), base], [*(a + (c - a) * 0.06), base]])
                k.face([[*(b + (c - b) * 0.06), 0.0], [*(a + (c - a) * 0.06), 0.0], [*(a + (c - a) * 0.06), base], [*(b + (c - b) * 0.06), base]])
            with k.use("clear"):
                for f in (1, -1):
                    q = [[*(a + (c - a) * 0.03), base], [*(b + (c - b) * 0.03), base], [*B, eave], [*A, eave]]
                    k.face(q[::f])
            if k.lod < 2:
                with k.use("steel"):                                      # level bars and posts (photograph 10)
                    rows = (1.65, 2.25, 2.85, 3.45) if k.lod == 0 else (2.5,)
                    for z in rows:
                        t = (z - base) / (eave - base)
                        lo, hi = 0.97, 1.05
                        r = lo + (hi - lo) * t
                        k.beam((*(c + (a - c) * r), z), (*(c + (b - c) * r), z), 0.05, 0.05, caps=False)
                    m = max(1, round(L / 1.6))
                    for g in range(1, m):
                        p, q = a + (b - a) * g / m, A + (B - A) * g / m
                        k.beam((*(c + (p - c) * 0.97), base), (*q, eave), 0.05, 0.07, up=(u[0], u[1], 0), caps=False)
        with k.use("dark"):
            if k.lod < 2:
                k.beam((*A, eave), (*B, eave), 0.12, 0.14)
                k.beam((*(c + (a - c) * 0.97), base), (*A, eave), 0.09, 0.09, up=(u[0], u[1], 0), caps=False)
        # roof: every side rises to its nearest point on the ridge
        def head(q):
            t = np.clip((q - axis[0]) @ u, 1.2, np.linalg.norm(axis[1] - axis[0]) - 1.2)
            return np.array([*(axis[0] + u * t), ridge])
        ha, hb = head(A), head(B)
        with k.use("glass"):
            face = [[*A, eave], [*B, eave], hb] if np.allclose(ha, hb) else [[*A, eave], [*B, eave], hb, ha]
            k.face(face)
            k.face([np.array(q) - [0, 0, 0.04] for q in face[::-1]])
        if k.lod == 0:
            with k.use("dark"):
                k.beam((*A, eave + 0.02), ha + [0, 0, 0.02], 0.07, 0.09, caps=False)
    with k.use("floor"):
        k.flat(P, 0.1)
    # cage of the lifts
    turn = math.degrees(math.atan2(u[1], u[0]))
    with k.at(*(c + u * 0.4), 0.1, yaw=turn):
        with k.use("concrete"):
            k.box(4.4, 1.9, 2.55, 0.2, -0.35)
        with k.use("steel"):
            k.box(4.6, 2.1, 0.18, 0.2, -0.35, 2.55, bottom=True)
            if k.lod < 2:
                for x in (-0.9, 1.3):
                    for f, y in ((1, 0.61), (-1, -1.31)):
                        q = [[x - 0.6, y, 0.05], [x + 0.6, y, 0.05], [x + 0.6, y, 2.2], [x - 0.6, y, 2.2]]
                        k.face(q[::-1] if f > 0 else q)
        with k.use("lamp"):
            if k.lod < 2:
                k.box(4.0, 0.08, 0.06, 0.2, 0.95, 2.9, bottom=True)
    k.lamp(c[0], c[1], 3.2, 60)


def steps(k):
    """Six basalt steps beside the end wall of the northern skylight and the platform above them."""
    a, b = np.array([21.9, -48.6]), np.array([28.9, -42.3])               # direction in which they climb, 1.4 m before the steel wall
    u = (b - a) / np.linalg.norm(b - a)
    out = np.array([u[1], -u[0]])                                         # away from the skylight
    z0 = ground(a)
    turn = math.degrees(math.atan2(u[1], u[0]))
    wide, land = 4.2, 4.6
    m = a + out * (wide / 2 - 1.3)
    with k.at(*m, z0, yaw=turn):                                          # x along the flight, -y away from the wall
        with k.use("basalt"):
            if k.lod == 2:
                k.box(RUN * COUNT + land, wide, RISE * COUNT, (RUN * COUNT + land) / 2, 0, 0)
                return
            for i in range(COUNT):
                x0, z = RUN * i, RISE * (i + 1)
                x1 = RUN * COUNT + land if i == COUNT - 1 else x0 + RUN
                k.box(x1 - x0, wide, z + 1.3, (x0 + x1) / 2, 0, -1.3)
        with k.use("corten"):                                             # low steel edge along the platform
            L = RUN * COUNT + land
            k.box(0.12, wide, 0.45, L - 0.06, 0, RISE * COUNT)
            k.box(land, 0.12, 0.45, L - land / 2, -wide / 2 + 0.06, RISE * COUNT)


def build(k):
    materials(k)
    skylight(k, SOUTH)
    skylight(k, NORTH)
    lift_house(k)
    steps(k)


if __name__ == "__main__":
    s.export("metro4_fovam", build, rays=(64, 40, 24), e=E, n=N, front=FRONT, ground=GROUND, replaces=["w697548413", "w697548412", "r21416805"],
             info={"name": "Fővám tér (metró)", "name_en": "Fovam ter metro station", "year": 2014, "architect": "sporaarchitects"})
