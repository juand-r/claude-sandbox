"""Reformed church on Szilagyi Dezso ter (1893-1896, by Samu Pecz): five arms round a ten-sided drum (four apses and a nave to the river), glazed tiles, slim brick tower at the north-east corner.

Frame: -y looks to the river (compass 88.3), +x north. z = 0 is the ground before the front, 102.9 m above the sea (docs/landmarks.json: 102.8; levelled around the church).
Looked up: tower 62 m (Wikipedia), plan 27.4 x 35.5 m and place of the tower (OpenStreetMap).
Measured in photographs 01, 04, 07 and 10 together (one bundle of the four cameras; the weather vane, which was not used, comes out at 62.2 m): arms at 72 degrees, 9.7 m from the
middle to the centre of an apse, eaves of the arms 13.1, their ridges 20, drum 16.5 to 23.8, tiles of the tent roof up to 35.0, its iron tip 41.7, gable of the nave 21.0;
tower: set-back 15.4, belfry 26.9 to 32.2, brick spire up to 53.1, stone tip 58.4. The outline of the map draws the arms 1 to 2 m off; the model takes 9.2 m to stay inside it.
Guessed: north and west sides (same parts as the south side), the inside of the porch.

    python landmarks/szilagyi_church.py [preview out.png [S01 S04 S07 S10 S03]]
"""
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from kit.kit import export, preview  # noqa: E402
from shared_4 import buttress, circle, finial, foil, gable_coping, gothic_window, lancet, light_weight, on_plane, pierced, plane_frame, relief, ridge_roll, rim, sheet, sloped, string  # noqa: E402

E, N, FRONT, GROUND = -93.79, 657.05, 88.3, 102.9
O = (-0.4, 4.0)                                      # middle of the drum
D, RA = 9.2, 4.25                                    # middle of the drum to the centre of an apse; radius of the apses and half width of the arms
INNER = RA / math.tan(math.radians(36))              # where the walls of two neighbouring arms meet, along the axis of an arm
RD = 6.9                                             # drum, to its corners
EAVES, RIDGE, OVER = 13.1, 20.0, 0.45
FOOT, DRUM = 16.5, 23.8
NAVE = 18.6                                          # middle to the front of the nave
APSES = (-18, 54, 126, 198)                          # directions of the arms; the nave looks to -90
T, R8 = (9.45, -13.9), 3.1                           # tower
box = shapely.box
SIN18, COS18 = math.sin(math.pi / 10), math.cos(math.pi / 10)


def materials(k):
    k.material("wall", "#b0705a", pattern="brick", size=(0.29, 0.085), color2="#c9a793", line=0.012, vary=0.20)
    k.material("tower", "#a86c57", pattern="brick", size=(0.29, 0.085), color2="#c2a08c", line=0.012, vary=0.26)
    k.material("arch", "#a35a44", pattern="brick", size=(0.1, 0.3), color2="#c39a86", line=0.012, vary=0.12)
    k.material("frieze", "#8f5341", pattern="diamond", size=(0.36, 0.62), color2="#b27a63", color3="#c08d76", line=0.05)
    k.material("trim", "#e4ddcc", vary=0.08)
    k.material("plinth", "#cfc8b8", pattern="ashlar", size=(1.2, 0.45), color2="#9a9284", line=0.012, vary=0.14)
    k.material("glass", "#262c30", rough=0.15, kind="window", pattern="panes", size=(0.45, 0.6), color2="#17191a", line=0.035, lit=0.25)
    k.material("inside", "#cfc7b6", vary=0.1)
    k.material("dark", "#2c2522", vary=0.1)
    k.material("louvre", "#3a2f29", pattern="bands", size=(1.0, 0.24), color2="#14100e", line=0.09)
    k.material("door", "#b3772f", rough=0.5, pattern="planks", size=(0.16, 2.4), color2="#6b431b", line=0.012)
    k.material("roof", "#a64c28", rough=0.32, pattern="tiles", size=(0.22, 0.19), color2="#7c2f1c", vary=0.26)
    k.material("tile_gold", "#e3a52b", rough=0.3, vary=0.08)
    k.material("tile_green", "#3f7d55", rough=0.3, vary=0.08)
    k.material("copper", "#8aa898", rough=0.6, metal=0.2, pattern="seams", size=(0.45, 1.6), vary=0.1)
    k.material("iron", "#34383a", rough=0.5, metal=0.7)
    k.material("step", "#c4beb0", pattern="ashlar", size=(1.3, 0.5), color2="#96907f", line=0.010, vary=0.10)


# ---- roofs ----
def zigzag(k, pts, unit, base=0.12, rise=1.35, low=0.75, dormers=True, top=False):
    """Pattern on a tiled plane (corners counter-clockwise, eaves first): a yellow line, above it a chain of yellow-green-yellow chevrons, one high one per unit with a small dormer in it."""
    p = np.asarray(pts, float)
    u, v, n = plane_frame(p)
    lo = p[np.argmin(p @ v)]
    q = np.column_stack([(p - lo) @ u, (p - lo) @ v])
    area = Polygon(q).buffer(0)
    on_plane(k, area, u, v, lo, "roof")
    if k.lod:
        return
    safe = area.buffer(-0.02)
    foot = q[np.abs(q[:, 1] - q[:, 1].min()) < 0.02, 0]
    x0, x1, H = foot.min(), foot.max(), q[:, 1].max()
    m = max(1, round((x1 - x0) / unit))
    s = (x1 - x0) / m
    line = [(x0, base + low)]
    for i in range(m):
        a = x0 + i * s
        line += [(a + 0.2 * s, base), (a + 0.5 * s, base + rise), (a + 0.8 * s, base), (a + s, base + low)]
    chain, c = LineString(line), [x0 + (i + 0.5) * s for i in range(m)]
    with k.nocollide():
        def draw(shape, mat, lift):
            g = shape.intersection(safe)
            if g.area > 1e-3:
                on_plane(k, g, u, v, lo, mat, lift)
        draw(chain.buffer(0.21, join_style="mitre", cap_style="flat"), "tile_gold", 0.015); draw(chain.buffer(0.095, join_style="mitre", cap_style="flat"), "tile_green", 0.03)
        draw(box(x0, base - 0.12, x1, base + 0.02), "tile_gold", 0.02)
        for x in c:
            draw(Polygon(foil(x, base + rise + 0.95, 0.17, 4, 4)), "tile_gold", 0.02)
        if top:                                                      # narrow chain under the ridge or the copper
            w = q[q[:, 1] > H - 0.02, 0]
            a, b = w.min(), w.max()
            if b - a < 0.5:
                a, b = (a + b) / 2 - 0.6, (a + b) / 2 + 0.6
            t = max(2, round((b - a) / 0.42))
            z = [(a + (b - a) * i / t, H - 0.75 + 0.3 * (i % 2)) for i in range(t + 1)]
            draw(LineString(z).buffer(0.1, join_style="mitre", cap_style="flat"), "tile_gold", 0.02); draw(LineString([(x, y - 0.18) for x, y in z]).buffer(0.09, join_style="mitre", cap_style="flat"), "tile_green", 0.02)
        if dormers:
            for x in c:
                P = lambda a, b, out: lo + u * (x + a) + v * b + np.array([n[0], n[1], 0]) / math.hypot(n[0], n[1]) * out
                b0 = base + 0.18
                f = [P(-0.42, b0, 0.0), P(0.42, b0, 0.0), P(0, b0, 0) + [0, 0, 0.72]]
                f = [q_ + np.array([n[0], n[1], 0]) * 0.12 for q_ in f]
                back = P(0, b0 + 0.72 / max(v[2], 0.3), 0)
                with k.use("tile_gold"):
                    k.face(f); k.face([f[1], P(0.42, b0, 0), back, f[2]]); k.face([P(-0.42, b0, 0), f[0], f[2], back])
                with k.use("dark"):
                    m_ = sum(f) / 3
                    k.face([m_ + (q_ - m_) * 0.55 + np.array([n[0], n[1], 0]) * 0.03 for q_ in f])


def iron_tip(k, x, y, z, h, foot=0.9):
    """Copper hood and iron post with a crown."""
    with k.at(x, y, 0):
        with k.use("copper"):
            k.lathe([(foot, z), (foot * 0.42, z + foot * 0.95), (foot * 0.24, z + foot * 1.7)], 10, crease=30)
        with k.use("iron"):
            a = z + foot * 1.7
            k.lathe([(foot * 0.2, a - 0.05), (0.13, a + 0.3 * h), (0.17, a + 0.32 * h), (0.07, a + 0.35 * h), (0.05, a + 0.6 * h), (0, z + h + foot)], 6)
            if k.lod == 0:
                with k.nocollide():
                    for _ in k.ring(6, 0.0):
                        k.beam((0, 0, a + 0.42 * h), (0, -0.3, a + 0.5 * h), 0.05, caps=False); k.beam((0, -0.3, a + 0.5 * h), (0, 0, a + 0.58 * h), 0.05, caps=False)


# ---- walls ----
def pier(k, w, profile, x=0.0):
    """Brick buttress whose slopes are covered with white stone. profile: [(depth, z), ...] upwards."""
    if k.lod == 2:
        return
    buttress(k, w, profile, x)
    if k.lod == 0:
        with k.use("trim"):
            for (d0, z0), (d1, z1) in zip(profile[:-1], profile[1:]):
                if abs(d1 - d0) > 0.05:
                    buttress(k, w + 0.1, [(0, z0 - 0.22), (d0 + 0.06, z0 - 0.22), (d0 + 0.06, z0), (d1 + 0.02, z1 + 0.02)], x)


def eaves(k, L):
    """Brick frieze and dentils below the gutter."""
    if k.lod == 2:
        return
    with k.use("frieze"):
        k.box(L, 0.14, 0.72, L / 2, -0.07, 11.95, bottom=True)
    with k.use("arch"):
        k.box(L + 0.2, 0.3, 0.3, L / 2, -0.15, 12.67, bottom=True)
    with k.use("copper"):
        k.box(L + 0.3, 0.5, 0.16, L / 2, -0.25, 12.97, bottom=True)


def plinth(k, L):
    if k.lod < 2:
        with k.use("plinth"):
            k.box(L + 0.1, 0.12, 1.3, L / 2, -0.06, -0.5)


def lights_of(k, x, z, w, h):
    """Slim pointed window in a stepped brick reveal, with a stone sill. -> hole"""
    hole = gothic_window(k, x, z, w, h, 0, 0.42, 0.2, 0.85, trim="arch", sill=False, n=4)
    if k.lod == 0:
        with k.use("trim"):
            k.box(w + 0.1, 0.3, 0.28, x, -0.02, z - 0.16, bottom=True)
    return hole


def apse(k):
    """Arm with five sides of a decagon at its end; frame: origin in the middle of the drum, -y outwards."""
    at = lambda r, t: (r * math.sin(math.radians(t)), -D - r * math.cos(math.radians(t)))
    ring = [(-RA, -INNER), *[at(RA, t) for t in (-90, -54, -18, 18, 54, 90)], (RA, -INNER)]
    for i, (p, q) in enumerate(zip(ring[:-1], ring[1:])):
        with k.along(p, q) as L:
            hole = lights_of(k, L / 2, 4.5, 1.3, 6.3) if 1 <= i <= 5 else None
            with k.use("wall"):
                pierced(k, box(0, -0.5, L, EAVES), [hole])
            eaves(k, L); plinth(k, L)
    for t in (-54, -18, 18, 54):
        with k.at(0, -D, 0, yaw=t), k.at(0, -RA + 0.12, 0), k.use("wall"):
            pier(k, 0.85, [(1.0, -0.5), (1.0, 5.0), (0.72, 5.6), (0.72, 7.4), (0.42, 8.4), (0.42, 10.5), (0.05, 11.7)])
    r = RA + OVER
    y1 = -RD * COS18 + 0.02
    dx = RD * SIN18
    z_at = lambda x: RIDGE - (RIDGE - EAVES) * abs(x) / r
    top = (0, -D, RIDGE)
    edge = [at(r, t) for t in (-90, -54, -18, 18, 54, 90)]
    for p, q in zip(edge[:-1], edge[1:]):
        zigzag(k, [(*p, EAVES), (*q, EAVES), top], 2.9, top=True)
    e = -r / math.tan(math.radians(36))
    zigzag(k, [(-r, e, EAVES), (-r, -D, EAVES), top, (0, y1, RIDGE), (-dx, y1, z_at(dx))], 2.9, top=False); zigzag(k, [(r, -D, EAVES), (r, e, EAVES), (dx, y1, z_at(dx)), (0, y1, RIDGE), top], 2.9, top=False)
    for p in edge:
        ridge_roll(k, (*p, EAVES + 0.03), (0, -D, RIDGE + 0.03), 0.10, "tile_gold")
    ridge_roll(k, top, (0, y1, RIDGE), 0.10, "tile_gold")
    if k.lod < 2:
        iron_tip(k, 0, -D, RIDGE - 0.55, 4.6, 0.55)


def corner(k, kind):
    """Between two arms; frame: -y outwards along the bisector. Tiled spur in the corner, a low annex with two doors (kind d) or windows (w); kind n: only the spur above the aisle."""
    c = RA / math.sin(math.radians(36))                              # corner of the walls
    s = math.sin(math.radians(36)); co = math.cos(math.radians(36))
    r = (RA + OVER) / s
    y = -RD * COS18
    spandrel(k, r, y)
    a, z0, z1 = 2.1, 5.3, 10.6
    P = [(-a * s, -c - a * co, z0), (0, -c - a * co - 0.55, z0), (a * s, -c - a * co, z0), (0, -c, z1)]
    with k.use("roof"):
        k.face([P[0], P[1], P[3]]); k.face([P[1], P[2], P[3]])
    ridge_roll(k, P[1], P[3], 0.10, "tile_gold")
    if kind == "n":
        return
    walls = [(-2.75, -10.35), (0, -10.95), (2.75, -10.35)]
    for p, q in zip(walls[:-1], walls[1:]):
        with k.along(p, q) as L:
            holes = []
            if k.lod < 2:
                if kind == "d":
                    holes = [lancet(L / 2, 0.75, 1.25, 3.2, 0.5, 4 if k.lod == 0 else 2)]
                    with k.use("arch"):
                        rim(k, holes[0], 0, 0.45)
                    with k.use("door"):
                        sheet(k, box(L / 2 - 0.62, 0.75, L / 2 + 0.62, 2.95), 0.45)
                    with k.use("inside"):
                        sheet(k, Polygon(holes[0]).intersection(box(0, 2.95, L, 5)).difference(Polygon(circle(L / 2, 3.4, 0.33, 10))), 0.4)
                    with k.use("glass"):
                        sheet(k, circle(L / 2, 3.4, 0.36, 10), 0.43)
                else:
                    holes = [lights_of(k, L / 2 + d, 2.2, 0.6, 1.5) for d in (-0.5, 0.5)]
            with k.use("wall"):
                pierced(k, box(0, -0.5, L, 4.7), holes)
            with k.use("arch"):
                string(k, L, 4.25, 0.12, 0.3)
            plinth(k, L) if kind != "d" else None
    with k.use("copper"):
        for p, q in zip(walls[:-1], walls[1:]):
            k.face([(p[0], p[1] - 0.2, 4.7), (q[0], q[1] - 0.2, 4.7), (0, -c, 5.6)])
        k.face([(-2.75, -10.55, 4.7), (0, -c, 5.6), (-2.2, -8.2, 5.4)]); k.face([(2.75, -10.55, 4.7), (2.2, -8.2, 5.4), (0, -c, 5.6)])
    if kind == "d" and k.lod < 2:
        with k.use("step"):
            with k.at(0, -13.6, 0):
                k.stairs(4.6, 5, 0.15, 0.32)
            k.box(4.6, 1.8, 0.75, 0, -11.1, 0)
            for x in (-2.4, 2.4):
                k.box(0.3, 3.3, 0.35, x, -12.1, 0)
        if k.lod == 0:
            with k.use("iron"):
                for x in (-2.4, 2.4):
                    k.fence([(x, -12.0), (x, -10.6)], 1.0, 0.75)
        k.lamp(0, -11.3, 3.6, 8)


def spandrel(k, r, y):
    """Small steep triangle of tiles from the foot of the drum down to the corner between two arms, with a zigzag band under the drum."""
    a = RD * SIN18
    pts = [(0, -r, EAVES), (a, y, FOOT + 0.35), (-a, y, FOOT + 0.35)]
    p = np.asarray(pts, float)
    u, v, n = plane_frame(p)
    lo = p[0]
    area = Polygon(np.column_stack([(p - lo) @ u, (p - lo) @ v])).buffer(0)
    H = area.bounds[3]
    on_plane(k, area, u, v, lo, "roof")
    if k.lod:
        return
    with k.nocollide():
        for d, m in ((0.55, "tile_gold"), (0.75, "tile_green"), (0.95, "tile_gold")):
            z = [(-a + 2 * a * i / 12, H - d - 0.16 * (i % 2)) for i in range(13)]
            on_plane(k, LineString(z).buffer(0.08, join_style="mitre", cap_style="flat").intersection(area.buffer(-0.02)), u, v, lo, m, 0.02)


def drum(k):
    w = 2 * RD * SIN18
    for i, _ in enumerate(k.ring(10, RD * COS18, -90)):
        between = i % 2 == 1                                         # the first side looks to the nave
        holes = []
        if between and k.lod < 2:
            rose = circle(0, 18.7, 1.42, 20 if k.lod == 0 else 10)
            holes.append(rose)
            inner = circle(0, 18.7, 1.05, 20 if k.lod == 0 else 10)
            with k.use("arch"):
                for j in range(len(rose)):
                    a, b, c, d = rose[j], rose[(j + 1) % len(rose)], inner[(j + 1) % len(rose)], inner[j]
                    k.face([(a[0], 0, a[1]), (b[0], 0, b[1]), (c[0], 0.4, c[1]), (d[0], 0.4, d[1])])
            with k.use("glass"):
                sheet(k, inner, 0.4)
            if k.lod == 0:
                with k.use("iron"), k.nocollide():
                    for a in range(8):
                        c, s = math.cos(a * math.pi / 4), math.sin(a * math.pi / 4)
                        k.beam((0.2 * c, 0.36, 18.7 + 0.2 * s), (1.05 * c, 0.36, 18.7 + 1.05 * s), 0.05, caps=False)
        if k.lod < 2:
            for x in (-1.35, -0.45, 0.45, 1.35):
                a = lancet(x, 21.35, 0.58, 1.45, 0.6, 3)
                if k.lod == 0:
                    holes.append(a)
                    with k.use("wall"):
                        rim(k, a, 0, 0.4)
                with k.use("inside" if k.lod == 0 else "dark"):
                    sheet(k, a, 0.4 if k.lod == 0 else -0.03)
        with k.use("wall"):
            pierced(k, box(-w / 2, FOOT - 0.8, w / 2, DRUM - 0.3), holes)
        if k.lod < 2:
            with k.use("arch"):
                string(k, w + 0.1, 21.05, 0.14, 0.24, -w / 2 - 0.05)
                k.box(w + 0.16, 0.24, 0.3, 0, -0.12, 23.1, bottom=True); k.box(w + 0.3, 0.42, 0.26, 0, -0.21, 23.48, bottom=True)
                if k.lod == 0:
                    for x in np.linspace(-w / 2 + 0.25, w / 2 - 0.25, 9):
                        k.box(0.16, 0.12, 0.2, x, -0.28, 23.3, bottom=True)
    R0, R1, Z1, R2, Z2 = RD + 0.6, 6.35, 25.2, 0.95, 35.0
    c = lambda R, i, z: (O[0] + R * math.cos(math.radians(-108 + 36 * i)), O[1] + R * math.sin(math.radians(-108 + 36 * i)), z)
    with k.at(-O[0], -O[1]):
        for i in range(10):
            with k.use("roof"):
                k.face([c(R0, i, DRUM), c(R0, i + 1, DRUM), c(R1, i + 1, Z1), c(R1, i, Z1)])
            with k.use("wall"):
                k.face([c(R0, i, DRUM), c(RD, i, DRUM - 0.05), c(RD, i + 1, DRUM - 0.05), c(R0, i + 1, DRUM)])
            zigzag(k, [c(R1, i, Z1), c(R1, i + 1, Z1), c(R2, i + 1, Z2), c(R2, i, Z2)], 9, rise=2.0, low=1.25, top=True)
            ridge_roll(k, c(R0, i, DRUM + 0.03), c(R1, i, Z1 + 0.03), 0.12, "tile_gold"); ridge_roll(k, c(R1, i, Z1 + 0.03), c(R2, i, Z2 + 0.03), 0.12, "tile_gold")
    iron_tip(k, 0, 0, Z2 - 0.05, 5.8, 1.02)


def nave(k):
    """Arm to the river with a gable front and low aisles; frame of the drum, -y to the river."""
    bays = 4
    step = (NAVE - 8.0) / bays
    for s in k.mirrored("x"):
        p, q = (RA, -NAVE), (RA, -INNER)
        with k.along(p, q) as L:
            holes = [lights_of(k, step * (i + 0.5), 8.1, 1.05, 3.1) for i in range(bays)]
            with k.use("wall"):
                pierced(k, box(0, -0.5, L, EAVES), holes)
            eaves(k, L)
            for i in range(1, bays + 1):                             # piers and flying slabs
                with k.at(step * i, 0, 0), k.use("wall"):
                    pier(k, 0.7, [(0.55, 6.0), (0.55, 10.4), (0.05, 11.5)])
                    if k.lod < 2:
                        slab_side(k, 0.55, [(0.5, 9.6), (0.5, 7.2), (2.4, 4.6), (2.4, 5.6)])
        with k.along((6.25, -NAVE + 0.9), (6.25, -8.4)) as L:                       # aisle
            a = (L - 0.8) / bays
            holes = [lights_of(k, 0.4 + a * (i + 0.5) + d, 2.35, 0.55, 1.6) for i in range(bays) for d in (-0.42, 0.42)]
            with k.use("wall"):
                pierced(k, box(0, -0.5, L, 4.75), holes)
                for i in range(bays + 1):
                    with k.at(0.4 + a * i, 0, 0):
                        pier(k, 0.75, [(0.55, -0.5), (0.55, 3.6), (0.05, 4.4)])
            plinth(k, L)
            with k.use("arch"):
                string(k, L, 4.45, 0.14, 0.3)
        with k.use("copper"):
            sloped(k, [(6.45, -NAVE + 0.85, 4.75), (6.45, -8.4, 4.75), (RA, -8.4, 5.9), (RA, -NAVE + 0.85, 5.9)], 0.12)
        with k.use("wall"):
            k.face([(RA, -NAVE + 0.9, -0.5), (6.25, -NAVE + 0.9, -0.5), (6.25, -NAVE + 0.9, 4.75), (RA, -NAVE + 0.9, 5.9)]); k.face([(6.25, -8.4, -0.5), (RA, -8.4, -0.5), (RA, -8.4, 5.9), (6.25, -8.4, 4.75)])
    r, y1, dx = RA + OVER, -RD * COS18 + 0.02, RD * SIN18
    e, f = -r / math.tan(math.radians(36)), -NAVE + 0.1
    z_at = RIDGE - (RIDGE - EAVES) * dx / r
    zigzag(k, [(-r, e, EAVES), (-r, f, EAVES), (0, f, RIDGE), (0, y1, RIDGE), (-dx, y1, z_at)], 3.0, top=True); zigzag(k, [(r, f, EAVES), (r, e, EAVES), (dx, y1, z_at), (0, y1, RIDGE), (0, f, RIDGE)], 3.0, top=True)
    ridge_roll(k, (0, f, RIDGE), (0, y1, RIDGE), 0.10, "tile_gold")
    # front
    with k.at(0, -NAVE):
        w = RA + 0.35
        pts = [(-w, -0.5), (w, -0.5), (w, EAVES + 0.2), (0, 20.6), (-w, EAVES + 0.2)]
        n = 24 if k.lod == 0 else 12
        rose, inner = circle(0, 9.95, 1.85, n), circle(0, 9.95, 1.45, n)
        holes = [rose] if k.lod < 2 else []
        if k.lod < 2:
            with k.use("arch"):
                for j in range(n):
                    a, b, c, d = rose[j], rose[(j + 1) % n], inner[(j + 1) % n], inner[j]
                    k.face([(a[0], 0, a[1]), (b[0], 0, b[1]), (c[0], 0.5, c[1]), (d[0], 0.5, d[1])])
            with k.use("glass"):
                sheet(k, inner, 0.5)
        if k.lod == 0:
            with k.use("trim"), k.nocollide():
                ring = shapely.union_all([Polygon(circle(0, 9.95, 0.5, 12)).difference(Polygon(circle(0, 9.95, 0.38, 12))), *[LineString([(0.44 * math.cos(a), 9.95 + 0.44 * math.sin(a)), (1.45 * math.cos(a), 9.95 + 1.45 * math.sin(a))]).buffer(0.05, cap_style="flat") for a in np.arange(8) * math.pi / 4]])
                sheet(k, ring, 0.44)
            for x in (-1.75, -0.95, 0.95, 1.75):
                a = lancet(x, 13.3, 0.55, 1.95, 0.5, 3)
                holes.append(a)
                with k.use("trim"):
                    rim(k, a, 0, 0.3)
                with k.use("dark"):
                    sheet(k, a, 0.3)
            a = lancet(0, 16.9, 0.5, 1.3, 0.5, 3)
            holes.append(a)
            with k.use("dark"):
                sheet(k, a, 0.3)
            with k.use("arch"):
                rim(k, a, 0, 0.3)
                k.box(0.3, 0.16, 3.9, 0, -0.08, 13.0); k.box(1.2, 0.16, 0.3, 0, -0.08, 15.6, bottom=True)
            with k.use("trim"):
                for x in (-1.35, 1.35):
                    k.box(0.2, 0.3, 1.5, x, -0.05, 13.3)
        door = lancet(0, 0.75, 2.6, 5.0, 0.7, 5)
        with k.use("wall"):
            pierced(k, pts, holes + [door])
            sheet(k, Polygon(pts).intersection(box(-w, 12.5, w, 22)), 0.5, back=True)
            for s in (-1, 1):
                k.face([(s * w, 0, -0.5), (s * w, 0.5, -0.5), (s * w, 0.5, EAVES + 0.2), (s * w, 0, EAVES + 0.2)][::s]); k.face([(s * RA, 0.5, -0.5), (s * w, 0.5, -0.5), (s * w, 0.5, 12.6), (s * RA, 0.5, 12.6)][::-s])
        with k.use("arch"):
            string(k, 2 * w, 12.7, 0.14, 0.3, -w)
        with k.use("trim"):
            gable_coping(k, 2 * w + 0.1, 20.7 - EAVES, EAVES + 0.1, out=0.25, t=0.32, depth=0.6)
            for s in (-1, 1):
                k.box(0.75, 0.95, 0.75, s * (w - 0.1), 0.05, EAVES - 0.3); k.pyramid(box(s * (w - 0.1) - 0.42, -0.47, s * (w - 0.1) + 0.42, 0.57), 0.6, EAVES + 0.45)
            finial(k, 0.4, 1.5, 0, 0.1, 21.0)
        for s in (-1, 1):
            with k.at(s * (w - 0.45), 0, 0), k.use("wall"):
                pier(k, 1.0, [(1.05, -0.5), (1.05, 7.4), (0.65, 8.3), (0.65, 10.3), (0.05, 11.4)])
            with k.at(s * w, 0.55, 0, yaw=90 * s), k.use("wall"):
                pier(k, 1.0, [(1.05, 4.0), (1.05, 7.4), (0.65, 8.3), (0.65, 10.3), (0.05, 11.4)])
        porch(k, door)


def slab_side(k, w, pts):
    """Sloping white stone slab of a flying buttress: pts in (depth, z), counter-clockwise from the lower inner corner outwards."""
    with k.use("trim"):
        (a, za), (b, zb), (c, zc), (d, zd) = pts
        for x, f in ((-w / 2, 1), (w / 2, -1)):
            k.face([(x, -a, za), (x, -b, zb), (x, -c, zc), (x, -d, zd)][::f])
        k.face([(-w / 2, -d, zd), (w / 2, -d, zd), (w / 2, -a, za), (-w / 2, -a, za)]); k.face([(-w / 2, -b, zb), (w / 2, -b, zb), (w / 2, -c, zc), (-w / 2, -c, zc)]); k.face([(-w / 2, -c, zc), (w / 2, -c, zc), (w / 2, -d, zd), (-w / 2, -d, zd)])


def porch(k, door):
    """Gabled porch before the portal, on five steps."""
    d, w, z = 2.1, 2.35, 4.2
    with k.at(0, -d, 0):
        a = lancet(0, 0.75, 2.3, 4.5, 0.75, 5 if k.lod == 0 else 3)
        pts = [(-w, -0.5), (w, -0.5), (w, z), (0, 8.1), (-w, z)]
        with k.use("wall"):
            pierced(k, pts, [a])
        with k.use("arch"):
            rim(k, a, 0, 0.55)
        with k.use("trim"):
            gable_coping(k, 2 * w + 0.1, 8.1 - z, z, out=0.15, t=0.28, depth=0.5)
            finial(k, 0.3, 1.1, 0, 0.1, 8.45)
        if k.lod < 2:
            with k.use("frieze"):
                sheet(k, foil(0, 6.3, 0.33, 3, 5), -0.03)
        with k.use("inside"):
            sheet(k, Polygon(pts).difference(Polygon(a)), 0.55, back=True)
    for s in (-1, 1):
        with k.along((-w, 0), (-w, -d)) if s < 0 else k.along((w, -d), (w, 0)):
            with k.use("wall"):
                sheet(k, box(0, -0.5, d, z))
    for f in (1, -1):
        zigzag(k, [(f * (w + 0.25), -d + 0.1, z), (f * (w + 0.25), 0, z), (0, 0, 8.1), (0, -d + 0.1, 8.1)] if f > 0 else [(-w - 0.25, 0, z), (-w - 0.25, -d + 0.1, z), (0, -d + 0.1, 8.1), (0, 0, 8.1)], 2.2, dormers=False)
    with k.use("arch"):
        rim(k, door, 0, 0.7)
    with k.use("door"):
        sheet(k, Polygon(door).buffer(0), 0.7)
    with k.use("inside"):
        for s in (-1, 1):
            k.face([(s * (w - 0.3), 0, 0.75), (s * (w - 0.3), -d, 0.75), (s * (w - 0.3), -d, z), (s * (w - 0.3), 0, z)][::s])
            k.face([(s * w, 0, z - 0.1), (s * w, -d + 0.1, z - 0.1), (0, -d + 0.1, 7.9), (0, 0, 7.9)][::s])   # underside of the roof
    with k.use("step"):
        k.flat(box(-w, -d - 0.6, w, 0.8), 0.75)
        with k.at(0, -d - 0.6 - 1.6):
            k.stairs(3.6, 5, 0.15, 0.32)
        for s in (-1, 1):
            k.box(0.35, 1.9, 0.95, s * 2.0, -d - 1.3, -0.1)
    if k.lod == 0:
        with k.use("iron"):
            for s in (-1, 1):
                k.fence([(s * 2.0, -d - 2.2), (s * 2.0, -d - 0.5)], 1.0, 0.85)
    k.lamp(0, -1.2, 4.6, 10)


# ---- tower ----
def tower(k):
    """Square brick body with angle buttresses, octagon with long windows, belfry, spire with four clock gables."""
    with k.at(*T):
        h = 2.85
        for i, _ in enumerate(k.ring(4, h, -90)):
            holes = []
            if k.lod < 2:
                if i == 0:                                           # door to the river
                    holes.append(lancet(-0.25, 0.35, 1.5, 3.5, 0.5, 5))
                    with k.use("arch"):
                        rim(k, holes[0], 0, 0.35)
                    with k.use("door"):
                        sheet(k, box(-1.0, 0.35, 0.5, 2.9), 0.35)
                    with k.use("glass"):
                        sheet(k, Polygon(holes[0]).intersection(box(-2, 2.9, 2, 5)), 0.3)
                    if k.lod == 0:
                        with k.use("arch"):
                            relief(k, Polygon(lancet(-0.25, 2.2, 2.1, 1.95, 0.5, 6)).difference(Polygon(lancet(-0.25, 2.1, 1.5, 1.75, 0.5, 6))), 0.06)
                holes.append(lights_of(k, -0.2, 6.6, 0.75, 5.2))
                for x in (-0.9, 0.7):
                    holes.append(lights_of(k, x, 14.0, 0.34, 1.0)) if k.lod == 0 else None
            with k.use("tower"):
                pierced(k, box(-h, -0.5, h, 15.4), [q for q in holes if q])
                for x in (-1, 1):
                    pier(k, 1.1, [(0.7, -0.5), (0.7, 7.7), (0.42, 8.7), (0.42, 12.2), (0.12, 13.0), (0.12, 14.9), (0.0, 15.3)], x * (h - 0.5))
            if k.lod < 2:
                with k.use("plinth"):
                    k.box(2 * h + 0.2, 0.14, 1.3, 0, -0.07, -0.5)
                    for x in (-1, 1):
                        k.box(1.24, 0.8, 1.35, x * (h - 0.5), -0.4, -0.5)
                with k.use("frieze"):
                    k.box(3.4, 0.08, 0.62, 0, -0.04, 12.6, bottom=True)
                with k.use("arch"):
                    string(k, 2 * h, 4.9, 0.1, 0.25, -h); string(k, 2 * h, 15.2, 0.2, 0.3, -h)
        ca = R8 * math.cos(math.pi / 8)
        side = 2 * R8 * math.sin(math.pi / 8)
        with k.use("trim"):
            k.flat(box(-h, -h, h, h), 15.45)
        for i, _ in enumerate(k.ring(8, ca)):
            straight = i % 2 == 0
            holes = []
            if k.lod < 2:
                if straight:
                    holes.append(lights_of(k, 0, 17.3, 1.0, 6.6))
                a = lancet(0, 28.0, 1.05, 3.1, 0.7, 4 if k.lod == 0 else 2)
                holes.append(a)
                with k.use("arch"):
                    rim(k, a, 0, 0.45)
                with k.use("louvre"):
                    sheet(k, a, 0.45)
                with k.use("trim"):
                    k.box(1.35, 0.35, 0.4, 0, -0.03, 27.65, bottom=True)
            with k.use("tower"):
                pierced(k, box(-side / 2, 15.4, side / 2, 32.2), [q for q in holes if q])
            with k.use("arch"):
                string(k, side + 0.1, 26.4, 0.14, 0.3, -side / 2 - 0.05); string(k, side + 0.1, 27.1, 0.1, 0.2, -side / 2 - 0.05); string(k, side + 0.16, 31.75, 0.2, 0.5, -side / 2 - 0.08)
        if k.lod < 2:
            for sx in (-1, 1):
                for sy in (-1, 1):                                   # pinnacles in the corners of the square
                    with k.use("tower"):
                        k.box(0.95, 0.95, 1.1, sx * 2.32, sy * 2.32, 15.4); k.pyramid(box(sx * 2.32 - 0.42, sy * 2.32 - 0.42, sx * 2.32 + 0.42, sy * 2.32 + 0.42), 3.4, 16.7)
                    with k.use("trim"):
                        k.pyramid(box(sx * 2.32 - 0.56, sy * 2.32 - 0.56, sx * 2.32 + 0.56, sy * 2.32 + 0.56), 1.05, 16.35); k.pyramid(box(sx * 2.32 - 0.17, sy * 2.32 - 0.17, sx * 2.32 + 0.17, sy * 2.32 + 0.17), 1.6, 19.0)
        spire(k)


def spire(k):
    R0, Z0, R1, Z1 = 3.12, 32.2, 0.42, 53.1
    oct_ = lambda r: circle(0, 0, r, 8, math.pi / 8)
    r_at = lambda z: R0 + (R1 - R0) * (z - Z0) / (Z1 - Z0)
    with k.use("tower"):
        k.frustum(oct_(R0), Z1 - Z0, R1 / R0, Z0)
    if k.lod < 2:
        with k.use("arch"):
            for z in (39.3, 42.9, 48.6):
                k.sweep([(-0.05, -0.18), (0.1, -0.1), (0.1, 0.1), (-0.05, 0.18)], oct_(r_at(z)), True, z)
    with k.use("trim"):
        k.lathe([(0.46, 53.0), (0.46, 53.3), (0.24, 56.6)], 8); k.lathe([(0.24, 56.6), (0.5, 57.0), (0.42, 57.4), (0.22, 57.6), (0.3, 58.0), (0, 58.5)], 8)
    with k.use("iron"), k.nocollide():
        k.box(0.07, 0.07, 3.7, 0, 0, 58.3)
        if k.lod == 0:
            k.box(1.0, 0.05, 0.05, 0, 0, 60.0); k.sphere(0.16, z=59.3, n=6)
            for f in (1, -1):
                k.face([(0.0, 0, 61.0), (0.7, 0, 61.15), (0.6, 0, 61.5), (0.0, 0, 61.4)][::f])
    ca = math.cos(math.pi / 8)
    if k.lod == 2:
        return
    for _ in k.ring(4, R0 * ca + 0.12):
        w, z, tip = 1.3, 32.2, 37.6
        pts = [(-w, z), (w, z), (w, z + 0.5), (0, tip), (-w, z + 0.5)]
        with k.use("tower"):
            sheet(k, pts)
            for s in (-1, 1):                                        # roof of the gable back to the spire
                k.face([(s * w, 0, z + 0.5), (s * w, 0.5, z + 0.5), (0, (R0 - r_at(tip)) * ca + 0.12, tip), (0, 0, tip)][::s])
        with k.use("trim"):
            disc = circle(0, 34.0, 0.85, 20 if k.lod == 0 else 10)
            sheet(k, disc, -0.05); rim(k, disc, -0.05, 0, outward=True)
            for s in (-1, 1):
                k.box(0.45, 0.4, 0.5, s * (w - 0.1), 0.05, z - 0.05, bottom=True)
            k.pyramid(box(-0.3, -0.2, 0.3, 0.4), 2.9, 36.6)
        if k.lod == 0:
            with k.use("iron"), k.nocollide():
                k.beam((0, -0.08, 34.0), (0.3, -0.08, 34.35), 0.07, 0.03); k.beam((0, -0.08, 34.0), (-0.12, -0.08, 34.65), 0.05, 0.03)
            with k.use("arch"):
                relief(k, Polygon(circle(0, 34.0, 1.02, 20)).difference(Polygon(circle(0, 34.0, 0.85, 20))), 0.07)
                for s in (-1, 1):
                    k.beam((s * w, -0.06, z + 0.55), (0, -0.06, tip + 0.05), 0.2, 0.18, caps=False)


def link(k):
    """Low building and the bridge on an arch between the nave and the tower."""
    x0, x1 = O[0] + RA + 0.2, T[0] - 2.85
    y0, y1 = -14.0, -11.2
    for (p, q) in (((x0, y0), (x1, y0)), ((x1, y1), (x0, y1))):
        with k.along(p, q) as L:
            holes = [lights_of(k, L / 2 + d, z, 0.5, 1.4) for z in (2.4, 5.4) for d in (-0.45, 0.45)] if k.lod == 0 else []
            a = lancet(L / 2, 8.0, L - 0.7, 2.9, 0.5, 6 if k.lod == 0 else 3)
            with k.use("wall"):
                pierced(k, box(0, -0.5, L, 7.6), holes); pierced(k, box(0, 7.6, L, 11.7), [a])
            with k.use("arch"):
                rim(k, a, 0, (y1 - y0) / 2); string(k, L, 7.4, 0.12, 0.25); string(k, L, 11.4, 0.16, 0.3)
    with k.use("copper"):
        k.flat(box(x0, y0, x1, y1), 7.65); k.flat(box(x0, y0, x1, y1), 11.7)
    if k.lod == 0:
        with k.use("iron"):
            k.fence([(x0, y0 + 0.1), (x1, y0 + 0.1)], 1.0, 11.7); k.fence([(x0, y1 - 0.1), (x1, y1 - 0.1)], 1.0, 11.7)


def lights(k):
    for x, y, p in ((-16, -24, 420), (0, -27, 300), (16, -24, 420), (-22, -4, 320), (22, -4, 260), (-14, 22, 200), (14, 22, 200)):
        k.flood(x, y, 0.5, p)
    for s in (-1, 1):
        k.flood(T[0] + 3.6 * s, T[1] - 3.6, 15.8, 60)


def build(k):
    materials(k)
    with k.at(*O):
        for a in APSES:
            with k.at(yaw=a + 90):
                apse(k)
        for a, kind in ((162, "d"), (90, "w"), (18, "w"), (234, "n"), (306, "n")):
            with k.at(yaw=a + 90):
                corner(k, kind)
        drum(k); nave(k)
    link(k); tower(k); lights(k)


PLOT = [(-16, -21), (15, -21), (15, 18), (-16, 18)]
VIEWS = {"S01": ((-34, -44, 1.7), (-1.5, -8, 21.5), 66), "S04": ((-41, 13, 1.7), (-1, 2, 14), 60), "S07": ((-139, 215, 52), (-1, 4, 25), 9), "S10": ((-168, -185, -4), (1, -6, 30), 15), "S03": ((32, -48, 1.7), (6, -12, 24), 62)}

if __name__ == "__main__":
    if sys.argv[1:2] == ["preview"]:
        preview(build, sys.argv[2], [VIEWS[v] for v in sys.argv[3:] or VIEWS], (420, 520))
    else:
        light_weight()
        export("szilagyi_church", build, e=E, n=N, front=FRONT, ground=GROUND, replaces=["w249932064"], pads=[(PLOT, 0.0)], info={"name": "Reformed Church on Szilágyi Dezső tér", "local": "Szilágyi Dezső téri református templom", "year": 1896, "by": "Samu Pecz"})
