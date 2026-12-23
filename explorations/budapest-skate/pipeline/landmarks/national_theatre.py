"""National Theatre with the pool, the ship and the ziggurat, Maria Siklos, 2000 to 2002.

Origin: middle of the building's outline; the front looks to compass 329.9 (towards the city), the Danube lies on the right (+x). z = 0 is the square before the doors (105.4 m).
Dimensions
  outline   OpenStreetMap w127065014: 49.4 x 88.4 m. The round front is a circle round (3.2, -23.5): drum 15.9 m, edge of the canopy 20.85 m (both fitted to the outline)
  pool      OpenStreetMap w469353070, deck of the ship w114250115, spiral tower w543285043 (24 m wide, 11.6 m high)
  heights   laser: main roof 25.2 to 25.8 m. Photograph 06 is taken from the top of the spiral tower (eye 13.7 m above the ground, 1110 pixels focal length, fitted to the corner column and the
            far end of the side): cornice 18.7, parapet 21.6, roof 25.5, drum 25.5, stage tower 35.2, arch 26.3 to 30.3, top of the steel roof 36.
            Photograph 02 (1680 pixels focal length from the end of the pool): canopy 15.5 to 17, side walls 18.3, tips of the wing roofs 24, free columns 20.5 with a figure of 4.5 m,
            bow 3.4 m, water -0.3 m
Guessed: left side and back (made like the right side but simpler), direction and pitch of the spiral (3.4 turns, 3.4 m for each), the parts of the old theatre's front in the pool.

    python landmarks/national_theatre.py [preview picture.png]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import preview, segmental
from landmarks import shared_g11 as g
from landmarks.shared_g11 import arch_shape, box6, layered, quad, relief, stamp

AX, CY = 3.2, -23.5                                                      # middle of the round front
RD, RG, RC, RE = 15.9, 17.3, 18.9, 20.85                                 # drum, glass, columns, edge of the canopy
F0 = 0.9                                                                 # floor of the foyer
CORN, PAR, GLASS, ROOF = 18.7, 21.6, 24.4, 25.5
X1, Y0, Y1 = 24.7, -5.0, 44.0
WATER = -0.3

POOL = [(-3.5, -131.2), (-12.3, -118.1), (-19.3, -102.8), (-24.0, -91.4), (-26.8, -79.4), (-28.9, -72.2), (-30.7, -62.4), (-31.9, -52.5), (-32.8, -45.1), (-33.5, -37.4), (-34.0, -31.3), (-30.1, -29.8),
        (-28.9, -36.8), (-25.9, -47.4), (-22.6, -55.9), (-18.1, -63.5), (-2.5, -90.0), (0.2, -96.5), (2.3, -103.6), (4.3, -95.6), (8.5, -85.8), (18.6, -71.0), (20.8, -69.1), (20.1, -72.9), (18.8, -77.3),
        (14.3, -87.7), (-0.7, -124.6)]
HULL = [(-30.1, -29.8), (-28.9, -36.8), (-25.9, -47.4), (-22.6, -55.9), (-18.1, -63.5), (-10.3, -76.8), (-5.0, -85.8), (-2.5, -90.0), (0.2, -96.5), (2.3, -103.6), (4.3, -95.6), (6.4, -90.7), (8.5, -85.8), (13.5, -78.5), (18.6, -71.0), (20.8, -69.1)]
HULL_TOP = [0.75, 0.75, 0.8, 0.85, 0.95, 1.25, 1.7, 2.05, 2.7, 3.5, 2.6, 2.1, 1.65, 1.2, 0.95, 0.8]


def materials(k):
    k.material("stone", "#b9b3a5", rough=0.85, pattern="ashlar", size=(1.5, 0.75), color2="#99937f", vary=0.07, line=0.012)
    k.material("trim", "#c0baac", rough=0.8, vary=0.06)
    k.material("glass", "#234a4c", rough=0.06, kind="window", pattern="panes", size=(1.55, 2.4), color2="#74806f", line=0.06, vary=0.05, lit=0.95)
    k.material("window", "#25403f", rough=0.08, kind="window", pattern="panes", size=(0.62, 1.7), color2="#8a8068", line=0.07, vary=0.05, lit=0.6)
    k.material("bronze", "#3f3527", rough=0.5, metal=0.5, vary=0.05)
    k.material("beige", "#8d8871", rough=0.6, metal=0.1, vary=0.04)
    k.material("canopy", "#7f8478", rough=0.35, metal=0.2, pattern="seams", size=(1.9, 5.0), color2="#5e6357", vary=0.05, line=0.05)
    k.material("wing", "#4c4d49", rough=0.55, metal=0.2, pattern="seams", size=(0.55, 9.0), color2="#353633", vary=0.05, line=0.05)
    k.material("net", "#807b65", rough=0.6, metal=0.1, pattern="lattice", size=(0.75, 1.5), line=0.11, vary=0.0)
    k.material("darkroof", "#54554f", rough=0.6, metal=0.1, pattern="seams", size=(0.6, 5.0), vary=0.06, line=0.03)
    k.material("flat", "#9c978a", rough=0.95, vary=0.06)
    k.material("visor", "#5f7a6c", rough=0.2, metal=0.2, pattern="panes", size=(1.2, 2.0), color2="#6f7a6c", line=0.05, vary=0.04)
    k.material("rail", "#7e8a7c", rough=0.4, metal=0.3, pattern="lattice", size=(0.16, 1.0), line=0.022, vary=0.0)
    k.material("steel", "#8b8d86", rough=0.45, metal=0.4, vary=0.04)
    k.material("shade", "#23201c", rough=0.9, vary=0.04)
    k.material("paving", "#aaa498", rough=0.9, pattern="paving", size=(0.9, 0.9), color2="#8c867a", vary=0.09, line=0.012)
    k.material("slate", "#5f6461", rough=0.9, pattern="paving", size=(0.7, 0.45), color2="#4d524f", vary=0.12, line=0.01)
    k.material("hull", "#767c72", rough=0.85, pattern="planks", size=(2.6, 0.32), color2="#575c54", vary=0.12, line=0.025)
    k.material("cap", "#6d3a28", rough=0.7, vary=0.10)
    k.material("rubble", "#8e7350", rough=0.95, pattern="ashlar", size=(0.32, 0.16), color2="#5b4830", vary=0.22, line=0.03)
    k.material("water", "#2c5a55", rough=0.04, metal=0.0, vary=0.03)
    k.material("zig", "#a08c63", rough=0.95, pattern="ashlar", size=(1.1, 0.4), color2="#7e6c49", vary=0.14, line=0.014)
    k.material("zigtop", "#ada184", rough=0.95, pattern="paving", size=(0.6, 0.6), color2="#8a7f64", vary=0.10, line=0.012)
    k.material("green", "#3f5230", rough=1.0, vary=0.22)
    k.material("glow", "#ffdca0", kind="light", lit=1.0)
    k.material("flame", "#ff9a40", kind="light", lit=1.0)


def polar(r, a, z=None):
    """Point at the angle a (degrees from the front, positive to the right) round the middle of the front."""
    t = math.radians(a)
    p = (AX + r * math.sin(t), CY - r * math.cos(t))
    return p if z is None else (*p, z)


def arc(r, a0, a1, n):
    return [polar(r, a) for a in np.linspace(a0, a1, n + 1)]


def band(k, r0, z0, r1, z1, a0, a1, n, mat, flip=False, dz=lambda a: 0.0):
    """Surface between two arcs; looks outwards (or upwards for r0 > r1 and z1 > z0)."""
    t = np.linspace(a0, a1, n + 1)
    lo = [polar(r0, a, z0 + dz(a)) for a in t]
    hi = [polar(r1, a, z1 + dz(a)) for a in t]
    s = np.radians(t) * max(r0, r1)
    w = math.hypot(r1 - r0, z1 - z0)
    with k.use(mat):
        g.patch(k, [hi, lo] if flip else [lo, hi], uv=[[(u, w if flip else 0) for u in s], [(u, 0 if flip else w) for u in s]])


# ---- round front -------------------------------------------------------------------------------------------------------------------------

NW = 21                                                                  # windows round the drum


def drum_bay(k, w):
    op = [(arch_shape(0, 20.0, 1.7, 22.7, n=7), "window")]
    layered(k, [(-w / 2, w / 2, 18.0, 23.4, "stone")], op, depth=0.35, glass="window", reveal="trim")
    if k.lod == 0:
        with k.use("trim"):
            relief(k, op[0][0].buffer(0.22, quad_segs=3, join_style="mitre").difference(op[0][0]).intersection(sbox(-3, 20.0, 3, 24)), 0.07)
            box6(k, -1.15, 1.15, -0.16, 0, 19.8, 20.0)


def drum(k):
    da = 360 / NW
    for i in range(NW):
        a = i * da
        p, q = polar(RD, a - da / 6), polar(RD, a + da / 6)
        if k.lod == 2:
            continue
        with k.along(p, q) as L:
            with k.at(L / 2):
                stamp(k, drum_bay, round(L, 3))
        for b0, b1 in ((a + da / 6, a + da / 2), (a + da / 2, a + 5 * da / 6)):
            with k.along(polar(RD, b0), polar(RD, b1)) as L, k.use("stone"):
                quad(k, (0, 0, 18.0), (L, 0, 18.0), (L, 0, 23.4), (0, 0, 23.4))
        if k.lod == 0:
            with k.along(polar(RD, a + da / 2 - 1.3), polar(RD, a + da / 2 + 1.3)) as L, k.use("trim"):
                box6(k, 0, L, -0.14, 0.05, 18.6, 23.2)
    n = 63 if k.lod == 0 else 21 if k.lod == 1 else 12
    if k.lod == 2:
        band(k, RD, 0, RD, 23.4, 0, 360, n, "stone")
        with k.use("window"):
            for i in range(-3, 4):
                p, q = polar(RD + 0.12, i * da - 3), polar(RD + 0.12, i * da + 3)
                quad(k, (*p, 20), (*q, 20), (*q, 22.6), (*p, 22.6))
    with k.use("trim"):
        with k.at(AX, CY):
            k.lathe([(RD, 23.0), (RD + 0.25, 23.1), (RD + 0.7, 23.5), (RD + 0.7, 23.8), (RD + 0.05, 23.95), (RD + 0.05, 25.2), (RD + 0.25, 25.25), (RD + 0.25, 25.5), (RD - 0.6, 25.5), (RD - 0.6, 24.6)]
                    if k.lod < 2 else [(RD, 23.2), (RD + 0.6, 23.6), (RD, 24), (RD, 25.5), (RD - 0.6, 25.5)], 63 if k.lod < 2 else 48, crease=30)   # the kit takes fewer sides for the coarse levels
    with k.use("flat"):
        k.flat(Polygon([polar(RD - 0.55, a) for a in np.linspace(0, 360, n + 1)[:-1]]), 24.6)
    if k.lod == 2:
        return
    for a0, a1 in ((78, 180), (180, 282)):                                 # lower storeys behind the side walls, with arched windows
        band(k, RD, -1.5, RD, 18.0, a0, a1, 14 if k.lod == 0 else 6, "stone")
        if k.lod == 0:
            for a in (96, 108, 120) if a0 < 100 else (264, 252, 240):
                for z in (1.2, 7.0, 12.6):
                    with k.along(polar(RD + 0.06, a - 3.6), polar(RD + 0.06, a + 3.6)) as L:
                        s = arch_shape(L / 2, z, 1.7, z + 3.8, n=6)
                        with k.use("window"):
                            g.flat_shape(k, s, -0.04, uv0=s.bounds[:2])
                        with k.use("trim"):
                            relief(k, s.buffer(0.22, quad_segs=3, join_style="mitre").difference(s), 0.12)


def bronze_figure(k, i):
    with k.use("bronze"), k.nocollide():
        k.statue(2.3, ("standing", "standing")[i % 2], tris=380)


def front(k):
    """Glass wall, nine columns with bronze figures, canopy, doors."""
    n = 40 if k.lod == 0 else 14 if k.lod == 1 else 8
    end = 77.0
    lift = lambda a: 1.4 * (abs(a) / 80.0) ** 2
    with k.use("stone"):                                                     # ends of the glass front
        for a in (-end, end):
            p, q = polar(RG, a), polar(RD - 0.2, a)
            quad(k, (*p, -1.0), (*q, -1.0), (*q, 19.0), (*p, 17.6), both=True)
    band(k, RG, F0, RG, 17.2, -end, end, n, "glass")
    if k.lod < 2:
        band(k, RD + 0.05, 18.9, RE, 15.75, -end - 1, end + 1, n, "canopy", flip=True, dz=lift)
        band(k, RE, 15.3, RG, 16.6, -end - 1, end + 1, n, "beige", flip=True, dz=lift)
    else:
        band(k, RE, 15.4, RD + 0.05, 18.9, -end - 1, end + 1, n, "canopy", dz=lift)
    band(k, RE, 15.2, RE, 15.8, -end - 1, end + 1, n, "beige", dz=lift)
    with k.use("beige"):                                                     # ends of the canopy
        for a in (-end - 1, end + 1):
            h = lift(a)
            quad(k, polar(RG, a, 16.6 + h), polar(RE, a, 15.2 + h), polar(RE, a, 15.78 + h), polar(RD, a, 18.88 + h), both=True)
    for i in range(-4, 5):
        a = i * 14.5
        x, y = polar(RC, a)
        with k.at(x, y, 0, yaw=a):
            with k.use("trim"):
                if k.lod == 0:
                    k.lathe([(0.72, F0), (0.72, F0 + 0.4), (0.5, F0 + 0.6), (0.44, 12.3), (0.52, 12.4), (0.52, 12.7), (0.3, 12.7)], 14)
                else:
                    k.cylinder(0.45, 12.7 - F0, 0, 0, F0, n=6 if k.lod == 1 else 4, top=False)
            if k.lod == 2:
                continue
            with k.use("beige"):
                h = 15.6 + lift(a)
                k.beam((0, 0, 12.6), (0, 0, h + 0.7), 0.35, 0.35)
                if k.lod == 0:
                    for s in (-1, 1):
                        k.beam((s * 0.2, -0.05, 12.7), (s * 1.1, -1.7, h - 0.1), 0.16, 0.3)
                    k.beam((0, 0.1, 12.9), (0, 1.5, h + 0.9), 0.16, 0.3)
            if k.lod == 0:
                with k.use("trim"):
                    box6(k, -0.35, 0.35, -0.95, -0.35, 5.9, 6.25)
                with k.at(0, -0.72, 6.25, yaw=(i * 53) % 40 - 20):
                    stamp(k, bronze_figure, i % 2)
    a0, a1 = -22.0, 22.0                                                    # white beam over the doors
    prof = [(RG, 4.8), (22.2, 4.8), (22.75, 5.2), (22.75, 5.95), (22.2, 6.35), (RG, 6.35)]
    if k.lod < 2:
        t = np.linspace(a0, a1, 13 if k.lod == 0 else 5)
        with k.use("trim"):
            for (r0, z0), (r1, z1) in zip(prof[:-1], prof[1:]):
                for a, b in zip(t[:-1], t[1:]):
                    quad(k, polar(r0, a, z0), polar(r0, b, z0), polar(r1, b, z1), polar(r1, a, z1))
            for a, s in ((a0, 1), (a1, -1)):
                v = [polar(r, a, z) for r, z in prof]
                f = [(0, i, i + 1) for i in range(1, len(v) - 1)]
                k.mesh(v, f if s > 0 else [x[::-1] for x in f])
    if k.lod == 0:
        for a in (-15.5, -5.2, 5.2, 15.5):
            with k.along(polar(RG + 0.1, a - 4.2), polar(RG + 0.1, a + 4.2)) as L:
                with k.use("shade"):
                    quad(k, (0, 0, F0), (L, 0, F0), (L, 0, 4.6), (0, 0, 4.6))
                with k.use("steel"):
                    for x in (0, L / 2, L):
                        box6(k, x - 0.06, x + 0.06, -0.12, 0, F0, 4.6)
                    box6(k, 0, L, -0.12, 0, 3.4, 3.55)
            k.lamp(*polar(20.5, a), 4.6, 12)
    with k.use("paving"):                                                    # platform before the glass, five round steps
        steps = 5
        for i in range(steps + 1):
            r, z = RC + 1.6 + i * 0.42 + 3.2, F0 - i * F0 / (steps + 1)
            zl = z - F0 / (steps + 1) if i < steps else -0.6
            if k.lod == 0 or i == 0:
                k.flat(Polygon(arc(r, -60, 60, 24) + [polar(3, 60), polar(3, -60)]), z)
                band(k, r, zl if k.lod == 0 else -0.6, r, z, -60, 60, 24, "paving")
        k.flat(Polygon(arc(RC + 1.4, -92, 92, 24)), F0 - 0.02)
        band(k, RC + 1.4, -0.8, RC + 1.4, F0 - 0.02, -92, 92, 24, "paving")


SLAB = [(17.6, -5.6), (22.4, -9.2), (26.4, 1.0), (21.6, 2.6)]                # side wall, measured from the middle of the front


def wings(k):
    """High white side walls and the dark curved roofs over them."""
    prof = np.array([(15.6, 20.3), (18.0, 19.6), (20.5, 19.1), (23.0, 19.2), (26.0, 20.4), (29.0, 22.2), (31.5, 23.4), (33.6, 23.9)])
    if k.lod:
        prof = prof[[0, 2, 4, 7]]
    for s in (-1, 1):
        P = [(AX + s * x, CY + y) for x, y in SLAB]
        with k.use("stone"):
            k.prism(Polygon(P), -1.0, 18.5)
        ys = np.array([-9.8, -3.5, 3.0]) if k.lod < 2 else np.array([-9.8, 3.0])
        rise = np.interp(ys, [-9.8, 3.0], [0.0, 1.3])
        top = [[(AX + s * u, CY + y + 0.12 * (u - 15), z + r) for u, z in prof] for y, r in zip(ys, rise)]
        low = [[(x, y, z - 0.45) for x, y, z in row] for row in top]
        S = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
        uv = [[(y, w) for w in S] for y in ys]
        with k.use("wing"):
            g.patch(k, top, uv=uv, flip=s < 0)
            g.patch(k, low, uv=uv, flip=s > 0)
        with k.use("beige"):
            e = top[0]
            for a, b in zip(e[:-1], e[1:]):
                q = [(a[0], a[1], a[2] - 0.45), (b[0], b[1], b[2] - 0.45), b, a]
                quad(k, *(q if s > 0 else q[::-1]))
            for c, turn in ((-1, 1), (0, -1)):
                a, b = top[0][c], top[-1][c]
                q = [(a[0], a[1], a[2] - 0.45), (b[0], b[1], b[2] - 0.45), b, a]
                quad(k, *(q if s * turn > 0 else q[::-1]))
            for a, b in zip(top[-1][:-1], top[-1][1:]):
                q = [(b[0], b[1], b[2] - 0.45), (a[0], a[1], a[2] - 0.45), a, b]
                quad(k, *(q if s > 0 else q[::-1]))
        if k.lod == 0:
            with k.use("steel"):
                for y in (-6.0, 0.0):
                    k.beam((AX + s * 23.6, CY + y, 18.3), (AX + s * 28.6, CY + y, 21.4), 0.18, 0.3)
        x, y = AX + s * 35.5, CY - 0.5                                        # free column with a figure
        with k.at(x, y, -1.0):
            with k.use("trim"):
                k.lathe([(1.15, 0), (1.15, 1.6), (0.95, 1.9), (0.78, 2.2), (0.66, 20.6), (0.95, 21.0), (0.95, 21.4), (0, 21.4)], 16 if k.lod == 0 else 6, crease=35)
                with k.at(0, 0, 21.4, yaw=-s * 30):
                    if k.lod == 0:
                        with k.nocollide():
                            k.statue(4.4, "standing", tris=700)
                    else:
                        k.lathe([(0.7, 0), (0.75, 2.2), (0.35, 3.7), (0, 4.4)], 5)


# ---- roofs ---------------------------------------------------------------------------------------------------------------------------------

RIDGE = np.array([(-39.2, 25.2), (-36.5, 27.0), (-32.0, 29.5), (-26.0, 31.9), (-18.0, 34.2), (-9.0, 35.7), (0.0, 36.2), (8.0, 35.7), (15.0, 34.3), (21.0, 32.3)])


def steel_roof(k):
    """The open steel roof that rises from the drum over the stage tower: three beams and a net of bars."""
    R = RIDGE if k.lod == 0 else RIDGE[[0, 2, 4, 6, 9]]
    half = np.interp(R[:, 0], [-39, -30, 0, 21], [10.8, 13.2, 13.2, 12.4])
    rows = [[(AX + u * h, y, z + 0.7 * (1 - abs(u))) for u in (-1, 0, 1)] for (y, z), h in zip(R, half)]
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(R, axis=0).T))])
    uv = [[(w, v) for w in (-13.2, 0, 13.2)] for v in s]
    with k.use("net"):
        with k.nocollide():
            g.patch(k, rows, uv=uv, smooth=False)
            g.patch(k, [[(x, y, z - 0.02) for x, y, z in r] for r in rows], uv=uv, smooth=False, flip=True)
    with k.use("beige"):
        for c in (0, 1, 2) if k.lod < 2 else (0, 2):
            line = [r[c] for r in rows]
            w, h = (0.9, 1.5) if c != 1 else (0.5, 1.0)
            for i, (a, b) in enumerate(zip(line[:-1], line[1:])):
                k.beam((a[0], a[1], a[2] - 0.35), (b[0], b[1], b[2] - 0.35), w, h, caps=i in (0, len(line) - 2))
        if k.lod == 0:
            for r in rows:
                for a, b in zip(r[:-1], r[1:]):
                    k.beam((a[0], a[1], a[2] - 0.5), (b[0], b[1], b[2] - 0.5), 0.22, 0.7, caps=False)
            for c in (0, 2):
                k.beam(rows[0][c], (rows[0][c][0], rows[0][c][1] - 0.8, 24.6), 0.9, 1.2)


def upper(k):
    """Stage tower, arched roof behind it."""
    with k.use("stone"):
        k.prism(sbox(-7.8, -10.0, 14.2, 12.0), 20.0, 33.6 if k.lod else 33.8, top=False)
    with k.use("flat"):
        k.flat(sbox(-7.8, -10.0, 14.2, 12.0), 33.6)
    if k.lod == 0:
        with k.along((-7.8, -10.0), (14.2, -10.0)) as L, k.use("window"):
            quad(k, (1.5, -0.05, 26.5), (L - 1.5, -0.05, 26.5), (L - 1.5, -0.05, 31.5), (1.5, -0.05, 31.5))
    n = 14 if k.lod == 0 else 6
    y = np.linspace(0.0, 30.0, n + 1)
    z = 26.0 + 4.3 * (1 - ((y - 15.0) / 15.0) ** 2) ** 0.8
    x0, x1, o = -16.0, 20.0, 0.6 if k.lod == 0 else 0.02
    with k.use("darkroof"):
        g.patch(k, [[(x1 + o, a, b) for a, b in zip(y, z)], [(x0 - o, a, b) for a, b in zip(y, z)]])
    for x, s in ((x1, 1), (x0, -1)):
        with k.at(x, 15.0, 0, yaw=90 * s):
            shape = Polygon([(-15, 24.5), (15, 24.5)] + [((a - 15) * 1.0, b - 0.02) for a, b in zip(y[::-1], z[::-1])])
            w = Polygon([(-5.0, 26.0), (5.0, 26.0)] + [(5.0 * math.cos(t), 26.0 + 1.7 * math.sin(t)) for t in np.linspace(0.05, math.pi - 0.05, 9)])
            layered(k, [(shape, "stone")], [(w, "window")] if k.lod < 2 else [], depth=0.3, glass="window", reveal="trim")
            if k.lod == 0:
                with k.use("darkroof"):
                    line = [((a - 15) * 1.0, b) for a, b in zip(y, z)]
                    for (a, b), (c, d) in zip(line[:-1], line[1:]):
                        k.beam((a, -0.35, b), (c, -0.35, d), 0.7, 0.28, caps=False)


# ---- main block ----------------------------------------------------------------------------------------------------------------------------

GROUPS = (3, -1, 2, -2, 3)                                                    # arcades of 3, 2 and 3 openings with single windows between them


def tall(x, z, h, w=1.15):
    return sbox(x - w / 2, z, x + w / 2, z + h)


def arcade(k, n, p):
    """n openings under round arches on corbels, with a glass balcony; x = 0 in the middle."""
    W = n * p
    rng = [(-W / 2 + (i + 0.5) * p) for i in range(n)]
    niche = [arch_shape(x, 12.7, p - 0.75, 18.0, n=8) for x in rng]
    win = [tall(x, 12.8, 4.6) for x in rng]
    low = [tall(x, 6.9, 4.9) for x in rng]
    layered(k, [(-W / 2, W / 2, 5.4, CORN, "stone")], [(s, "hole") for s in niche] + [(s, "window") for s in low], depth=0.3, glass="window", reveal="trim")
    if k.lod == 0:
        for s, w in zip(niche, win):
            with k.use("trim"):
                g.edge(k, s, 0, 0.7); g.edge(k, w, 0.7, 0.82)
            with k.use("stone"):
                g.flat_shape(k, s.difference(w), 0.7)
            with k.use("window"):
                g.flat_shape(k, w, 0.82, uv0=w.bounds[:2])
            with k.use("trim"):
                relief(k, s.buffer(0.18, quad_segs=5, join_style="mitre").difference(s).intersection(sbox(-20, 16.2, 20, 19)), 0.12)
        with k.use("trim"):
            for i in range(n + 1):                                             # corbels where the arches come down
                x = -W / 2 + i * p
                if i in (0, n):
                    x += 0.2 if i == 0 else -0.2
                k.sphere(0.42, x, -0.12, 15.5, n=7, squash=1.5)
                box6(k, x - 0.37, x + 0.37, -0.3, 0.0, 15.95, 16.35)
        with k.use("trim"):
            box6(k, -W / 2 - 0.2, W / 2 + 0.2, -1.1, 0.0, 12.15, 12.45)
        g.rail(k, [(-W / 2 - 0.1, 0), (-W / 2 - 0.1, -1.0), (W / 2 + 0.1, -1.0), (W / 2 + 0.1, 0)], 12.45, 1.05, lace="rail", top="steel", post=1.6, w=0.05)
        with k.use("beige"):
            for s in low:
                x0, z0, x1, z1 = s.bounds
                box6(k, x0, x1, 0.1, 0.3, z0 + 2.2, z0 + 2.9)
    else:
        with k.use("window"):
            for w in win:
                g.flat_shape(k, w, -0.05, uv0=w.bounds[:2])


def single(k, p, kind):
    """Bay between two arcades: small window above, round-headed one or a second small one below it."""
    low = tall(0, 6.9, 4.9)
    ops = [low, tall(0, 15.6, 2.0), segmental(0, 12.7, 1.9, 2.2, 0.8, n=5)[0] if kind == -1 else arch_shape(0, 12.7, 2.1, 15.0, n=8)]
    layered(k, [(-p / 2, p / 2, 5.4, CORN, "stone")], [(s, "window") for s in ops], depth=0.3, glass="window", reveal="trim")


def flank(k, L, rich):
    """Side of the main block; frame of the facade, L long."""
    n = sum(abs(v) if v > 0 else 1 for v in GROUPS)
    p = L / n
    layered(k, [(0, L, -1.5, 5.4, "stone")], [(segmental(L - 3.2, 0.9, 1.4, 2.9, 0.3, n=4)[0], "window")] + [(sbox(x - 0.8, 1.4, x + 0.8, 2.6), "window") for x in np.arange(4.0, L - 8, 7.9)], depth=0.3, glass="window", reveal="trim")
    x = 0.0
    for v in GROUPS:
        w = p * (v if v > 0 else 1)
        with k.at(x + w / 2):
            if k.lod == 2:
                pass
            elif v > 0 and rich:
                stamp(k, arcade, v, round(p, 3))
            elif v > 0:
                for i in range(v):
                    with k.at((i - (v - 1) / 2) * p):
                        stamp(k, single, round(p, 3), -1)
            else:
                stamp(k, single, round(p, 3), v)
        x += w
    if k.lod == 2:
        with k.use("stone"):
            quad(k, (0, 0, 5.4), (L, 0, 5.4), (L, 0, CORN), (0, 0, CORN))
        with k.use("window"):
            for i in range(n):
                c = (i + 0.5) * p
                quad(k, (c - 0.6, -0.08, 6.9), (c + 0.6, -0.08, 6.9), (c + 0.6, -0.08, 17.4), (c - 0.6, -0.08, 17.4))
    crown(k, L, n)


def crown(k, L, n):
    """Flat dark cornice, parapet storey with small square windows under slanting hoods."""
    with k.use("darkroof"):
        box6(k, 0, L, -1.2, 0.3, CORN, CORN + 0.22)
    ops = [(sbox((i + 0.5) * L / n - 0.55, 19.5, (i + 0.5) * L / n + 0.55, 20.9), "window") for i in range(n)] if k.lod < 2 else []
    with k.at(0, 0.3):
        layered(k, [(0, L, CORN + 0.2, PAR, "stone")], ops, depth=0.25, glass="window", reveal="trim")
        with k.use("trim"):
            box6(k, 0, L, -0.1, 0.4, PAR, PAR + 0.18)
            if k.lod == 0:
                for i in range(n):
                    a = (i + 0.5) * L / n + 0.75
                    b = a + L / n - 1.5
                    if b < L:
                        quad(k, (a, 0, 19.4), (b, 0, 19.4), (b, -0.55, 20.9), (a, -0.55, 20.9)); quad(k, (a, -0.55, 20.9), (b, -0.55, 20.9), (b, 0, 21.2), (a, 0, 21.2))


def corner(k):
    """Glazed corner towards the ziggurat: three slabs, set back glass, one round column, four round steps. The corner lies at (X1, Y1)."""
    cx, cy = 17.0, 36.4
    with k.use("glass"):
        pts = [(X1 - 1.6, cy), (X1 - 1.6, Y1 - 4.2), (X1 - 2.1, Y1 - 2.6), (X1 - 3.2, Y1 - 1.9), (X1 - 4.6, Y1 - 1.6), (cx, Y1 - 1.6)]
        if k.lod == 2:
            pts = [pts[0], (X1 - 1.6, Y1 - 1.6), pts[-1]]
        s = 0.0
        for p, q in zip(pts[:-1], pts[1:]):
            with k.along(p, q) as L:
                quad(k, (0, 0, -0.5), (L, 0, -0.5), (L, 0, CORN), (0, 0, CORN), uv=[(s, 0), (s + L, 0), (s + L, CORN), (s, CORN)])
                s += L
    P = [(cx, cy), (X1, cy), (X1, Y1 - 1.6), (X1 - 0.5, Y1 - 0.5), (X1 - 1.6, Y1), (cx, Y1)]
    for z, h in ((5.0, 1.0), (11.9, 0.9), (CORN - 0.6, 0.85)):
        with k.use("trim"):
            k.prism(Polygon(P), z, z + h, bottom=k.lod < 2)
        if k.lod == 0 and z < 15:
            g.rail(k, [(X1 - 0.12, cy), (X1 - 0.12, Y1 - 1.6), (X1 - 1.6, Y1 - 0.12), (cx, Y1 - 0.12)], z + h, 1.0, lace="rail", top="steel", post=2.0, w=0.05)
    with k.use("trim"):
        k.cylinder(0.52, 19.3, X1 - 0.3, Y1 - 0.3, -0.5, n=16 if k.lod == 0 else 6)
    with k.use("stone"):
        for p, q in (((X1, cy), (cx, cy)), ((cx, Y1), (cx, cy))):               # cheeks beside the glass
            quad(k, (*p, -1), (*q, -1), (*q, CORN), (*p, CORN)); quad(k, (*q, -1), (*p, -1), (*p, CORN), (*q, CORN))
    if k.lod < 2:
        with k.use("paving"):
            for i in range(4):
                r, z = 7.0 + i * 0.45, 0.62 - i * 0.16
                t = np.radians(np.linspace(-75, 165, 25 if k.lod == 0 else 9))
                C = np.array([X1 - 2.5, Y1 - 2.5])
                ring = np.column_stack([C[0] + r * np.cos(t), C[1] + r * np.sin(t)])
                k.prism(Polygon(ring), -1.0, z)
        if k.lod == 0:
            with k.use("shade"):
                with k.along((X1 - 1.55, Y1 - 7.0), (X1 - 1.55, Y1 - 4.4)) as L:
                    quad(k, (0, -0.03, 0.6), (L, -0.03, 0.6), (L, -0.03, 3.4), (0, -0.03, 3.4))
            k.lamp(X1 + 0.5, Y1 - 5, 4.4, 14)


def main_block(k):
    cy = 36.4
    with k.along((X1, Y0), (X1, cy)) as L:
        flank(k, L, True)
    with k.along((17.0, Y1), (-24.7, Y1)) as L:
        flank(k, L, True)
    with k.along((-24.7, Y1), (-24.7, Y0)) as L:
        flank(k, L, False)
    with k.along((-24.7, Y0), (X1, Y0)) as L:
        with k.use("stone"):
            quad(k, (0, 0, -1.5), (L, 0, -1.5), (L, 0, PAR + 0.18), (0, 0, PAR + 0.18), both=True)
    with k.along((X1, cy), (X1, Y1)) as L:
        with k.at(0, 0.3), k.use("stone"):
            quad(k, (0, 0, CORN), (L, 0, CORN), (L, 0, PAR), (0, 0, PAR))
    with k.along((X1, Y1), (17.0, Y1)) as L:
        with k.at(0, 0.3), k.use("stone"):
            quad(k, (0, 0, CORN), (L, 0, CORN), (L, 0, PAR), (0, 0, PAR))
    with k.use("flat"):
        k.flat(sbox(-24.4, Y0, X1 - 0.3, Y1 - 0.3), PAR)
    corner(k)
    d = 2.6                                                                     # glazed storey, set back, with a wide roof
    q = [(-24.7 + d, Y0 + 1), (X1 - d, Y0 + 1), (X1 - d, Y1 - d), (-24.7 + d, Y1 - d)]
    with k.use("glass"):
        k.prism(Polygon(q), PAR, GLASS, top=False)
    with k.use("trim"):
        r = Polygon([(-24.2, Y0 + 0.4), (X1 - 0.5, Y0 + 0.4), (X1 - 0.5, Y1 - 3.4), (X1 - 1.4, Y1 - 1.5), (X1 - 3.4, Y1 - 0.5), (-24.2, Y1 - 0.5)])
        k.prism(r, GLASS, ROOF, top=False, bottom=True)
    with k.use("flat"):
        k.flat(r, ROOF - 0.05)
    if k.lod == 0:
        with k.use("visor"):
            for a, b in (((X1 - 0.5, Y0 + 0.4), (X1 - 0.5, Y1 - 3.4)), ((X1 - 3.4, Y1 - 0.5), (-24.2, Y1 - 0.5))):
                with k.along(a, b) as L:
                    quad(k, (0, -1.6, GLASS - 0.5), (L, -1.6, GLASS - 0.5), (L, 0, GLASS + 0.3), (0, 0, GLASS + 0.3), both=True)
        with k.use("steel"):
            k.tube([(X1 - 0.8, Y0 + 1, ROOF + 0.75), (X1 - 0.8, Y1 - 3.5, ROOF + 0.75), (X1 - 3.5, Y1 - 0.8, ROOF + 0.75), (-24, Y1 - 0.8, ROOF + 0.75)], 0.04, 5)


def links(k):
    """Glass parts between the round front and the main block, with round columns at their corners."""
    for x0, x1, y0 in ((13.0, 20.6, -13.5), (-13.0, -6.0, -13.5)):
        a, b = sorted((x0, x1))
        with k.use("glass"):
            for p, q in (((a, y0), (b, y0)), ((b, y0), (b, Y0)), ((a, Y0), (a, y0))):
                with k.along(p, q) as L:
                    quad(k, (0, 0, -1.0), (L, 0, -1.0), (L, 0, 17.0), (0, 0, 17.0))
        with k.use("trim"):
            box6(k, a - 0.3, b + 0.3, y0 - 0.3, Y0, 17.0, 18.0)
            for z in (4.9, 9.0, 13.0) if k.lod == 0 else ():
                box6(k, a - 0.25, b + 0.25, y0 - 0.25, Y0, z, z + 0.5)
            if k.lod < 2:
                k.cylinder(0.5, 19.0, b + 0.2 if x0 > 0 else a - 0.2, y0 - 0.3, -1.0, n=12 if k.lod == 0 else 5)


# ---- pool and ship -------------------------------------------------------------------------------------------------------------------------

def offset(P, d):
    """Open line moved to its right side by d with mitred corners."""
    P = np.asarray(P, float)
    t = np.diff(P, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    n = np.column_stack([t[:, 1], -t[:, 0]])
    a, b = np.vstack([n[:1], n]), np.vstack([n, n[-1:]])
    m = a + b
    return P + m / np.maximum(1 + (a * b).sum(1), 0.35)[:, None] * d


def ship(k):
    """Hull of stone planks round the square, its rail a clean line to grind, the point with a raised deck and a mast."""
    H = np.array(HULL)
    z = np.array(HULL_TOP)
    if k.lod == 2:
        i = [0, 4, 7, 9, 11, 14, 15]
        H, z = H[i], z[i]
    inn = offset(H, -0.55)                                                       # to the left: into the square
    flare = offset(H, 0.35)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))])
    lo, hi = np.column_stack([H, np.full(len(H), -1.4)]), np.column_stack([flare, z])
    row = lambda P: [tuple(p) for p in P]
    with k.use("hull"):
        g.patch(k, [row(lo), row(hi)], uv=[[(u, 0) for u in s], [(u, a + 1.4) for u, a in zip(s, z)]], smooth=False)
        top_in = np.column_stack([inn, z])
        low_in = np.column_stack([inn, np.full(len(H), -0.4)])
        g.patch(k, [row(low_in), row(top_in)], uv=[[(u, 0) for u in s], [(u, a + 0.4) for u, a in zip(s, z)]], smooth=False, flip=True)
    with k.use("cap"):
        if k.lod < 2:
            a, b = offset(H, 0.5), offset(H, -0.7)
            for p, q, zp, zq, u, w in zip(a[:-1], a[1:], z[:-1], z[1:], b[:-1], b[1:]):
                T = 0.16
                quad(k, (*p, zp + T), (*q, zq + T), (*w, zq + T), (*u, zp + T)); quad(k, (*p, zp), (*q, zq), (*q, zq + T), (*p, zp + T)); quad(k, (*w, zq), (*u, zp), (*u, zp + T), (*w, zq + T))
                quad(k, (*u, zp), (*w, zq), (*q, zq), (*p, zp))
        else:
            g.patch(k, [row(hi), row(top_in)], smooth=False)
    deck = Polygon([tuple(p) for p in inn] + [(20.8, -40.0), (-28.0, -30.0)])
    with k.use("paving"):
        k.flat(deck.buffer(0), 0.0)
    tip = 9 if k.lod < 2 else 3
    left, right = LineString(inn[:tip + 1]), LineString(inn[tip:][::-1])
    def across(y):
        e = LineString([(-40, y), (40, y)])
        return left.intersection(e).x, right.intersection(e).x
    if k.lod == 2:
        return
    ya, n = -83.0, 8                                                               # stairs across the ship, then the raised deck
    zt = 1.2
    with k.use("trim"):
        for i in range(n):
            y0, y1 = ya - (i + 1) * 0.42, ya - i * 0.42
            a, b = across((y0 + y1) / 2)
            box6(k, a, b, y0 if i < n - 1 else y0 - 0.4, y1, -0.3, zt * (i + 1) / n, bottom=False)
    y = ya - n * 0.42 - 0.3
    a, b = across(y)
    tipxy = tuple(inn[tip])
    with k.use("paving"):
        k.flat(Polygon([(a, y), *[tuple(p) for p in inn if p[1] < y - 0.3 and p[0] < tipxy[0]], tipxy, *[tuple(p) for p in inn[tip + 1:] if p[1] < y - 0.3], (b, y)]).buffer(0), zt)
    with k.use("cap"), k.nocollide():
        k.beam((2.3, -102.6, 2.6), (2.3, -105.0, 5.4), 0.34, 0.34); k.box(1.0, 1.0, 0.3, 2.3, -102.9, 3.5)
    if k.lod == 0:
        with k.use("trim"):                                                         # triangle of stone before the bow, photograph 03: two clean ledges
            T = Polygon([(2.3, -78.6), (6.6, -73.6), (5.5, -73.6), (2.3, -77.3), (-0.9, -73.6), (-2.0, -73.6)])
            k.prism(T, -0.2, 0.9)
        with k.use("slate"):                                                        # rings of dark stones in the paving
            for r, m in ((3.4, 12), (5.2, 16), (7.0, 22), (8.8, 28)):
                for j in range(m):
                    t = 2 * math.pi * j / m
                    with k.at(2.3 + r * math.cos(t), -62.0 + r * math.sin(t), 0.006, yaw=math.degrees(t)):
                        k.flat(sbox(-0.28, -0.45, 0.28, 0.45), 0.0)
        for x, y in ((-6, -79), (10, -79), (-12, -68), (15, -68)):
            k.lamp(x, y, 1.0, 5)


def pool(k):
    P = Polygon(POOL)
    with k.use("water"):
        k.flat(P, WATER)
    rim = [(20.8, -69.1), (20.1, -72.9), (18.8, -77.3), (14.3, -87.7), (-0.7, -124.6), (-3.5, -131.2), (-12.3, -118.1), (-19.3, -102.8), (-24.0, -91.4), (-26.8, -79.4), (-28.9, -72.2), (-30.7, -62.4),
           (-31.9, -52.5), (-32.8, -45.1), (-33.5, -37.4), (-34.0, -31.3), (-30.1, -29.8)]
    L = rim[::-1]                                                                   # the land lies on the left of rim: turn it so that it lies on the right
    out = offset(L, 0.5)
    z = np.full(len(L), WATER + 0.06)
    if k.lod == 2:
        return
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(L), axis=0), axis=1))])
    A, B = np.column_stack([L, z]), np.column_stack([out, z])
    lowB, lowA = np.column_stack([out, z - 1.9]), np.column_stack([L, z - 1.0])
    row = lambda Q: [tuple(p) for p in Q]
    with k.use("trim"):
        g.patch(k, [row(B), row(A)], smooth=False)
    with k.use("rubble"):
        g.patch(k, [row(lowB), row(B)], uv=[[(u, 0) for u in s], [(u, 1.9) for u in s]], smooth=False)
    with k.use("trim"):                                                             # white stones of the old theatre's front that rise from the water
        with k.at(-17.5, -84.0, WATER, yaw=62):
            v = [(-8, -1.6, -0.8), (8, -1.6, -0.8), (8, 1.6, -0.8), (-8, 1.6, -0.8), (-8, -1.6, 1.5), (8, -1.6, 0.25), (8, 1.6, 0.05), (-8, 1.6, 1.1)]
            k.mesh(v, [[0, 1, 5], [0, 5, 4], [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7], [4, 5, 6], [4, 6, 7]])
        with k.at(-21.5, -73.0, WATER, yaw=70):
            k.box(4.0, 1.2, 1.1, 0, 0, -0.7)
    if k.lod == 0:
        with k.use("bronze"):
            k.cylinder(0.45, 0.5, -13.0, -92.0, WATER - 0.2, n=10)
        with k.use("flame"), k.nocollide():
            k.cone(0.26, 0.9, -13.0, -92.0, WATER + 0.3, n=7)
        k.lamp(-13.0, -92.0, WATER + 1.0, 14)
        for x, y in ((-12, -84), (-6, -95), (8, -96), (14, -83)):
            k.lamp(x, y, WATER + 0.25, 8)


def planters(k):
    """White low walls with clipped trees on both sides of the square."""
    if k.lod == 2:
        return
    for s in (-1, 1):
        a0, a1 = sorted((s * 40, s * 78))
        ro, ri = 26.6, 22.8
        t = 8 if k.lod == 0 else 3
        P = Polygon(arc(ro, a0, a1, t) + arc(ri, a1, a0, t))
        with k.use("trim"):
            k.prism(shapely.geometry.polygon.orient(P), -1.0, 0.85)
        with k.use("green"), k.nocollide():
            Q = shapely.geometry.polygon.orient(P.buffer(-0.4, join_style="mitre"))
            k.flat(Q, 0.95)
            if k.lod == 0:
                for a in np.linspace(a0 + 5, a1 - 5, 5):
                    x, y = polar(24.7, a)
                    k.sphere(1.45, x, y, 2.55, n=9, squash=0.85)


# ---- spiral tower --------------------------------------------------------------------------------------------------------------------------

ZX, ZY, ZG = 69.7, 58.5, 0.7
ZR, ZW, ZTURN, ZH = 12.0, 2.35, 3.4, 11.6                                            # radius, width of the way, turns, height


def ziggurat(k):
    """Spiral way of yellow stone, 2.35 m wide with a parapet, that can be ridden up and down in one line."""
    n = 32 if k.lod == 0 else 14 if k.lod == 1 else 8
    m = round(ZTURN * n)
    step = 2 * math.pi / n
    a = np.arange(m + 1) * step + math.radians(200)
    turn = np.arange(m + 1) / n
    ro = ZR - ZW * turn
    ri = np.maximum(ro - ZW, 0.0)
    z = np.minimum(ZH * turn / ZTURN, ZH)
    T = 0.36 if k.lod < 2 else 0.0
    c, s = np.cos(a), np.sin(a)
    at_ = lambda r, zz: np.column_stack([r * c, r * s, np.broadcast_to(zz, len(a))])
    row = lambda P: [tuple(p) for p in P]
    L = np.concatenate([[0], np.cumsum(np.hypot(np.diff(ro * c), np.diff(ro * s)))])
    with k.at(ZX, ZY, ZG):
        base = np.concatenate([np.full(n, -1.5), z[:m + 1 - n]])                     # the outer wall stands on the way one turn below
        hp = z + (0.95 if k.lod < 2 else 0.6)
        with k.use("zig"):
            g.patch(k, [row(at_(ro, base)), row(at_(ro, hp))], uv=[[(u, b) for u, b in zip(L, base)], [(u, h) for u, h in zip(L, hp)]], smooth=False)
        if k.lod == 2:
            with k.use("zigtop"):
                g.patch(k, [row(at_(ro, hp)), row(at_(ri, z))], smooth=False)
                k.flat(Polygon(at_(ri, ZH)[-n - 1:-1, :2]), ZH)
            i = np.arange(m - n, m + 1)
            with k.use("zig"):
                g.patch(k, [[(ri[j] * c[j], ri[j] * s[j], z[j]) for j in i], [(ri[j] * c[j], ri[j] * s[j], ZH) for j in i]], smooth=False)
            return
        with k.use("zig"):
            g.patch(k, [row(at_(ro - T, z)), row(at_(ro - T, hp))], uv=[[(u, 0) for u in L], [(u, 0.95) for u in L]], smooth=False, flip=True)
        with k.use("zigtop"):
            g.patch(k, [row(at_(ro, hp)), row(at_(ro - T, hp))], uv=[[(u, 0) for u in L], [(u, T) for u in L]], smooth=False)
            g.patch(k, [row(at_(ro - T, z)), row(at_(ri, z))], uv=[[(u, 0) for u in L], [(u, ZW) for u in L]], smooth=False)
            e = at_(ri, ZH)[-n - 1:]
            k.flat(Polygon(e[:-1, :2]), ZH)
        with k.use("zig"):                                                           # wall between the last turn of the way and the platform
            i = np.arange(m - n, m + 1)
            lo = [(ri[j] * c[j], ri[j] * s[j], z[j]) for j in i]
            hi = [(ri[j] * c[j], ri[j] * s[j], ZH) for j in i]
            g.patch(k, [lo, hi], smooth=False)
        if k.lod == 0:
            for t in range(0, m, 11):
                k.flood(ro[t] * 0.98 * c[t], ro[t] * 0.98 * s[t], z[t] + 0.4, 8)


def build(k):
    materials(k)
    drum(k); front(k); wings(k); steel_roof(k); upper(k); main_block(k); links(k)
    pool(k); ship(k); planters(k); ziggurat(k)
    for a in (-60, -40, -20, 20, 40, 60):
        k.flood(*polar(24.0, a), 1.0, 30)
    for y in (0, 12, 24, 36):
        k.flood(X1 + 6, y, 0.8, 24)
    for x in (-15, 0, 12):
        k.flood(x, Y1 + 6, 0.6, 20)


def main():
    e, n, f, ground = g.ground_of("national_theatre")
    H = [tuple(p) for p in offset(HULL, 0.0)]
    cut = [tuple(p) for p in POOL]
    square = H + [(24.0, -50.0), (30.0, -28.0), (26.0, -16.0), (-20.0, -16.0), (-28.0, -28.0)]
    zig = [(ZX + 13.5 * math.cos(t), ZY + 13.5 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)[:-1]]
    corner_ = [(X1 - 2.5 + 8.6 * math.cos(t), Y1 - 2.5 + 8.6 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 21)[:-1]]
    g.export("national_theatre", build, e=e, n=n, front=f, ground=ground, replaces=["w127065014", "w543285043"], solid_level=0, rays=(64, 32, 24), cut=[cut],
             pads=[(square, -0.02), (zig, ZG - 0.02), (corner_, 0.0)], info={"name": "National Theatre", "year": 2002, "architect": "Maria Siklos"})


if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2])
    else:
        main()
