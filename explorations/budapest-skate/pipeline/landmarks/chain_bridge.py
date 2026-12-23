"""Szechenyi Chain Bridge, 1839-1849, rebuilt 1949, renovated 2021-2023.            run: python landmarks/chain_bridge.py [preview]

Frame: x along the bridge to Pest, y across it (north is +y), z = 0 at the water, 96.5 m above the sea. The axis of the bridge is turned by 0.1 degrees against
the x axis of the site (middle between the two mapped footways).

Looked up (docs/landmarks.md; W = Wikipedia, D = Danube Commission album, O = OpenStreetMap):
  spans 88.71 + 202.6 + 88.71 m (W, D); deck 14.8 m wide, road 6.4 m, footways 2.2 m (W); hangers every 3.6 m, so links of 7.2 m on two chains that take turns (W, photo 04);
  arch 6.5 m wide (W); tower top 36.35 m above the water = 133 m above the sea (O); pier foot 31.9 x 10.9 m (O); piers at x = -104.5 and 98.1 (O).
Altitude of the road. Underside of the stiffening girder (D): 109.92 in the middle, 109.50 at 40 m, 109.08 at 65 m. A parabola within 30 m of the middle and then a
  straight fall of 1.68 percent goes through all three. At the abutments the drawing shows the underside at 106.35 m, so the side spans fall by 2.4 percent.
  The girder is 2.77 m deep (drawing, 9.72 pixels to a metre) and its top is 1.3 m above the footway (photo 08). The road therefore lies 1.35 m above the underside:
  111.27 in the middle, 109.82 at the towers, 107.69 at the abutments, and from there the Pest ramp goes down to the terrain.
  In Buda the terrain of the city (13 m of blur from satellite models, no laser points) puts Clark Adam ter at 113 m, 5 m above the end of the bridge, while the real square is level
  with it. The way behind the lions therefore rises by 5.9 percent, which also leaves room over the underpass at x = -219, and pads lead the square gently up from it (PADS).
Measured on photographs, 5 to 10 percent: distance of the chain planes 9.2 m (photo 05), tower shaft 18.3 x 8.0 m at its foot and 17.0 x 7.1 m under the frieze (04, 05), plinth 4.07 m,
  frieze 16.75 to 18.9 m, cornice to 20.1 m, attic to 22.75 m above the road (11), chains enter the towers 16 m above the road (04, 11), balcony round the tower 16.7 m long (04, drawing).
Guessed: shape of the abutments behind the lions, the anchor chambers.
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import export  # noqa: E402
from kit.kit import _earcut, preview  # noqa: E402
from kit.site import Site  # noqa: E402
from shared_group2 import BELOW, calm, coarse_light, beside, FOOTWAY, WATER, Road, bar, bars, battered, bulbs, drape, eyes, fan, halved, land, loft, openings, pins, rings, sheets, strips, under_ways, veil, wall_to_ground  # noqa: E402

E, N, FRONT = 263.20, 120.87, 164.2
site = Site(E, N, FRONT)
YAW = 0.1
MID, HALF, SIDE = -3.2, 101.3, 88.71                               # middle of the river span, half of it, side span
TOWERS = (MID - HALF, MID + HALF)
ENDS = (MID - HALF - SIDE, MID + HALF + SIDE)
CHAIN_Y, CHAIN_W, CHAIN_H, CHAIN_GAP = 4.6, 0.86, 0.36, 0.8        # plane of the chains, width and height of a chain, distance of the two chains
PANEL = 3.6
GIRDER_UP, GIRDER_DOWN = 1.42, 1.35                                # top and underside of the stiffening girder against the road
RAIL_Y = 7.36

# plan of the bridge at its ends (OpenStreetMap w197110386), in the frame of the site
PEST_END = [(186.8, -7.6), (182.4, -8.6), (189.7, -8.5), (189.7, -7.8), (217.7, -9.3), (217.7, -13.9), (228.4, -13.9), (228.2, 13.5), (217.6, 13.4), (217.6, 8.9), (189.6, 7.9), (189.6, 8.6), (182.3, 8.6), (186.8, 7.6)]


UNDERPASS = 104.9                                                   # floor of the pedestrian underpass at x = -219 (terrain step)
BUDA_X, PEST_X = -226.3, 228.0                                     # ends of the deck (map)
TUNNEL = (-304.0, 115.5)                                           # forecourt of the tunnel and its altitude (pads of siklo_tunnel.py)


def road_line():
    def alt(x):
        u = abs(x - MID)
        if u <= 30:
            return 111.27 - 2.8e-4 * u * u
        if u <= HALF:
            return 111.018 - 0.0168 * (u - 30)
        return 109.822 - 0.024 * (u - HALF)
    xs = sorted({*np.round(np.arange(ENDS[0], ENDS[1], 9.5), 2), *TOWERS, *ENDS, MID})
    mid = lambda x: x * math.tan(math.radians(YAW))
    pts = [(x, alt(x)) for x in xs]
    q = np.array([3.5, 7.0, 10.5, 14.0, 20.0, 26.0, ENDS[0] - BUDA_X, ENDS[0] - BUDA_X + 4.0])                      # behind the lions: from 2.4 percent down to 5.9 percent up in 14 m
    rise = np.where(q <= 14, -0.024 * q + 0.083 * q * q / 28, 0.245 + 0.059 * (q - 14))
    pts += [(ENDS[0] - a, alt(ENDS[0]) + h) for a, h in zip(q, rise)]
    return Road(pts + land(site, ENDS[1], alt(ENDS[1]), 1, mid=mid, first=0.024), mid)


road = road_line()
GAPS = under_ways(site, skip=("w346284006",))                      # paths under the ends; the quay road runs in front of the river wall
SQUARE = Polygon([(-226, -62), (-262, -62), (-292, -34), (-292, 13), (-284, 15), (-268, 24), (-261, 36), (-257, 56), (-243, 56), (-242, 42), (-226, 42)])      # up to the fronts of the houses
PADS = [*fan(site, [(BUDA_X, -14.0), (BUDA_X, 15.5)], float(road.z(BUDA_X)) + WATER, -1, slope=0.08, reach=62.0, signs=(1,), keep=SQUARE, under=UNDERPASS),
        *fan(site, [(TUNNEL[0], -15.0), (TUNNEL[0], 8.0)], TUNNEL[1], 1, slope=0.084, reach=26.0, signs=(-1,), keep=shapely.box(-304, -18, -276, 11)),
        *fan(site, [(PEST_X, -14.0), (PEST_X, 15.5)], float(road.z(PEST_X)) + WATER, 1, slope=0.05, reach=30.0, signs=(1,))]
# middle lines of the two footways, which the map shows as decks of their own (the loops around the towers left out)
WALKS = [[(-225.1, -13.2), (-219.7, -9.7), (-212.7, -7.2), (-206.5, -6.1), (-109.3, -6.4), (103.1, -6.3), (198.0, -6.5), (217.6, -7.4), (225.1, -9.2), (228.4, -11.1)],
         [(-227.5, 13.9), (-217.4, 7.7), (-212.3, 6.3), (-205.5, 5.7), (-109.4, 6.1), (103.0, 6.4), (210.2, 6.7), (221.7, 7.6), (228.3, 10.5)]]


def chain_z(x):
    """Middle of the upper chain: parabola in the river span, the same curvature in the side spans."""
    x = np.asarray(x, float)
    u = np.abs(x - MID)
    zt = float(road.z(TOWERS[0]))
    top, low = zt + 16.0, float(road.z(MID)) + GIRDER_UP + 0.26
    face = 3.55
    a = (top - low) / (HALF - face) ** 2
    L = SIDE - face
    end = float(road.z(ENDS[0])) + GIRDER_UP - 0.24
    s = u - HALF - face
    b = (end - top) / L - a * L
    return np.where(u < HALF, low + a * u * u, top + b * s + a * s * s)


def materials(k):
    k.material("stone", "#d6c8b0", pattern="ashlar", size=(1.55, 0.62), line=0.010, color2="#9c8d76", vary=0.09, rough=0.9)
    k.material("rustic", "#c7b89e", pattern="none", vary=0.17, rough=0.97)
    k.material("trim", "#d9cdb8", pattern="ashlar", size=(1.9, 3.0), line=0.008, color2="#a29480", vary=0.12, rough=0.9)
    k.material("pier", "#a5927a", pattern="ashlar", size=(2.6, 0.95), line=0.022, color2="#5f5345", vary=0.2, rough=0.93)
    k.material("granite", "#a39a8c", pattern="ashlar", size=(1.9, 0.62), line=0.014, color2="#5e584e", vary=0.15, rough=0.9)
    k.material("roof", "#9aa4a8", pattern="seams", size=(0.62, 3.0), line=0.03, vary=0.06, rough=0.55, metal=0.3)
    k.material("iron", "#85979a", pattern="none", vary=0.07, rough=0.5)
    k.material("plates", "#7f9194", pattern="seams", size=(0.0662, 7.2), line=0.016, vary=0.04, rough=0.5)
    k.material("dark", "#4d5a5d", pattern="none", vary=0.1, rough=0.6)
    k.material("slab", "#aaa69c", pattern="paving", size=(1.2, 2.4), line=0.012, vary=0.08, rough=0.92)
    k.material("under", "#6f7c7d", pattern="planks", size=(3.6, 1.1), line=0.03, color2="#454f50", vary=0.1, rough=0.7)
    k.material("web", "#7d8f92", pattern="lattice", size=(1, 1), line=0.145, rough=0.5)
    k.material("cross", "#85979a", pattern="lattice", size=(1, 1), line=0.075, rough=0.5)
    k.material("rods", "#7d8f92", pattern="lattice", size=(1, 1000), line=0.055, rough=0.5)
    k.material("lion", "#cabfab", pattern="none", vary=0.17, rough=0.95)
    k.material("bronze", "#4a4840", pattern="none", vary=0.12, rough=0.6, metal=0.5)
    k.material("glass", "#fbeccb", kind="light", lit=1.0, rough=0.3)
    k.material("bulb", "#fff3d6", kind="light", lit=1.6, rough=0.3)


# ---- tower ------------------------------------------------------------------------------------------------------------------------------------

PL_X, PL_Y, PL_H = 4.42, 9.6, 3.35                                 # plinth: half depth, half width, height of its moulding
ARCH_R, ARCH_SPRING = 3.25, 8.85
SH0, SH1 = 4.07, 16.75                                              # shaft from the plinth to the architrave
SX0, SX1, SY0, SY1 = 4.0, 3.55, 9.15, 8.5                          # half depth and half width of the shaft at its foot and at its top


def shaft_x(z):
    return SX0 + (SX1 - SX0) * (np.asarray(z, float) - SH0) / (SH1 - SH0)


def shaft_y(z):
    return SY0 + (SY1 - SY0) * (np.asarray(z, float) - SH0) / (SH1 - SH0)


def arch_line(z0, n=14):
    a = np.linspace(0, math.pi, n + 1)
    return [(ARCH_R, z0)] + [(ARCH_R * math.cos(t), ARCH_SPRING + ARCH_R * math.sin(t)) for t in a] + [(-ARCH_R, z0)]


def proud(k, poly, depth, bevel=0.0):
    """A stone on both arch faces of the shaft: poly in y, z; it stands `depth` out of the battered face."""
    c = np.asarray(shapely.geometry.polygon.orient(Polygon(poly)).exterior.coords)[:-1]
    m = c.mean(0)
    top = m + (c - m) * (1 - bevel)
    for s in (1, -1):
        a = np.column_stack([s * (shaft_x(c[:, 1]) - 0.02), c[:, 0], c[:, 1]])
        b = np.column_stack([s * (shaft_x(top[:, 1]) + depth), top[:, 0], top[:, 1]])
        n = len(c)
        k.face(b if s > 0 else b[::-1])
        for i in range(n):
            j = (i + 1) % n
            q = [a[i], a[j], b[j], b[i]]
            k.face(q if s > 0 else q[::-1])


def block_rows(k, length, z0, rows, h, size, depth=0.14, start=0.5):
    """Rustic blocks on a wall that looks towards -y from x = 0 to length."""
    for r in range(rows):
        m = max(1, round(length / size + (0.5 if r % 2 else 0)))
        edges = np.linspace(0, length, m + 1) if r % 2 == 0 or m < 2 else np.concatenate([[0], (np.arange(1, m) - 0.5) * length / (m - 1), [length]])
        for a, b in zip(edges[:-1], edges[1:]):
            w, z = b - a - 0.07, z0 + r * h + 0.035
            x = (a + b) / 2
            u, up = np.array([-1, 1, 1, -1]), np.array([0, 0, 1, 1])
            foot = np.column_stack([x + u * w / 2, 0.0 * u, z + up * (h - 0.07)])
            face = np.column_stack([x + u * (w / 2 - 0.07), 0.0 * u - depth, z + 0.06 + up * (h - 0.19)])
            # the corners are shared between the face and its bevels: the light runs softly round the edges as on split stone
            lean = np.column_stack([u, 0.0 * u, up * 2.0 - 1])
            n = np.concatenate([lean + [0, -0.5, 0], lean * 0.45 + [0, -1, 0]])
            f = [[4, 5, 6], [4, 6, 7]] + [t for i in range(4) for t in ([i, (i + 1) % 4, (i + 1) % 4 + 4], [i, (i + 1) % 4 + 4, i + 4])]
            k.mesh(np.concatenate([foot, face]), f, None, n / np.linalg.norm(n, axis=1)[:, None])


def arms(k):
    """Arms of Hungary with crown and branches over the arch, looking towards -y, feet of the shield at z = 0; about 3 m high."""
    if k.lod == 2:
        return
    c = [(0, 0, 0.95, 0.52, 0.14, 0.62), (0, 0, 0.42, 0.36, 0.13, 0.42), (0, -0.05, 1.75, 0.46, 0.2, 0.2), (0, -0.05, 2.02, 0.34, 0.2, 0.26), ("cap", 0, -0.05, 2.25, 0.04, -0.05, 2.45, 0.05, 0.04)]
    for s in (-1, 1):
        for t in np.linspace(0, 1, 6):
            c.append(("cap", s * (0.55 + 0.1 * t), 0, 0.1 + 1.3 * t, s * (0.95 + 0.2 * math.sin(3 * t)), -0.05, 0.42 + 1.35 * t, 0.15, 0.08))
        c.append(("cap", s * 0.2, 0, -0.02, s * 1.1, 0, 0.16, 0.12, 0.08))
    k.blobs(c, 0.055, tris=560 if k.lod == 0 else 160)
    if k.lod == 0:
        for z, w in ((0.72, 0.6), (1.0, 0.72), (1.28, 0.7)):          # stripes of the shield
            k.box(w / 2, 0.08, 0.1, -w / 4, -0.13, z, bottom=True)
        k.box(0.09, 0.08, 0.75, 0.26, -0.13, 0.62, bottom=True); k.box(0.34, 0.08, 0.09, 0.26, -0.13, 1.08, bottom=True)


def lion_head(k):
    k.blobs([(0, -0.1, 0, 0.62, 0.4, 0.72), (0, -0.42, 0.08, 0.36, 0.3, 0.4), (0, -0.66, -0.12, 0.2, 0.2, 0.17), (0, -0.55, -0.4, 0.16, 0.16, 0.14), (-0.17, -0.62, 0.16, 0.09, 0.09, 0.07), (0.17, -0.62, 0.16, 0.09, 0.09, 0.07),
             ("cap", -0.42, -0.25, 0.3, -0.5, -0.2, -0.6, 0.2, 0.12), ("cap", 0.42, -0.25, 0.3, 0.5, -0.2, -0.6, 0.2, 0.12)], 0.07, tris=320)


def tower(k):
    """One tower in its own frame: x along the bridge, z = 0 at the road."""
    low = -0.75
    # plinth: two legs left and right of the way
    if k.lod == 2:
        with k.use("stone"):
            arch = Polygon(arch_line(low, 6))
            face = Polygon([(-PL_Y, low), (PL_Y, low), (PL_Y, SH0), (float(shaft_y(SH0)), SH0), (SY1, 18.9), (-SY1, 18.9), (-float(shaft_y(SH0)), SH0), (-PL_Y, SH0)]).difference(arch)
            for p in shapely.get_parts(face):
                v, f = _earcut(p)
                k.mesh(np.column_stack([0 * v[:, 0] + 3.8, v]), f, uv=v); k.mesh(np.column_stack([0 * v[:, 0] - 3.8, v]), f[:, ::-1], uv=v)
            for s in (-1, 1):
                q = [(3.8, s * PL_Y, low), (-3.8, s * PL_Y, low), (-3.8, s * SY1, 18.9), (3.8, s * SY1, 18.9)]
                k.face(q if s > 0 else q[::-1])
            c = arch_line(low, 6)
            for a, b in zip(c[:-1], c[1:]):
                k.face([(3.8, a[0], a[1]), (3.8, b[0], b[1]), (-3.8, b[0], b[1]), (-3.8, a[0], a[1])])
        with k.use("trim"):
            k.box(10.4, 21.3, 1.1, z=18.95, bottom=True); k.box(6.9, 17.8, 2.5, z=20.05)
        return
    for s in k.mirrored("y"):
        leg = [(-PL_X, ARCH_R), (PL_X, ARCH_R), (PL_X, PL_Y), (-PL_X, PL_Y)]
        with k.use("rustic"):
            k.prism(leg, low, SH0, top=True)
            if k.lod == 0:
                h = (PL_H - 0.1 - low) / 6
                for a, b, size in ((leg[1], leg[2], 2.2), (leg[2], leg[3], 2.25), (leg[3], leg[0], 2.2), (leg[0], leg[1], 2.25)):
                    with k.along(a, b) as L:
                        block_rows(k, L, low, 6, h, size)
        with k.use("trim"):
            c = [leg[0], leg[1], leg[2], leg[3]]
            k.sweep([(0.1, 0), (0.16, 0.06), (0.16, 0.2), (0.3, 0.42), (0.42, 0.46), (0.42, 0.62), (0.5, 0.72), (0, 0.78)] if k.lod == 0 else [(0, 0), (0.45, 0.45), (0.45, 0.72), (0, 0.78)], c, True, PL_H)
    # shaft: battered faces with the arch
    arch = Polygon(arch_line(SH0 - 0.05))
    face = Polygon([(-SY0, SH0 - 0.05), (SY0, SH0 - 0.05), (SY1, SH1), (-SY1, SH1)]).difference(arch)
    with k.use("stone"):
        v, f = _earcut(max(shapely.get_parts(face), key=lambda p: p.area))
        k.mesh(np.column_stack([shaft_x(v[:, 1]), v]), f, uv=v); k.mesh(np.column_stack([-shaft_x(v[:, 1]), v]), f[:, ::-1], uv=v + [0.7, 0])
        for s in (-1, 1):
            q = np.array([(SX0, s * SY0, SH0), (-SX0, s * SY0, SH0), (-SX1, s * SY1, SH1), (SX1, s * SY1, SH1)])
            uv = np.array([(0, SH0), (2 * SX0, SH0), (SX0 + SX1, SH1), (SX0 - SX1, SH1)])
            i = [[0, 1, 2], [0, 2, 3]]
            k.mesh(q, i if s > 0 else np.array(i)[:, ::-1], uv)
    with k.use("rustic"):                                          # the passage
        c = arch_line(SH0 - 0.05)
        run = 0.0
        for a, b in zip(c[:-1], c[1:]):
            L = math.dist(a, b)
            xa, xb = float(shaft_x(a[1])), float(shaft_x(b[1]))
            k.mesh([(xa, *a), (xb, *b), (-xb, *b), (-xa, *a)], [[0, 1, 2], [0, 2, 3]], uv=[(0, run), (0, run + L), (2 * xb, run + L), (2 * xa, run)])
            run += L
        # stones beside the opening, long and short in turn, and the wedge stones over it
        rows = 5 if k.lod == 0 else 3
        zs = np.linspace(SH0 + 0.02, ARCH_SPRING, rows + 1)
        for i in range(rows):
            for s in (-1, 1):
                w = 2.0 if (i % 2 == 0) == (rows == 5) else 1.45
                proud(k, [(s * ARCH_R, zs[i] + 0.04), (s * (ARCH_R + w), zs[i] + 0.04), (s * (ARCH_R + w), zs[i + 1] - 0.04), (s * ARCH_R, zs[i + 1] - 0.04)], 0.22, 0.06)
        m = 13 if k.lod == 0 else 7
        gap = 0.012
        for i in range(m):
            if i == m // 2:
                continue
            a, b = math.pi * i / m + gap, math.pi * (i + 1) / m - gap
            w = 2.0 if i % 2 == 0 else 1.45
            r1 = ARCH_R + w
            if k.lod and i % 2:
                continue
            proud(k, [(r * math.cos(t), ARCH_SPRING + r * math.sin(t)) for r, t in ((ARCH_R, a), (r1, a), (r1, b), (ARCH_R, b))], 0.22, 0.06)
    with k.use("trim"):
        proud(k, [(-0.42, ARCH_SPRING + ARCH_R - 0.05), (0.42, ARCH_SPRING + ARCH_R - 0.05), (0.72, ARCH_SPRING + ARCH_R + 1.6), (-0.72, ARCH_SPRING + ARCH_R + 1.6)], 0.42, 0.05)
        for yaw in (90, -90):
            with k.at(yaw=yaw):
                with k.at(0, -float(shaft_x(12.6)) - 0.42, 12.75):
                    lion_head(k) if k.lod == 0 else None
                k.box(2.9, 0.5, 0.18, 0, -float(shaft_x(13.7)) - 0.1, 13.7, bottom=True)
                with k.at(0, -float(shaft_x(15)) - 0.06, 13.9):
                    arms(k)
    # slots of the chains
    with k.use("dark"), k.nocollide():
        for s in (-1, 1):
            for t in (-1, 1):
                z0, z1 = 14.65, 16.45
                p = [(t * (float(shaft_x(z)) + 0.012), s * CHAIN_Y + d, z) for d, z in ((-0.5, z0), (0.5, z0), (0.5, z1), (-0.5, z1))]
                k.face(p if t > 0 else p[::-1])
    # architrave, frieze with brackets and rosettes, cornice, attic
    rect = lambda x, y: [(-x, -y), (x, -y), (x, y), (-x, y)]
    fx, fy = SX1 + 0.08, SY1 + 0.08
    with k.use("trim"):
        k.sweep([(-0.1, 0), (0.1, 0.04), (0.14, 0.1), (0.14, 0.24), (0.02, 0.3)] if k.lod == 0 else [(0, 0), (0.13, 0.04), (0.13, 0.26), (0, 0.3)], rect(SX1, SY1), True, SH1)
        k.prism(rect(fx, fy), SH1 + 0.28, 18.45, top=False)
        k.sweep([(0, 0), (0.22, 0.05), (0.22, 0.2), (0.3, 0.24)] if k.lod == 0 else [(0, 0), (0.25, 0.22)], rect(fx, fy), True, 18.3)
        k.sweep([(0.3, 0), (0.62, 0.02), (0.62, 0.32), (0.7, 0.36), (1.32, 0.42), (1.36, 0.8), (1.5, 0.88), (1.72, 1.12), (1.8, 1.16), (1.8, 1.32), (0.2, 1.62)] if k.lod == 0 else [(0.3, 0), (0.7, 0.34), (1.32, 0.4), (1.8, 1.16), (1.8, 1.32), (0.2, 1.62)], rect(fx, fy), True, 18.52)
        if k.lod == 0:
            with k.nocollide():
                for (a, b), n in (((rect(fx, fy)[0], rect(fx, fy)[1]), 5), ((rect(fx, fy)[1], rect(fx, fy)[2]), 10), ((rect(fx, fy)[2], rect(fx, fy)[3]), 5), ((rect(fx, fy)[3], rect(fx, fy)[0]), 10)):
                    with k.along(a, b) as L:
                        for i in range(n):
                            x = 0.22 + (L - 0.44) * i / (n - 1)
                            k.box(0.34, 0.3, 1.1, x, -0.15, 17.1, bottom=True, top=False); k.box(0.4, 0.5, 0.26, x, -0.25, 18.08, bottom=True, top=False)
                        step = (L + 1.0) / round((L + 1.0) / 0.52)
                        for i in range(round((L + 1.0) / step)):
                            k.box(0.29, 0.24, 0.26, -0.5 + step * (i + 0.5), -0.7, 18.58, bottom=True, top=False)
                        with k.use("bronze"):
                            for i in range(n - 1):
                                x = 0.22 + (L - 0.44) * (i + 0.5) / (n - 1)
                                with k.at(x, -0.02, 17.62, pitch=90):
                                    k.lathe([(0.3, 0), (0.22, 0.11), (0, 0.06)], 7)
    with k.use("stone"):
        k.prism(rect(3.3, 8.85), 20.0, 22.05, top=False)
        k.prism(rect(3.78, 6.9), 20.0, 22.05, top=False)
    with k.use("trim"):
        cap = [(0, 0), (0.1, 0.05), (0.14, 0.16), (0.32, 0.22), (0.4, 0.44), (0.4, 0.52)] if k.lod == 0 else [(0, 0), (0.4, 0.3), (0.4, 0.52)]
        k.sweep(cap, rect(3.3, 8.85), True, 22.05); k.sweep(cap, rect(3.78, 6.9), True, 22.05)
        k.flat(Polygon(rect(3.69, 9.24)).union(Polygon(rect(4.17, 7.29))), 22.57)
    with k.use("roof"):
        k.hip_roof(Polygon(rect(3.6, 9.1)), 0.35, 22.575)
        k.sweep([(1.75, 1.33), (0.2, 1.66)], rect(fx, fy), True, 18.52)


def pier(k):
    """Pier of a tower below the road, frame of the tower."""
    z = lambda alt: alt - WATER - float(road.z(TOWERS[0]))
    top, base = z(106.9), z(93.0)
    with k.use("pier"):
        body = [(5.4, -10.0), (5.4, 10.0), (-5.4, 10.0), (-5.4, -10.0)]
        grow = lambda q: [(x + math.copysign(0.15 * (top - q), x), y + math.copysign(0.076 * (top - q), y)) for x, y in body]
        battered(k, [(grow(base), base), (body, top)])
        with k.use("granite"):
            k.sweep([(-0.05, 0), (0.18, 0.05), (0.18, 0.4), (-0.1, 0.5)], [body[i] for i in (3, 0, 1, 2)], True, top - 0.3)
            for s in k.mirrored("y"):                               # breakwater: pointed plan, stepped cap like half a dome
                y0 = 10.0
                def ring(f, q, lift=0.0):
                    p = [(5.75 * (1 - t ** 2.0) * f, y0 - 1.2 + (7.0 - lift) * f * t + 0) for t in np.linspace(0, 1, 6 if k.lod == 0 else 4)]
                    return np.array([(p[0][0], y0 - 2.5)] + p + [(-x, y) for x, y in p[::-1][1:]] + [(-p[0][0], y0 - 2.5)])
                a, b = z(101.0), z(102.9)
                steps = [(ring(1.13, base), base), (ring(1.0, a), a)]
                if k.lod < 2:
                    steps += [(ring(0.93, a), a + 0.02), (ring(0.9, a), a + 0.55), (ring(0.83, a), a + 0.57), (ring(0.78, a), a + 1.05), (ring(0.66, a), a + 1.45), (ring(0.4, a), a + 1.8), (ring(0.1, a), b)]
                else:
                    steps += [(ring(0.8, a), a + 1.0), (ring(0.2, a), b)]
                battered(k, steps)
    if k.lod == 2:
        with k.use("trim"):
            k.box(16.7, 25.8, 0.8, z=-0.75, bottom=True)
            for s in (-1, 1):
                k.box(16.7, 0.4, 1.2, 0, s * 12.7, 0.05)
        return
    # iron brackets under the balcony
    with k.use("iron"):
        for s in k.mirrored("y"):
            for i in range(6):
                x = (i - 2.5) * 2.9
                k.box(0.45, 3.2, 0.6, x, 11.2, -1.36, bottom=True)
                if k.lod == 0:
                    with k.at(x, 12.75, -1.1, yaw=90, pitch=90):
                        k.lathe([(0.42, -0.35), (0.42, 0.35), (0, 0.35)], 10, a0=0, a1=360)
    # balcony round the tower: slab, parapet, iron posts
    with k.use("trim"):
        for s in k.mirrored("y"):
            edge = [(8.35, 7.55), (8.35, 12.9), (-8.35, 12.9), (-8.35, 7.55)]
            slab = Polygon([(8.35, 4.9), *edge[1:3], (-8.35, 4.9)])
            k.prism(slab, -0.72, -0.12, top=False, bottom=True)
            k.sweep([(0, 0), (0.12, 0.05), (0.3, 0.3), (0.3, 0.42), (0, 0.46)], edge, z=-0.35)
            w = 0.36
            k.sweep([(-w, 0), (0, 0), (0, 0.95), (0.06, 1.0), (0.06, 1.2), (-w - 0.06, 1.2), (-w - 0.06, 1.0), (-w, 0.95), (-w, 0)], [(x * 0.99, y - 0.06) for x, y in edge], z=0.02)
    with k.use("iron"):
        for s in k.mirrored("y"):
            for x in (-3.35, 0, 3.35):
                aedicule(k, x, 12.62, 1.0, 2.1)
            for x in (-6.7, 6.7):
                aedicule(k, x, 12.62, 1.35, 2.6)
                lantern(k, x, 12.62, 2.55, 2.3)


def aedicule(k, x, y, w, h):
    """Cast iron post in the parapet with a round top and a shell in it."""
    d = 0.62
    with k.at(x, y, 0.05):
        if k.lod == 0:
            k.box(w * 1.12, d * 1.15, h * 0.12); k.box(w * 1.06, d * 1.08, h * 0.05, z=h * 0.68, bottom=True)
        r = w / 2
        out = [(-r, h * 0.12), (r, h * 0.12)] + [(r * math.cos(t), h - r * 0.8 + r * 0.8 * math.sin(t)) for t in np.linspace(0, math.pi, 7 if k.lod == 0 else 4)]
        with k.at(0, -d / 2):
            k.plate(out, d)
        if k.lod == 0:
            for yaw in (0, 180):
                with k.at(yaw=yaw), k.use("dark"), k.nocollide():
                    k.box(w * 0.62, 0.05, h * 0.36, 0, -d / 2 - 0.02, h * 0.24, bottom=True)
                    for t in (0.5, math.pi / 2, math.pi - 0.5):
                        k.beam((0, -d / 2 - 0.02, h * 0.79), (0.36 * w * math.cos(t), -d / 2 - 0.02, h * 0.79 + 0.3 * w * math.sin(t)), 0.05, 0.07, caps=False)


def lantern(k, x, y, z, s=3.0):
    """Lamp of 1849 pattern: turned iron body and a four-sided lantern that widens upwards; s = height from foot to crown."""
    if k.lod == 2:
        bulbs(k, [(x, y, z + s * 0.8)], 0.3, "glass")
        return
    with k.at(x, y, z, scale=s / 2.1):
        with k.use("iron"):
            if k.lod == 0:
                k.lathe([(0.25, 0), (0.13, 0.12), (0.2, 0.36), (0.085, 0.75), (0.08, 1.04), (0.27, 1.27)], 5, crease=100)
            else:
                k.lathe([(0.16, 0), (0.26, 1.25)], 4)
        with k.use("glass"):
            foot = [(-0.2, -0.2), (0.2, -0.2), (0.2, 0.2), (-0.2, 0.2)]
            k.frustum(foot, 0.55, 1.42, 1.27, top=False); k.face([(a, b, 1.27) for a, b in foot[::-1]])
        with k.use("dark"):
            if k.lod == 0:
                k.box(0.64, 0.64, 0.07, z=1.8, bottom=True)
            k.pyramid([(-0.3, -0.3), (0.3, -0.3), (0.3, 0.3), (-0.3, 0.3)], 0.2, 1.87)
            if k.lod == 0:
                edge = np.array(foot)
                bars(k, np.column_stack([edge, 0 * edge[:, 0] + 1.27]), np.column_stack([edge * 1.425, 0 * edge[:, 0] + 1.82]), 0.035)


# ---- lions ------------------------------------------------------------------------------------------------------------------------------------

def lion(k, length=4.6):
    """Lying lion that looks towards -y with raised head and open mouth, forelegs stretched out, thick mane (photos 06, 07)."""
    c = [(0, 0.55, 0.5, 0.36, 0.95, 0.38), (0, -0.25, 0.72, 0.42, 0.55, 0.5), (0, 1.2, 0.46, 0.42, 0.46, 0.42), (0, 0.3, 0.72, 0.28, 0.7, 0.22),
         # mane: rings of locks round neck and chest
         (0, -0.56, 1.22, 0.56, 0.42, 0.62), (0, -0.72, 0.74, 0.46, 0.34, 0.46), (0, -0.55, 1.66, 0.42, 0.34, 0.26),
         # head
         (0, -1.0, 1.5, 0.27, 0.27, 0.28), (0, -1.24, 1.38, 0.19, 0.17, 0.14), (0, -1.16, 1.17, 0.15, 0.16, 0.07), (0, -1.38, 1.45, 0.09, 0.05, 0.05),
         ("cap", 0, -1.08, 1.62, 0, -1.33, 1.49, 0.1, 0.08), (-0.4, -0.86, 1.78, 0.1, 0.06, 0.1), (0.4, -0.86, 1.78, 0.1, 0.06, 0.1)]
    for r, y, m in ((0.5, -0.95, 12), (0.62, -0.7, 14)):             # two rings of locks round the face
        for i, a in enumerate(np.linspace(-2.75, 2.75, m)):
            x, z = r * math.sin(a), 1.4 + r * math.cos(a)
            c.append(("cap", x * 0.8, y, 1.4 + (z - 1.4) * 0.8, x * 1.1, y + 0.3, z - 0.16 - 0.08 * (i % 2), 0.11, 0.07))
    for s in (-1, 1):
        for q in (0.0, 0.3, 0.6):
            c.append(("cap", s * (0.38 + 0.05 * q), -0.62 + q * 0.4, 1.2 - q * 0.3, s * 0.4, -0.5 + q * 0.3, 0.66 - q * 0.2, 0.1, 0.07))
        c += [("cap", s * 0.3, -0.4, 0.55, s * 0.33, -0.75, 0.2, 0.19, 0.15), ("cap", s * 0.33, -0.7, 0.16, s * 0.33, -1.6, 0.13, 0.145, 0.12), (s * 0.33, -1.68, 0.12, 0.17, 0.2, 0.12),
              ("cap", s * 0.42, 1.25, 0.42, s * 0.5, 0.55, 0.32, 0.28, 0.17), ("cap", s * 0.52, 0.6, 0.18, s * 0.52, 1.15, 0.13, 0.13, 0.12), (s * 0.52, 0.42, 0.12, 0.13, 0.22, 0.11)]
    c += [("cap", 0.3, 1.62, 0.3, 0.72, 1.3, 0.1, 0.07, 0.06), ("cap", 0.72, 1.3, 0.1, 0.74, 0.75, 0.1, 0.06, 0.1)]
    s = length / 3.4
    with k.at(scale=s):
        k.blobs(c, 0.044, smooth=0.3, tris=2300 if k.lod == 0 else 600)


def lion_block(k):
    """Lion on its block, frame: looks towards -y, z = 0 at the footway. The block is 7.3 m long and 2.3 m wide."""
    L, W = 7.0, 2.2
    r = lambda g: [(-W / 2 - g, -L / 2 - g), (W / 2 + g, -L / 2 - g), (W / 2 + g, L / 2 + g), (-W / 2 - g, L / 2 + g)]
    if k.lod == 2:
        with k.use("lion"):
            k.box(W + 0.4, L + 0.4, 3.0); k.box(0.9, 3.2, 1.2, 0, 0.6, 3.0); k.box(1.1, 1.5, 2.4, 0, -1.2, 3.0)
        return
    with k.use("trim"):
        k.prism(r(0.1), -0.3, 1.05); k.sweep([(0, 0), (0.06, 0.05), (0, 0.14)], r(0.1), True, 1.05)
        k.prism(r(-0.02), 1.0, 2.55)
        k.sweep([(-0.02, 0), (0.06, 0.03), (0.1, 0.14), (0.34, 0.26), (0.36, 0.42), (0.42, 0.48), (0.42, 0.56), (-0.3, 0.6)] if k.lod == 0 else [(0, 0), (0.36, 0.3), (0.4, 0.55), (-0.3, 0.6)], r(-0.02), True, 2.45)
        k.flat(Polygon(r(-0.2)), 3.05)
        k.box(1.9, 5.6, 0.16, 0, 0, 3.04)
    with k.use("bronze"):
        for yaw in (0, 180):
            with k.at(yaw=yaw):
                o = [(0.55 * a, 1.78 + 0.62 * b) for a, b in ((-1, -0.6), (-0.6, -1), (0.6, -1), (1, -0.6), (1, 0.6), (0.6, 1), (-0.6, 1), (-1, 0.6))]
                with k.at(0, -L / 2 - 0.03):
                    k.plate(o, 0.1)
                if k.lod == 0:
                    with k.at(0, -L / 2 - 0.05, 1.3):
                        k.blobs([(0, 0, 0.5, 0.3, 0.1, 0.36), (0, 0, 0.95, 0.22, 0.1, 0.12), ("cap", -0.38, 0, 0.2, -0.36, 0, 0.8, 0.08, 0.08), ("cap", 0.38, 0, 0.2, 0.36, 0, 0.8, 0.08, 0.08), ("cap", -0.35, 0, 0.1, 0.35, 0, 0.1, 0.06, 0.06)], 0.06, tris=220)
    with k.use("lion"):
        with k.at(0, -0.1, 3.2):
            lion(k)


# ---- deck -------------------------------------------------------------------------------------------------------------------------------------

def stations(a, b, step=PANEL):
    n = max(1, round((b - a) / step))
    return np.linspace(a, b, n + 1)


SPANS = [(ENDS[0], TOWERS[0] - 5.0), (TOWERS[0] + 5.0, TOWERS[1] - 5.0), (TOWERS[1] + 5.0, ENDS[1])]      # girders end at the towers


def girder(k):
    """Stiffening girders, cross girders, brackets of the footways and railings between two supports."""
    for a, b in SPANS:
        x = np.unique(np.concatenate([[a, b], road.x[(road.x > a + 1) & (road.x < b - 1)]]))
        x = x if k.lod == 0 else halved(x)
        if k.lod == 2:
            x = np.linspace(a, b, 3 + 6 * (b - a > 150))
        z = road.z(x)
        P = stations(a, b)
        zp = road.z(P)
        for s in (-1, 1):
            y = s * CHAIN_Y
            with k.use("iron"):
                bar(k, x, y, z + GIRDER_UP - 0.07, 1.06, 0.07)
                bar(k, x, y, z + GIRDER_UP - 0.45, 0.92, 0.38)
                bar(k, x, y, z - GIRDER_DOWN, 0.96, 0.32)
                if k.lod == 0:
                    lo, hi = zp - GIRDER_DOWN + 0.3, zp + GIRDER_UP - 0.42
                    for d in (-0.42, 0.42):                          # crossed flat bars, 19 cm wide
                        veil(k, np.column_stack([P, 0 * P + y + d, lo]), np.column_stack([P, 0 * P + y + d, hi]), PANEL, "web")
                    bars(k, np.column_stack([P, 0 * P + y, lo]), np.column_stack([P, 0 * P + y, hi]), 0.24, 0.9, up=(0, 1, 0))
                    with k.nocollide():                              # rows of rivets under the flange read as a fine line
                        bar(k, x, y, z + GIRDER_UP - 0.29, 0.97, 0.05, caps=False)
                else:
                    veil(k, np.column_stack([x, 0 * x + y, z - 1.1]), np.column_stack([x, 0 * x + y, z + 1.05]), PANEL, "web")
        if k.lod == 2:
            with k.use("under"):
                bar(k, x, 0, z - 1.0, 14.7, 0.9)
            continue
        # body of the deck: road plate between the girders, footway plates outside
        with k.use("under"):
            bar(k, x, 0, z - 0.42, 8.3, 0.42 - BELOW, mats=["under", "under", "slab", "under"], caps=False)
            for s in (-1, 1):
                bar(k, x, s * 6.2, z - 0.12, 2.3, 0.12 + 0.04, mats=["under", "under", "slab", "under"], caps=False)
        with k.use("iron"):
            for s in (-1, 1):                                       # edge of the footway: the ledge on which the railing stands
                o = s
                c = [(6.98, -0.08), (7.2, -0.42), (7.3, -0.42), (7.36, -0.2), (7.5, -0.02), (7.5, 0.15), (6.98, 0.15)]
                rows = np.stack([np.column_stack([x, 0 * x + o * p, z + q]) for p, q in c], 1)
                loft(k, rows if s > 0 else rows[:, ::-1], caps=True)
            q = P[1:-1]
            zq = road.z(q)
            n = len(q)
            if k.lod == 0:
                with k.use("dark"):
                    bars(k, np.column_stack([q, 0 * q - 4.2, zq - 0.78]), np.column_stack([q, 0 * q + 4.2, zq - 0.78]), 0.3, 0.74, sides=(0, 1, 3))
                    for y in (-2.6, -0.9, 0.9, 2.6):
                        bar(k, x, y, z - 0.72, 0.2, 0.3, caps=False)
                    shape = [(5.05, -0.1), (5.05, -1.02), (5.8, -0.66), (7.2, -0.38), (7.2, -0.1)]
                    for s in (-1, 1):
                        for xx, zz in zip(q, zq):
                            p = [(xx + s * 0.012, s * y, zz + h) for y, h in shape]
                            k.face(p); k.face([(xx - s * 0.012, y, h) for _, y, h in p[::-1]])
        railing(k, a, b)
        hangers(k, P)


def railing(k, a, b):
    """Cast iron railing of the footways: posts every 1.2 m, a stronger one every 3.6 m, crossed bars with a rosette, broad handrail."""
    P = np.linspace(a + 0.6, b - 0.6, 3 * round((b - a - 1.2) / 3.6) + 1)
    H = 1.1
    for s in (-1, 1):
        y = s * RAIL_Y
        z = road.z(P) + 0.15
        L = np.column_stack([P, 0 * P + y, z])
        with k.use("iron"):
            x = np.unique(np.concatenate([P[[0, -1]], road.x[(road.x > P[0] + 1) & (road.x < P[-1] - 1)]]))
            x = (x, halved(x), np.linspace(P[0], P[-1], 7))[k.lod]
            bar(k, x, y, road.z(x) + 0.15 + H - 0.1, 0.13, 0.1)
            if k.lod:
                veil(k, L[:: 3 if k.lod == 1 else 12], L[:: 3 if k.lod == 1 else 12] + [0, 0, H - 0.08], 1.2, "web")
                continue
            up = np.array([0, 0, H - 0.1])
            low = np.array([0, 0, 0.06])
            sheets(k, L[:-3:3] + low, L[3::3] + low, L[3::3] + up, L[:-3:3] + up, 1.2, "cross")
            main = np.arange(len(P)) % 3 == 0
            bars(k, L[~main], L[~main] + up, 0.03, 0.075, sides=(1, 3))
            bars(k, L[main], L[main] + up, 0.12)
            for p in L[main]:
                k.lathe([(0.09, H), (0, H + 0.14)], 4, *p)
            m = (L[:-1] + L[1:]) / 2 + [0, 0, H / 2 - 0.02]
            rings(k, m, 0.0, 0.1, 4, thick=0.035)


def hangers(k, P):
    """Rods from the girder to the pins of the chains, two at each pin; the pins sit on the upper and on the lower chain in turn."""
    q = P[1:-1]
    up = chain_z(q) - np.where(np.arange(len(q)) % 2 == 0, 0, CHAIN_GAP)
    foot = road.z(q) + GIRDER_UP
    long = up > foot + 0.3
    q, up, foot = q[long], up[long], foot[long]
    for s in (-1, 1):
        y = s * CHAIN_Y
        with k.nocollide(), k.use("iron"):
            if k.lod == 0:
                for d in (-0.49, 0.49):
                    bars(k, np.column_stack([q, 0 * q + y + d, foot - 0.4]), np.column_stack([q, 0 * q + y + d, up]), 0.06, 0.085, up=(1, 0, 0))
                pins(k, np.column_stack([q, 0 * q + y, up]), 0.48)
            else:
                part = np.split(np.arange(len(q)), np.flatnonzero(np.diff(q) > 2 * PANEL) + 1)
                for i in part:
                    if len(i) > 1:
                        i = i if k.lod == 1 else np.unique(np.concatenate([i[::4], i[-1:]]))
                        veil(k, np.column_stack([q[i], 0 * i + y, foot[i]]), np.column_stack([q[i], 0 * i + y, chain_z(q[i]) - 0.4]), PANEL, "rods", cross=False)


def chains(k):
    """Two chains over each other on each side: flat links of 13 plates, straight between the pins, an eye round each pin. Broad enough to ride on."""
    for i, (a, b) in enumerate([(ENDS[0] - 1.5, TOWERS[0] - 3.45), (TOWERS[0] + 3.45, TOWERS[1] - 3.45), (TOWERS[1] + 3.45, ENDS[1] + 1.5)]):
        a0, b0 = SPANS[i]
        P = stations(a0, b0)[1:-1]
        x = np.concatenate([[a], P, [b]]) if k.lod < 2 else np.linspace(a, b, 5 + 6 * (b - a > 150))
        z = chain_z(x)
        for s in (-1, 1):
            y = s * CHAIN_Y
            for lower in (0, 1):
                keep = np.ones(len(x), bool)
                if k.lod < 2:                                       # corners only at the pins of this chain
                    keep[1:-1] = np.arange(len(P)) % 2 == lower
                q, zq = x[keep], z[keep] - lower * CHAIN_GAP
                w = CHAIN_W if k.lod < 2 else 0.95
                h = CHAIN_H if k.lod < 2 else 0.5
                with k.use("iron"):
                    bar(k, q, y, zq - h / 2, w, h, mats=["plates", "iron", "plates" if lower else "iron", "iron"], across=(0, 2))
                    if k.lod == 0:                                   # eyes
                        eyes(k, np.column_stack([q[1:-1], 0 * q[1:-1] + y, zq[1:-1] - 0.04]), 0.33, 0.27, w / 2 + 0.03)
        # lamps on the outer upper edge of the upper chain
        step, r = ((1.8, 0.08), (5.4, 0.2), (10.8, 0.3))[k.lod]
        q = np.arange(a + 1.5, b - 0.6, step)
        for s in (-1, 1):
            bulbs(k, np.column_stack([q, 0 * q + s * (CHAIN_Y + CHAIN_W / 2 - 0.02), chain_z(q) + CHAIN_H / 2 + r + 0.05]), r, "bulb")
    # lamps on the girder, a plinth with arms under each
    for a, b in SPANS:
        n = round((b - a) / 18)
        for x in a + (b - a) * (np.arange(n) + 0.5) / n:
            x = a + (round((x - a) / PANEL - 0.5) + 0.5) * PANEL
            z = float(road.z(x)) + GIRDER_UP
            free = float(chain_z(x)) - CHAIN_GAP - 0.3 - z
            for s in (-1, 1):
                with k.use("iron"):
                    h = 1.0
                    if free < 3.3 and free > -0.7:                   # no room under the chain: the lamp stands on the outer edge of the girder
                        lamp_y = s * (CHAIN_Y + 0.75)
                    else:
                        lamp_y = s * CHAIN_Y
                    if k.lod < 2:
                        with k.at(x, lamp_y, z):
                            if k.lod == 0:
                                k.box(0.95, 0.95, 0.24, bottom=True); k.box(0.7, 0.7, 0.1, z=h - 0.1, bottom=True)
                            k.frustum([(-0.33, -0.33), (0.33, -0.33), (0.33, 0.33), (-0.33, 0.33)], h - 0.34 * (k.lod == 0), 0.86, 0.24 * (k.lod == 0))
                    lantern(k, x, lamp_y, z + h, 2.0)


def abutments(k, laid):
    """Stone bodies at both ends: river wall with rustic blocks, cornice, parapets, lions. The city ends follow the mapped outline."""
    for side, x0 in ((-1, ENDS[0]), (1, ENDS[1])):
        X = lambda q: x0 + side * q                                  # q metres towards the city
        wide = 10.0
        if side > 0:
            far, plan = X(41), [(X(9.5), -8.3), (X(30), -8.6), (X(36), -13.4), (X(41), -13.4), (X(41), 13.4), (X(36), 13.4), (X(30), 8.6), (X(9.5), 8.3)]
        else:                                                        # the footways swing out in front of the square
            far, plan = BUDA_X, [(X(9.5), -8.3), (-205.5, -8.6), (-210.6, -9.3), (-219.1, -12.3), (-223.6, -14.6), (BUDA_X, -14.6), (BUDA_X, 16.4), (-225.4, 16.4), (-219.2, 12.2), (-212.8, 9.0), (-208.6, 8.3), (X(9.5), 8.3)]
        body = shapely.geometry.polygon.orient(Polygon([(X(0), -wide), (X(9.5), -wide), *plan, (X(9.5), wide), (X(0), wide)]))
        if k.lod < 2:
            openings(k, body, GAPS, road, site, "pier", "under")
        with k.use("slab"):
            drape(k, body.difference(laid), road, FOOTWAY - 0.004 if k.lod < 2 else -0.1)
        if k.lod < 2:
            with k.use("under"):                                     # rough floor under the road of the ground step
                drape(k, body, road, -BELOW - 0.02)
        c = np.asarray(body.exterior.coords)
        for i, (a, b) in enumerate(zip(c[:-1], c[1:])):
            if abs(a[0] - far) < 0.1 and abs(b[0] - far) < 0.1:
                continue
            L = math.dist(a, b)
            m = max(1, round(L / 8))
            path = [tuple(a + (b - a) * t) for t in np.linspace(0, 1, m + 1)]
            top = road.z(np.array([p[0] for p in path])) + FOOTWAY
            with k.use("pier"):
                wall_to_ground(k, path, top - 0.3, site, gaps=GAPS, lintel=0.6, foot=UNDERPASS - WATER - 0.6 if side < 0 else 1e9)
            river = abs(a[0] - X(0)) < 0.1 and abs(b[0] - X(0)) < 0.1
            with k.use("trim"):
                for j in range(m if k.lod < 2 else 0):
                    p, q = path[j], path[j + 1]
                    d = np.subtract(q, p) / math.dist(p, q)
                    o = np.array([d[1], -d[0]])
                    prof = [(0, -0.5), (0.1, -0.45), (0.3, -0.16), (0.32, 0.0), (-0.02, 0.0)]
                    rows = np.array([[(*(np.asarray(e) + o * u), t + w) for u, w in prof] for e, t in ((p, top[j]), (q, top[j + 1]))])
                    loft(k, rows[::-1], closed=False)
                    k.face(rows[0]); k.face(rows[1][::-1])
                    if not river:                                    # parapet with a coping
                        prof = [(0.02, 0.0), (0.02, 0.92), (0.1, 0.96), (0.1, 1.12), (-0.5, 1.12), (-0.5, 0.96), (-0.42, 0.92), (-0.42, 0.0)]
                        if side * (np.mean([p[0], q[0]]) - X(0)) < 9.0 and abs(p[1]) > 9:
                            continue                                 # here stands the lion
                        rows = np.array([[(*(np.asarray(e) + o * u), t + w) for u, w in prof] for e, t in ((p, top[j]), (q, top[j + 1]))])
                        loft(k, rows[::-1], closed=False)
                        k.face(rows[0]); k.face(rows[1][::-1])
        if k.lod == 0:                                               # rustic blocks on the river wall and its corners
            with k.use("rustic"):
                top = float(road.z(x0)) - 0.3
                for a, b in (((X(0), side * wide), (X(0), -side * wide)), ((X(0), -side * wide), (X(9.5), -side * wide)), ((X(9.5), side * wide), (X(0), side * wide))):
                    with k.along(a, b) as L:
                        block_rows(k, L, top - 0.6 - 5 * 1.0, 5, 1.0, 2.0, 0.18)
        for s in (-1, 1):
            with k.at(X(4.2), s * 8.55, float(road.z(X(4.2))) + FOOTWAY, yaw=90 * side):
                lion_block(k)
        # end of the girders and housing of the chains
        with k.use("trim"):
            for s in (-1, 1):
                k.box(3.4, 1.7, 1.75, X(1.7), s * CHAIN_Y, float(road.z(X(0))) - 0.1)
                k.box(3.7, 2.0, 0.2, X(1.7), s * CHAIN_Y, float(road.z(X(0))) + 1.65, bottom=True)


def build(k):
    materials(k)
    with k.at(yaw=YAW):
        laid = affinity.rotate(strips(site, 260), -YAW, origin=(0, 0))
        for t in TOWERS:
            with k.at(t, 0, float(road.z(t))):
                tower(k)
                pier(k)
                lights(k)
            if k.lod < 2:
                floor = shapely.box(t - 8.3, -12.6, t + 8.3, 12.6).difference(shapely.union_all([shapely.box(t - PL_X, s * 9.6 if s < 0 else ARCH_R, t + PL_X, -ARCH_R if s < 0 else 9.6) for s in (-1, 1)]))
                with k.use("slab"):
                    drape(k, floor.difference(laid), road, FOOTWAY - 0.004)
                with k.use("under"):
                    drape(k, floor, road, -BELOW - 0.02)
        girder(k)
        chains(k)
        abutments(k, laid)
        if k.lod < 2:                                                # strips between road, girders and footways
            for a, b in SPANS:
                for s in (-1, 1):
                    y = sorted((s * 2.0, s * 7.2))
                    with k.use("slab"):
                        drape(k, shapely.box(a, y[0], b, y[1]).difference(laid), road, FOOTWAY - 0.004)
    calm(k)


def lights(k):
    """Floodlights of the tower: from the balcony up the sides, from the road into the arch, from the cornice onto the attic."""
    for s in (-1, 1):
        for t in (-1, 1):
            k.flood(s * 7.6, t * 6.4, 1.2, 60)
            k.flood(s * 7.0, t * 2.6, 0.6, 22)
        k.flood(0, s * 14.6, 0.4, 70)
        k.flood(s * 5.6, 0, 20.9, 9)
        k.flood(s * 11.5, 0, 17.5, 45)
    k.lamp(0, 0, 9.5, 5)


def main(argv):
    if argv[:1] == ["preview"]:
        lod = int(argv[2]) if len(argv) > 2 else 0
        preview(build, argv[1], lod=lod)
        return
    coarse_light()
    export("chain_bridge", build, e=E, n=N, front=FRONT, ground=WATER, rays=(64, 40, 24), replaces=["w197110387", "w197110388"], pads=PADS, deck=[road.deck(), *[beside(road.deck(), w) for w in WALKS]],
           info={"name": "Szechenyi Chain Bridge", "local": "Széchenyi lánchíd", "year": 1849, "by": "William Tierney Clark, Adam Clark"})


if __name__ == "__main__":
    main(sys.argv[1:])
