"""Budapest Eye on Erzsebet ter: legs, platform and canopy (budapest_eye) and the turning wheel (budapest_eye_wheel).

Dimensions
- Base plate 22.8 x 20.2 m with two arms, together 46.4 m long: OpenStreetMap. Height 65 m, 42 cabins: Wikipedia.
- Counted in photograph 01: 14 lattice spokes, three cabins between two spokes, four legs, a lattice mast under the hub, a canopy with an arched roof.
- Radius 30.4 m and height of the axle 34.4 m: from the proportion of the wheel above and below the hub in photographs 01, 05 and 06, scaled to 65 m.
- Guessed: sections of the steel, the arrangement on the platform.

The wheel turns in the x-z plane about an axle along y. The wheel is a model of its own with the origin on the axle; `info` of the main model says where the axle is.
The cabins are part of the wheel, as ordered, so they tilt with it. `split` writes the wheel without cabins and a single upright cabin (origin at its pivot) instead.

run: python landmarks/budapest_eye.py [preview out.png | split]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.kit import preview  # noqa: E402
from kit.site import Site  # noqa: E402
import shared_6 as p6  # noqa: E402

E, N, FRONT = 889.02, 31.86, 42.9
AXLE, R = 34.4, 30.4                                               # height of the axle, radius of the outer edge of the rims
HALF = 1.3                                                         # each rim lies this far from the middle plane
SPOKES, CABINS = 14, 42
DECK, BOARD = 0.55, 1.5                                            # platform, boarding floor under the wheel


def materials(k):
    k.material("steel", "#d9d8d2", rough=0.4, vary=0.05)
    k.material("grey", "#9a9c9b", rough=0.5, metal=0.2, vary=0.08)
    k.material("led", "#e9ecef", rough=0.35, kind="light", lit=0.55)
    k.material("glass", "#2b2a2a", rough=0.08, kind="window", pattern="panes", size=(0.9, 1.2), color2="#c9c8c2", line=0.05, lit=0.0)
    k.material("booth", "#1f2529", rough=0.08, kind="window", pattern="panes", size=(1.0, 2.2), color2="#dddcd6", line=0.07, lit=1.0)
    k.material("cabin", "#dfded8", rough=0.35, vary=0.05)
    k.material("canopy", "#cfd2d0", rough=0.35, vary=0.05)
    k.material("plate", "#8f9190", rough=0.5, metal=0.4, pattern="paving", size=(0.6, 0.6), line=0.012, vary=0.08)
    k.material("wood", "#6a4d35", pattern="planks", size=(2.4, 0.14), line=0.01, vary=0.15)
    k.material("fence", "#d9d8d2", rough=0.4, pattern="lattice", size=(0.14, 0.9), line=0.03)
    k.material("lampglass", "#fff1d6", rough=0.3, kind="light", lit=1.0)


def cabin(k):
    """Closed cabin for eight, 1.9 x 1.6 m and 2.1 m high; the origin is its pivot between the rims."""
    if k.lod == 2:
        with k.use("glass"):
            k.box(1.7, 1.5, 2.0, 0, 0, -2.4, bottom=True)
        return
    a, b = 0.97, 0.8
    foot = shapely.box(-a, -b, a, b)
    with k.use("cabin"):
        k.frustum(shapely.affinity.scale(foot, 0.82, 0.82), 0.25, 1 / 0.82, -2.45, top=False)
        k.prism(foot, -2.2, -1.65, top=False)
        k.frustum(foot, 0.22, 0.72, -0.62); k.flat(shapely.affinity.scale(foot, 0.82, 0.82), -2.45, up=False)
        k.box(0.12, 2 * HALF, 0.12, 0, 0, -0.06, bottom=True)
        if not k.lod:
            for s in (-1, 1):
                k.face([[0.5, 0, -0.42], [0.1, 0, -0.04], [-0.1, 0, -0.04], [-0.5, 0, -0.42]][::s])
    with k.use("glass"):
        k.prism(foot, -1.65, -0.62, top=False)


def ring_strip(k, y, r0, r1, n, outside):
    """Flat ring in the plane y = const between two radii; outside: looks towards -y."""
    t = np.linspace(0, 2 * math.pi, n + 1)
    for a, b in zip(t[:-1], t[1:]):
        q = [(r0 * math.sin(a), y, r0 * math.cos(a)), (r1 * math.sin(a), y, r1 * math.cos(a)), (r1 * math.sin(b), y, r1 * math.cos(b)), (r0 * math.sin(b), y, r0 * math.cos(b))]
        k.face(q[::-1] if outside else q)


def wheel(k, cabins=True):
    """Rims, spokes, bracing, rays of light round the hub and the cabins; origin on the axle, axle along y."""
    materials(k)
    n = (84, 42, 28)[k.lod]
    t = np.linspace(0, 2 * math.pi, n + 1)
    with k.use("steel"):
        for s in (-1, 1):                                          # rims: hollow section 0.32 x 0.42 m
            y0, y1 = s * HALF - 0.13, s * HALF + 0.13
            r0, r1 = R - 0.45, R
            for a, b in zip(t[:-1], t[1:]):
                A, B = (math.sin(a), math.cos(a)), (math.sin(b), math.cos(b))
                k.face([(r1 * A[0], y0, r1 * A[1]), (r1 * A[0], y1, r1 * A[1]), (r1 * B[0], y1, r1 * B[1]), (r1 * B[0], y0, r1 * B[1])][::-1])
                k.face([(r0 * A[0], y0, r0 * A[1]), (r0 * A[0], y1, r0 * A[1]), (r0 * B[0], y1, r0 * B[1]), (r0 * B[0], y0, r0 * B[1])])
            ring_strip(k, y0, r0, r1, n, True); ring_strip(k, y1, r0, r1, n, False)
        if k.lod < 2:                                              # second, thinner ring that holds the cabins
            for s in (-1, 1):
                r0, r1 = R - 2.35, R - 2.2
                ring_strip(k, s * HALF - 0.05, r0, r1, n, True); ring_strip(k, s * HALF + 0.05, r0, r1, n, False)
                if not k.lod:                                      # its inner and outer edge
                    for a, b in zip(t[:-1], t[1:]):
                        for r, turn in ((r1, -1), (r0, 1)):
                            k.face([(r * math.sin(q), s * HALF + d, r * math.cos(q)) for q, d in ((a, -0.05), (a, 0.05), (b, 0.05), (b, -0.05))][::turn])
    with k.use("led"):
        for s in (-1, 1):
            ring_strip(k, s * (HALF + 0.15), R - 0.3, R - 0.15, n, s < 0)
    hub = 1.7                                                      # half length of the hub
    for i in range(SPOKES):
        a = 360 * i / SPOKES
        with k.at(pitch=0, roll=a):                                # spoke upwards along z
            with k.use("steel"), p6.thin(k):
                w = (0.14, 0.34, 0.75)[k.lod]
                P = lambda s, u: np.array([0, s * (hub + (HALF - hub) * u), 1.0 + (R - 1.3) * u])
                for s in (-1, 1):
                    k.beam(P(s, 0), P(s, 1), w)
                if not k.lod:
                    m = 12
                    for j in range(m):
                        s = 1 if j % 2 else -1
                        k.beam(P(s, j / m), P(-s, (j + 1) / m), 0.07)
                    # flat side of the girder: a second chord
                    if not k.lod:
                        for s in (-1, 1):
                            for j in range(6):
                                q = P(s, (j + 0.5) / 6.5)
                                k.beam(q + [-0.02, 0, 0], q + [0.35 * (1 - j / 7), 0, 0.9], 0.05)
            if k.lod < 2:                                          # polygon of rods between the spokes
                c, d = 0.56 * R, math.radians(360 / SPOKES)
                with k.use("steel"), p6.thin(k):
                    for s in (-1, 1):
                        y = s * (hub + (HALF - hub) * 0.56)
                        k.beam((0, y, c), (c * math.sin(d), y, c * math.cos(d)), (0.07, 0.16)[k.lod])
            with k.use("led"):                                     # ray of light: long pointed leaf on both sides
                for s in (-1, 1):
                    y = s * (hub + 0.22)
                    q = [(0, y, 1.5), (0.34, y, 6.0), (0, y - s * 0.12, 9.6), (-0.34, y, 6.0)]
                    k.face(q); k.face(q[::-1])
                    if k.lod < 2:
                        with k.at(roll=180 / SPOKES):
                            q = [(0, y, 1.5), (0.26, y, 4.4), (0, y, 6.4), (-0.26, y, 4.4)]
                            k.face(q); k.face(q[::-1])
    with k.use("grey"):
        for s in (-1, 1):                                          # hub with its dishes
            with k.at(0, s * (hub - 0.2), 0, pitch=90 if s < 0 else -90):
                k.lathe([(1.15, -1.5), (1.15, 0.2), (0.75, 0.3), (0.75, 0.9)], k.seg(16, 8), crease=30)
            with k.at(0, s * (hub + 0.75), 0, pitch=90 if s < 0 else -90):
                k.lathe([(0.8, -0.05), (2.15, 0.0), (2.2, 0.12), (1.75, 0.5), (1.0, 0.72), (0, 0.8)], k.seg(24, 10), crease=60)
    if cabins:
        for i in range(CABINS):
            a = 2 * math.pi * (i + 0.5) / CABINS
            with k.at((R - 0.55) * math.sin(a), 0, (R - 0.55) * math.cos(a)):
                cabin(k)


def one_cabin(k):
    materials(k)
    cabin(k)


def legs(k):
    """Four tubes from the corners of the base plate to the axle, bearings, lattice mast with the ladder."""
    with k.use("steel"), p6.thin(k):
        for sx in (-1, 1):
            for sy in (-1, 1):
                foot, top = np.array([sx * 10.4, sy * 8.7, DECK]), np.array([sx * 0.75, sy * 2.75, AXLE - 0.4])
                k.tube([foot, foot + (top - foot) * 0.5, top], [0.55, 0.52, 0.45], 12)
                k.box(1.9, 1.9, 0.5, *foot[:2], DECK); k.frustum(shapely.box(foot[0] - 0.8, foot[1] - 0.8, foot[0] + 0.8, foot[1] + 0.8), 0.9, 0.7, DECK + 0.5)
                if k.lod < 2:
                    for t in (0.36, 0.7):                          # flanges
                        q = foot + (top - foot) * t
                        k.tube([q - (top - foot) * 0.004, q + (top - foot) * 0.004], 0.72, 12)
        for sy in (-1, 1):
            k.box(2.6, 0.9, 1.5, 0, sy * 2.85, AXLE - 0.85, bottom=True)
            for t in (0.3, 0.62):                                  # ties between the two legs of a side
                q = [np.array([sx * 10.4, sy * 8.7, DECK]) * (1 - t) + np.array([sx * 0.75, sy * 2.75, AXLE - 0.4]) * t for sx in (-1, 1)]
                k.beam(q[0], q[1], 0.28)
        if k.lod < 2:                                              # lattice mast behind the wheel
            y, w, z0, z1 = 4.3, 0.65, DECK, AXLE - 1.2
            m = 15 if not k.lod else 0
            for sx in (-1, 1):
                for sy in (-1, 1):
                    k.beam((sx * w, y + sy * w, z0), (sx * w, y + sy * w * 0.8 - 0.7, z1), 0.1 if not k.lod else 0.2)
            for i in range(m):
                a, b = z0 + (z1 - z0) * i / m, z0 + (z1 - z0) * (i + 1) / m
                u, v = -0.7 * i / m, -0.7 * (i + 1) / m
                s = 1 if i % 2 else -1
                k.beam((s * w, y - w + u, a), (-s * w, y - w + v, b), 0.055 if not k.lod else 0.09); k.beam((s * w, y + w + u, a), (-s * w, y + w + v, b), 0.055 if not k.lod else 0.09)
                if not k.lod:
                    k.beam((-w, y - s * w + u, a), (-w, y + s * w + v, b), 0.055); k.beam((w, y - s * w + u, a), (w, y + s * w + v, b), 0.055)
    with k.use("led"):                                             # lines of light on the legs
        for sx in (-1, 1):
            foot, top = np.array([sx * 10.4, -8.7, DECK]), np.array([sx * 0.75, -2.75, AXLE - 0.4])
            n = np.cross(top - foot, (1, 0, 0)); n /= np.linalg.norm(n)
            k.beam(foot + (top - foot) * 0.1 - n * 0.52, foot + (top - foot) * 0.95 - n * 0.44, 0.12)


def booth(k, x, y, w, d, h=2.75):
    """White ticket box with windows all round."""
    with k.use("cabin"):
        k.box(w, d, 1.0, x, y, DECK); k.box(w + 0.6, d + 0.6, 0.28, x, y, DECK + h, bottom=True); k.box(w * 0.98, d * 0.98, h - 2.35, x, y, DECK + 2.35)
    with k.use("booth"):
        k.box(w - 0.08, d - 0.08, 1.35, x, y, DECK + 1.0, top=False)
    if k.lod < 2:
        with k.use("cabin"):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    k.box(0.12, 0.12, h, x + sx * (w / 2 - 0.05), y + sy * (d / 2 - 0.05), DECK)
        k.lamp(x, y - d / 2 - 0.8, DECK + 2.4, 5)


def platform(k):
    """Base plate, boarding floor with stairs, arms, railings, canopy and ticket boxes."""
    a, b = 11.4, 10.1
    with k.use("plate"):
        k.box(2 * a, 2 * b, DECK + 1.2, 0, 0, -1.2)
        for s in (-1, 1):
            k.box(11.8, 3.6, 0.35 + 1.0, s * 17.3, 0, -1.0)        # arms along the plane of the wheel
        # ramp up to the plate at the front
        k.face([(-6.0, -b - 4.2, -0.05), (6.0, -b - 4.2, -0.05), (6.0, -b, DECK), (-6.0, -b, DECK)])
        for s in k.mirrored("x"):
            k.face([(6.0, -b - 4.2, -0.05), (6.0, -b - 4.2, -1.0), (6.0, -b, -1.0), (6.0, -b, DECK)])
        # boarding floor under the lowest cabins, with steps at both ends
        k.box(9.6, 6.4, BOARD - DECK, 0, 0, DECK)
        for s in (0, 180):
            with k.at(yaw=90 + s):
                with k.at(0, -4.8 - 6 * 0.32, DECK):
                    k.stairs(5.6, 6, (BOARD - DECK) / 6, 0.32, 0)
    with k.use("wood"):
        k.box(2 * a, 0.12, DECK + 1.05, 0, b + 0.05, -1.0)
        for s in (-1, 1):
            k.box(0.12, 2 * b, DECK + 1.05, s * (a + 0.05), 0, -1.0)
    # railing round the plate, open at the ramp
    path = [(-6.2, -b + 0.15), (-a + 0.15, -b + 0.15), (-a + 0.15, b - 0.15), (a - 0.15, b - 0.15), (a - 0.15, -b + 0.15), (6.2, -b + 0.15)]
    if k.lod < 2:
        for p, q in zip(path[:-1], path[1:]):
            with k.along(p, q, DECK) as L:
                with k.use("fence"):
                    p6.veil(k, L, 0.08, 1.05)
                with k.use("steel"):
                    k.box(L, 0.06, 0.06, L / 2, 0, 1.05, bottom=True)
                    for i in range(max(1, round(L / 2.4)) + 1):
                        k.box(0.07, 0.07, 1.1, L * i / max(1, round(L / 2.4)), 0, 0)
        for s in (-1, 1):                                          # and along the boarding floor
            with k.along((-4.8, s * 3.1) if s < 0 else (4.8, s * 3.1), (4.8, s * 3.1) if s < 0 else (-4.8, s * 3.1), BOARD) as L:
                with k.use("fence"):
                    p6.veil(k, L, 0.08, 1.05)
                with k.use("steel"):
                    k.box(L, 0.06, 0.06, L / 2, 0, 1.05, bottom=True)
    # arched canopy over the way in
    n = k.seg(14, 6)
    t = np.linspace(-1, 1, n + 1)
    arch = [(8.4 * q, 5.0 - 2.5 * q * q) for q in t]
    y0, y1 = -b - 1.2, -3.6
    with k.use("canopy"):
        for p, q in zip(arch[:-1], arch[1:]):
            k.face([(p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y1, q[1]), (p[0], y1, p[1])]); k.face([(p[0], y1, p[1] - 0.06), (q[0], y1, q[1] - 0.06), (q[0], y0, q[1] - 0.06), (p[0], y0, p[1] - 0.06)])
    if k.lod < 2:
        with k.use("steel"):
            for y in (y0, (y0 + y1) / 2, y1):
                for p, q in zip(arch[:-1], arch[1:]):
                    k.beam((p[0], y, p[1] - 0.1), (q[0], y, q[1] - 0.1), 0.18)
                for s in (-1, 1):
                    k.cylinder(0.09, 2.6 - DECK, s * 8.3, y, DECK, 8)
        with k.use("led"), k.at(0, y0 - 0.1, 0):
            p6.letters(k, "BUDAPEST EYE", 0, 5.15, 0.85, 0.05, 7.6, "DejaVu Sans")
        with k.use("steel"):
            k.box(7.8, 0.08, 0.1, 0, y0, 5.05)
    booth(k, -8.6, -7.6, 3.4, 2.6); booth(k, 8.6, -5.2, 3.0, 3.0); booth(k, 8.3, 7.2, 4.6, 2.8); booth(k, -8.3, 7.2, 4.6, 2.8)
    for x in (-5, 0, 5):
        k.lamp(x, -7.0, 4.0, 8)


def build(k):
    materials(k)
    platform(k)
    legs(k)
    for sx in (-1, 1):
        for sy in (-1, 1):
            k.flood(sx * 6.0, sy * 15.0, 0.4, 90, (-sx * 0.3, -sy))


def both(k):
    """Everything together, for pictures only."""
    build(k)
    with k.at(0, 0, AXLE):
        wheel(k)


INFO = {"name": "Budapest Eye", "local": "Budapest Óriáskerék", "year": 2017, "height": 65,
        "axle": [0, 0, AXLE], "axis": [0, 1, 0], "wheel": "budapest_eye_wheel", "radius": R, "cabins": CABINS, "cabin_radius": R - 0.55, "seconds_per_turn": 480,
        "frame": "axle and axis in the frame of the kit: x right, y into the depth, z up"}

if __name__ == "__main__":
    p6.refine(3.0, 40.0, 0.25, 2)
    if sys.argv[1:2] == ["preview"]:
        views = [((-38, -62, 1.7), (0, 0, 30), 62), ((0, -110, 30), (0, 0, 32), 38), ((-16, -22, 1.8), (-1, 0, 7), 65), ((9, -12, 40), (2, 0, 52), 60)]
        preview(both, sys.argv[2], views, (560, 420), int(sys.argv[3]) if len(sys.argv) > 3 else 0)
    else:
        s = Site(E, N, FRONT)
        ground = round(s.altitude() + float(s.ground(0, -14.3)), 2)  # the foot of the ramp; the park falls by 0.8 m to the opposite corner, where the plate stands higher
        split = sys.argv[1:2] == ["split"]
        if not split:
            export("budapest_eye", build, e=E, n=N, front=FRONT, ground=ground, info=INFO)
        p6.refine(None)                                            # the light on a turning wheel changes anyway
        export("budapest_eye_wheel", lambda k: wheel(k, not split), e=E, n=N, front=FRONT, ground=ground + AXLE, rays=(48, 32, 24), info={"part_of": "budapest_eye", "axis": [0, 1, 0]})
        if split:
            export("budapest_eye_cabin", one_cabin, e=E, n=N, front=FRONT, ground=ground + AXLE + R - 0.55, rays=(48, 32, 24), info={"part_of": "budapest_eye"})
