"""K-Bridge to Obuda Island, 1955.            run: python landmarks/k_bridge.py

Frame: x along the bridge, z = 0 at 96.5 m above the sea (the water).

Looked up (docs/landmarks.md): one span of 98 m; 6.1 m wide, mapped from x = -49.8 to 49.8 (OpenStreetMap). Estimated there on photographs: trusses 11 m high, panels of 3.4 m, so 29 panels.
Altitude of the road: no source gives it. The terrain is at 102.7 m 60 m to the west and at 104.3 m 60 m to the east of the middle; the road is a straight line between the two ends of the bridge,
  0.4 m above the ground there, with a camber of 0.1 m.
Measured on photographs 02 to 05, 10 percent: trusses 4.8 m apart, a second belt 2.4 m under the top girder, posts 0.42 m deep of two channels, wooden footways 1.25 m wide outside, railing 1.0 m.
Guessed: depth of the girders under the road (1.2 m), abutments.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_group2 import BELOW, calm, coarse_light, FOOTWAY, WATER, Road, bar, bars, crossbeams, drape, edge_of, meet, slab_fence, strips, veil, wall_to_ground  # noqa: E402

E, N, FRONT = 645.83, 6018.35, 229.3
site = Site(E, N, FRONT)
END, PANELS, Y = 49.0, 29, 2.4
HEIGHT, BELT = 11.0, 8.6                                           # top of the trusses and second belt above the road
WALK = (2.75, 4.0)


NAME = "K-híd"                                                     # of the deck on the map
CITY = tuple(float(np.median(edge_of(site, NAME, s, (-2.0, 0.0, 2.0)))) for s in (-1, 1))


def road_line():
    a, b = (site.altitude() + float(site.ground(c + s * 0.3, 0)) for s, c in zip((-1, 1), CITY))      # the road meets the bare ground at the edges of the mapped deck
    x = np.linspace(-END, END, 9)
    alt = a + (b - a) * (x + END) / (2 * END) + 0.1 * (1 - (x / END) ** 2)
    return Road(list(zip(x, alt)) + [(CITY[0], a), (CITY[1], b)])


road = road_line()
PADS = [p for s in (-1, 1) for p in meet(site, NAME, [road.deck()], s, -3.0, 3.0, slope=0.04, reach=12.0)]


def materials(k):
    k.material("paint", "#bfb29c", pattern="none", vary=0.24, rough=0.85)
    k.material("rust", "#8b6148", pattern="none", vary=0.24, rough=0.95)
    k.material("web", "#b3a48d", pattern="lattice", size=(1, 1), line=0.12, rough=0.85)
    k.material("fence", "#b78a6a", pattern="lattice", size=(1, 1000), line=0.2, rough=0.9)
    k.material("boards", "#c6a878", pattern="planks", size=(0.2, 1.3), line=0.012, color2="#7e6746", vary=0.16, rough=0.92)
    k.material("asphalt", "#7f7f80", pattern="none", vary=0.12, rough=0.93)
    k.material("under", "#5d4a3c", pattern="none", vary=0.2, rough=0.95)
    k.material("concrete", "#a8a196", pattern="none", vary=0.16, rough=0.93)
    k.material("glass", "#ffe6bd", kind="light", lit=1.2, rough=0.3)


def build(k):
    materials(k)
    P = np.linspace(-END + 0.3, END - 0.3, PANELS + 1)
    x = np.linspace(P[0], P[-1], 9 if k.lod < 2 else 3)
    zp, zx = road.z(P), road.z(x)
    for s in (-1, 1):
        y = s * Y
        with k.use("paint"):
            bar(k, x, y, zx + HEIGHT - 0.35, 0.5, 0.35); bar(k, x, y, zx - 1.2, 0.46, 0.6)
            if k.lod == 2:
                bar(k, x, y, zx + BELT, 0.3, 0.2, caps=False)
                veil(k, np.column_stack([x, 0 * x + y, zx - 0.7]), np.column_stack([x, 0 * x + y, zx + HEIGHT - 0.3]), 2 * (P[1] - P[0]), "web")
                continue
            bar(k, x, y, zx + BELT, 0.3, 0.22)
            up = lambda h, q=P, z=zp: np.column_stack([q, 0 * q + y, z + h])
            for d in (-0.17, 0.17):                                   # posts of two channels with laces between
                bars(k, up(-1.0) + [0, d, 0], up(HEIGHT - 0.2) + [0, d, 0], 0.09, 0.36, up=(1, 0, 0)) if k.lod == 0 else None
            if k.lod == 1:
                bars(k, up(-1.0), up(HEIGHT - 0.2), 0.36, 0.34, up=(1, 0, 0))
        half = (BELT - 0.9) / 2 + 0.2
        # K: from the middle of each post up and down to the next one, turned at the middle of the bridge
        i = np.arange(PANELS)
        left = i < PANELS // 2
        a, b = np.where(left, i, i + 1), np.where(left, i + 1, i)
        with k.use("paint"):
            bars(k, up(half)[b], up(BELT)[a], 0.26, 0.24, up=(0, 1, 0)); bars(k, up(half)[b], up(-0.7)[a], 0.26, 0.24, up=(0, 1, 0))
            if k.lod == 0:
                bars(k, up(BELT)[:-1], up(HEIGHT - 0.3)[1:], 0.12, 0.12); bars(k, up(BELT)[1:], up(HEIGHT - 0.3)[:-1], 0.12, 0.12)
        if k.lod == 0:
            with k.use("rust"):                                       # plates and bolts at the joints
                for h in (half, BELT + 0.1, 0.25):
                    for q in up(h):
                        k.box(0.46, 0.5, 0.5, q[0], q[1], q[2] - 0.25, bottom=True)
    if k.lod < 2:
        with k.use("paint"):
            A, B = np.column_stack([P, 0 * P - Y, zp + HEIGHT - 0.2]), np.column_stack([P, 0 * P + Y, zp + HEIGHT - 0.2])
            bars(k, A, B, 0.24, 0.24); bars(k, A - [0, 0, HEIGHT - BELT - 0.1], B - [0, 0, HEIGHT - BELT - 0.1], 0.18, 0.18)
            if k.lod == 0:
                bars(k, A[:-1], B[1:], 0.12, 0.12); bars(k, B[:-1], A[1:], 0.12, 0.12)
                m = (A + B) / 2 - [0, 0, HEIGHT - BELT - 0.1]
                bars(k, A, m, 0.1, 0.12); bars(k, B, m, 0.1, 0.12)
        crossbeams(k, P, zp - 0.3, 4.0, 0.28, 0.6, "under")
    # floor: road plate between the trusses, boards outside with railings
    with k.use("under"):
        bar(k, x, 0, zx - 0.3, 4.4, 0.3 - BELOW, mats=["under", "under", "asphalt", "under"])
    for s in (-1, 1):
        ym, w = s * (WALK[0] + WALK[1]) / 2, WALK[1] - WALK[0]
        with k.use("boards"):
            bar(k, x, ym, zx + 0.04, w, 0.08)
        with k.use("rust"):
            bar(k, x, s * WALK[1], zx - 0.14, 0.1, 0.2)
            slab_fence(k, np.column_stack([x, 0 * x + s * (WALK[1] - 0.05), zx + 0.12]), 1.0, 1.7, "rust", "fence", 0.17, 0.08)
        if k.lod < 2:                                                 # raised kerb at the posts
            with k.use("concrete"):
                bar(k, x, s * 2.4, zx - 0.1, 0.72, 0.1 + FOOTWAY)
    laid = strips(site, 120)
    if k.lod < 2:
        with k.use("asphalt"):
            drape(k, shapely.box(P[0], -2.05, P[-1], 2.05).difference(laid), road, -0.01)
    for f in (-1, 1):                                                 # abutments and ramps
        far = float(road.x[-1] if f > 0 else road.x[0])
        a, b = sorted((f * (END - 1.2), far))
        body = shapely.geometry.polygon.orient(shapely.box(a, -4.2, b, 4.2))
        c = np.asarray(body.exterior.coords)
        for p, q in zip(c[:-1], c[1:]):
            m = max(1, round(math.dist(p, q) / 6))
            path = [tuple(p + (q - p) * u) for u in np.linspace(0, 1, m + 1)]
            river = abs(p[0] - q[0]) < 0.1 and abs(p[0] - far) > 0.1
            with k.use("concrete"):
                wall_to_ground(k, path, road.z(np.array([v[0] for v in path])) + (-1.25 if river else -0.03), site)
        ramp = shapely.box(min(f * END, far), -4.2, max(f * END, far), 4.2)
        if k.lod < 2:
            with k.use("concrete"):
                k.box(1.0, 8.4, 0.25, f * (END - 0.7), 0, float(road.z(f * END)) - 1.45)
            with k.use("asphalt"):
                drape(k, ramp.difference(laid), road, -0.03)
            with k.use("under"):
                drape(k, ramp, road, -BELOW - 0.02)
    for q in (-36.0, 0.0, 36.0):
        z = float(road.z(q))
        with k.use("glass"):
            k.box(0.5, 0.25, 0.16, q, 0, z + BELT - 0.35, bottom=True)
        k.lamp(q, 0, z + BELT - 0.6, 9)
    calm(k)


if __name__ == "__main__":
    coarse_light(8.0, 26.0)
    export("k_bridge", build, e=E, n=N, front=FRONT, ground=WATER, rays=(48, 32, 24), deck=[road.deck()], pads=PADS, info={"name": "K-Bridge", "local": "K-híd", "year": 1955})
