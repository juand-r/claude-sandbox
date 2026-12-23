"""Parts that the landmarks of group 7 share (dohany_synagogue, national_museum, new_york_palace, parisi_udvar, madach_houses, zeneakademia, metro4_fovam).

The functions take the kit `k` first and draw in its current frame. "Wall frame" means: x along the wall, z up, the outside is -y, the wall lies in y = 0.
Heights stay heights: walls are drawn with z counted from the ground, because the level bands of the brick take their place from it.
"""
import math

import numpy as np
import shapely
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient

import shared_group8 as g8
from kit.kit import _earcut, _parts, arched
from shared_group8 import relief, smooth

CORNER = [(0, 0), (0.35, 0.3), (0.35, 0.45), (1, 0.55), (1, 1), (0, 1.12)]


def box(x0, z0, x1, z1):
    return Polygon([(x0, z0), (x1, z0), (x1, z1), (x0, z1)])


def plane(k, poly, y=0.0, back=False, uv0=(0.0, 0.0), aux=0):
    """A shape in x, z as one surface in the plane y that looks towards -y (back: towards +y)."""
    for p in _parts(poly):
        v, f = _earcut(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f[:, ::-1] if back else f, uv=v - uv0, aux=aux)


def wall(k, w, h, openings=(), depth=0.25, x=0.0, z=0.0, glass="glass", door="door", floor=0.02):
    """g8.wall (smooth reveals of arches), which also knows "open": a hole through the wall with its reveal, for tracery, gates and arcades. Holes that begin below `floor` get no sill face."""
    whole = box(x, z, x + w, z + h)
    holes = [orient(p.intersection(whole)) for p, fill in openings if fill == "open" and p.intersects(whole) and not k.small(p.bounds[2] - p.bounds[0], p.bounds[3] - p.bounds[1], 1e3)]
    if not holes:
        return g8.wall(k, w, h, openings, depth, x, z, glass, door)
    others = [q for q in openings if q[1] != "open"]
    rest = whole.difference(shapely.union_all([*holes, *[p for p, _ in others]]))
    plane(k, rest)
    if others:                                                           # panes and reveals of the glazed ones, without the wall round them
        for p, fill in others:
            g8_opening(k, p, fill, depth, glass, door)
    if depth < k.min * 0.6:
        return
    for p in holes:
        c = np.asarray(p.exterior.coords)[:-1, :2]
        m, u = len(c), np.roll(c, -1, 0) - c
        inward = np.column_stack([-u[:, 1], u[:, 0]]) / np.maximum(np.linalg.norm(u, axis=1), 1e-9)[:, None]
        for i in range(m):
            a, b = c[i], c[(i + 1) % m]
            level = abs(a[1] - b[1]) < 1e-6 and inward[i][1] > 0.9
            if level and a[1] < z + floor or abs(a[1] - b[1]) < 1e-6 and a[1] > z + h - 1e-6:
                continue
            na, nb = inward[i], inward[i]
            if inward[i] @ inward[i - 1] > 0.8:
                na = inward[i] + inward[i - 1]
            if inward[i] @ inward[(i + 1) % m] > 0.8:
                nb = inward[i] + inward[(i + 1) % m]
            s0, s1 = a[1] if abs(inward[i][0]) > 0.7 else a[0], b[1] if abs(inward[i][0]) > 0.7 else b[0]
            upright = abs(inward[i][0]) > 0.7
            uv = [[0, a[1]], [0, b[1]], [depth, b[1]], [depth, a[1]]] if upright else [[s0, 0], [s1, 0], [s1, depth], [s0, depth]]
            k.mesh([[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], depth, b[1]], [a[0], depth, a[1]]], [[0, 1, 2], [0, 2, 3]], uv=uv, n=[[na[0], 0, na[1]], [nb[0], 0, nb[1]], [nb[0], 0, nb[1]], [na[0], 0, na[1]]])


def g8_opening(k, p, fill, depth, glass, door):
    """Reveal and pane of one glazed opening."""
    d = depth if depth >= k.min * 0.6 else 0.0
    c = np.asarray(orient(p).exterior.coords)
    if d:
        for a, b in zip(c[:-1], c[1:]):
            k.face([[a[0], 0, a[1]], [b[0], 0, b[1]], [b[0], d, b[1]], [a[0], d, a[1]]])
    mat = {"window": glass, "door": door}.get(fill)
    if mat:
        with k.use(mat):
            plane(k, p, d, uv0=p.bounds[:2], aux=k.rng.random() if fill == "window" else 0)
    else:
        plane(k, p, d)


def pane(k, poly, y, mat="glass"):
    """Glass of a window, with its own number for the light in the evening."""
    with k.use(mat):
        for p in _parts(poly):
            plane(k, p, y, uv0=p.bounds[:2], aux=k.rng.random())


def ledge(k, x0, x1, z, h, d, y=0.0, ends=True):
    """Slab on a wall: front, top and underside, with ends."""
    if min(h, d) < k.min * 0.5:
        return
    a, b = y - d, y
    k.mesh([[x0, a, z], [x1, a, z], [x1, a, z + h], [x0, a, z + h]], [[0, 1, 2], [0, 2, 3]])
    k.mesh([[x0, a, z + h], [x1, a, z + h], [x1, b, z + h], [x0, b, z + h]], [[0, 1, 2], [0, 2, 3]])
    k.mesh([[x0, b, z], [x1, b, z], [x1, a, z], [x0, a, z]], [[0, 1, 2], [0, 2, 3]])
    if ends:
        k.face([[x1, a, z], [x1, b, z], [x1, b, z + h], [x1, a, z + h]])
        k.face([[x0, b, z], [x0, a, z], [x0, a, z + h], [x0, b, z + h]])


def band(k, x0, x1, z0, z1, mat, d=0.05, clear=None):
    """Level band of tiles on a wall. clear: shape in x, z that stays free (windows with their frames)."""
    if k.lod == 2 or z1 - z0 < k.min * 0.8:
        return
    p = box(x0, z0, x1, z1)
    p = p.difference(clear) if clear is not None else p
    with k.use(mat):
        if k.lod or d < 0.03:
            plane(k, p, -max(d, 0.03))
        else:
            relief(k, p, d)


def star(r, n, step, t):
    """Openwork of a round window: the star polygon {n / step} made of bars of width t inside a circle of radius r."""
    a = [2 * math.pi * i / n + math.pi / 2 for i in range(n)]
    c = [(r * math.cos(q), r * math.sin(q)) for q in a]
    return shapely.union_all([LineString([c[i], c[(i + step) % n]]).buffer(t / 2, cap_style="flat") for i in range(n)])


def circle(x, z, r, n=12, turn=0.0):
    return Polygon([(x + r * math.cos(turn + 2 * math.pi * i / n), z + r * math.sin(turn + 2 * math.pi * i / n)) for i in range(n)])


def ring_window(k, x, z, r, bars=(8, 3), t=0.07, depth=0.3, frame=0.25, trim="stone", glass="glass", n=16):
    """What fills a round hole of radius r in a wall: reveal, glass, star of stone bars and a raised ring."""
    hole = circle(x, z, r, n)
    if k.lod == 2:
        return pane(k, circle(x, z, r, 8), -0.05, glass)
    d = depth if k.lod == 0 else 0.1
    c = np.asarray(orient(hole).exterior.coords)
    with k.use(trim):
        k.mesh([p for q in c for p in ([q[0], 0, q[1]], [q[0], d, q[1]])], [t_ for i in range(len(c) - 1) for t_ in ([2 * i, 2 * i + 2, 2 * i + 3], [2 * i, 2 * i + 3, 2 * i + 1])])
        if frame and frame > k.min:
            relief(k, circle(x, z, r + frame, n).difference(hole), 0.12)
        if bars and r > k.min * 1.5:
            s = shapely.affinity.translate(star(r * 1.02, *bars, t), x, z).intersection(hole)
            plane(k, s, d * 0.55)
    pane(k, hole, d, glass)


def lights(x, z, w, h, n, bar=0.13, seg=6):
    """Openings of a round-headed window with n narrow lights and circles above them. (x, z, w, h): the glass, h to the top of the arch."""
    r = w / 2
    spring, out = z + h - r, []
    lw = (w - bar * (n + 1)) / n
    low = spring - (0.05 if n == 2 else 0.12) * w
    for i in range(n):
        cx = x - r + bar + lw / 2 + i * (lw + bar)
        out.append(arched(cx, z + bar, lw, low - z - bar + lw / 2, n=seg)[0])
    if n == 2:
        out.append(circle(x, spring + r * 0.42, r * 0.36, 8))
    else:
        out += [circle(x, spring + r * 0.62, r * 0.26, 8), circle(x - r * 0.45, spring + r * 0.36, r * 0.22, 7), circle(x + r * 0.45, spring + r * 0.36, r * 0.22, 7)]
    head = arched(x, z, w, h, n=12)[0].buffer(-bar * 0.5)
    return [o.intersection(head) for o in out]


def tracery(k, x, z, w, h, n=2, y0=0.0, depth=0.42, bar=0.13, trim="stone", glass="glass", colonnettes=True, holes=None):
    """Round-headed window with stone tracery that fills an "open" hole arched(x, z, w, h) of the wall whose reveal reaches back to y0 + depth."""
    whole = arched(x, z, w, h, n=10)[0]
    if k.lod == 2:
        return pane(k, whole, y0 - 0.04, glass)
    holes = holes or lights(x, z, w, h, n, bar)
    d = depth if k.lod == 0 else 0.1
    pane(k, whole, y0 + d, glass)
    if bar < k.min * 0.3:
        return
    with k.use(trim):
        plate = whole.difference(shapely.union_all(holes))
        if k.lod:
            return plane(k, plate, y0 + d - 0.05)
        relief(k, plate, 0.13, y=y0 + depth - 0.02)
        if colonnettes and n > 1:
            lw = (w - bar * (n + 1)) / n
            top = z + h - w / 2 - 0.1 * w
            for i in range(1, n):
                k.lathe([(bar * 0.75, z), (bar * 0.42, z + 0.16), (bar * 0.42, top - 0.2), (bar * 0.8, top)], 6, x - w / 2 + bar / 2 + i * (lw + bar), y0 + depth - 0.17, 0, crease=70)


def lobed_dome(k, profile, lobes, depth=0.035, x=0.0, y=0.0, per=2):
    """Onion dome of sheet metal with gores that bulge a little. profile: [(radius, z), ...] from below."""
    if k.lod == 2:
        return k.lathe(profile[::2] if len(profile) > 6 else profile, 22, x, y, 0, crease=80)
    if k.lod:
        lobes, per = lobes // 2, 2
        depth = 0.02
    n = lobes * per
    a = 2 * math.pi * np.arange(n) / n
    s = 1 - depth * (1 - np.abs(np.sin(lobes * a / 2)))
    v = np.array([[x + r * q * math.cos(t), y + r * q * math.sin(t), z] for r, z in profile for t, q in zip(a, s)])
    f = [t for i in range(len(profile) - 1) for j in range(n) for t in ([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n], [i * n + j, (i + 1) * n + (j + 1) % n, (i + 1) * n + j])]
    fn = np.cross(v[np.array(f)[:, 1]] - v[np.array(f)[:, 0]], v[np.array(f)[:, 2]] - v[np.array(f)[:, 0]])
    nn = np.zeros_like(v)
    for i in range(3):
        np.add.at(nn, np.array(f)[:, i], fn)
    k.mesh(v, f, n=nn, uv=np.column_stack([np.tile(a, len(profile)) * profile[len(profile) // 2][0], v[:, 2]]))


def shape_row(k, L, z, pts, step, t=0.16, y=0.0, x=0.0, cut_ends=0.0, far=0.55):
    """Row of upright plates along a wall (crest, battlements). pts: outline of one plate in x, z around x = 0, foot at z = 0; t: thickness; far: height of the plain wall that stands for them at level 1."""
    if k.lod == 2:
        return
    top = max(p[1] for p in pts)
    if k.lod:
        for s in (False, True):
            plane(k, box(x, z, x + L, z + top * far), y + (t / 2 if s else -t / 2), back=s)
        k.face([[x, y - t / 2, z + top * far], [x + L, y - t / 2, z + top * far], [x + L, y + t / 2, z + top * far], [x, y + t / 2, z + top * far]])
        return
    m = max(1, round((L - 2 * cut_ends) / step))
    p = orient(Polygon(pts))
    v, f = _earcut(p)
    c = len(v)
    for i in range(m):
        cx = x + cut_ends + (L - 2 * cut_ends) * (i + 0.5) / m
        a = np.column_stack([v[:, 0] + cx, np.full(c, y - t / 2), v[:, 1] + z])
        b = np.column_stack([v[:, 0] + cx, np.full(c, y + t / 2), v[:, 1] + z])
        k.mesh(np.concatenate([a, b]), np.concatenate([f, f[:, ::-1] + c]))
        side = [t_ for i_ in range(c) for j in [(i_ + 1) % c] if v[i_][1] > 1e-6 or v[j][1] > 1e-6 for t_ in ([c + i_, c + j, j], [c + i_, j, i_])]
        k.mesh(np.concatenate([a, b]), side)


def corbel_arches(k, L, z, h, n, d=0.3, x=0.0, share=0.62, dark=None, seg=4):
    """Row of n small arches on corbels under a cornice, d metres in front of the wall, from z to z + h."""
    if h < k.min or k.lod == 2:
        return
    w = L / n
    if k.lod:
        return ledge(k, x, x + L, z + h * 0.45, h * 0.55, d)
    cut = []
    for i in range(n):
        cx, o = x + w * (i + 0.5), w * share / 2
        cut.append(Polygon([(cx - o, z - 1), (cx + o, z - 1), *[(cx + o * math.cos(t), z + h * 0.45 + o * 1.1 * math.sin(t)) for t in np.linspace(0, math.pi, seg + 1)]]))
    relief(k, box(x, z, x + L, z + h).difference(shapely.union_all(cut)), d)
    if dark:
        with k.use(dark):
            plane(k, box(x, z, x + L, z + h * 0.9), -0.02)


def rail_fence(k, path, h, z=0.0, step=0.15, bar=0.022, tips=0.0, post=2.6, iron="iron", lattice="lattice", posts=True):
    """Iron railing along a level path: two real rails and posts that one can grind on; the bars are two faces with a lattice material whose pattern has upright bars only."""
    for a, b in zip(path[:-1], path[1:]):
        with k.along(a, b, z) as L:
            if k.lod == 2:
                return
            with k.use(lattice):
                for s in (False, True):
                    plane(k, box(0, 0.12, L, h + tips), 0.008 if s else -0.008, back=s)
            if k.lod:
                continue
            with k.use(iron):
                k.beam((0, 0, h), (L, 0, h), 0.05)
                k.beam((0, 0, 0.14), (L, 0, 0.14), 0.04)
                if posts:
                    m = max(1, round(L / post))
                    for i in range(m + 1):
                        k.box(0.07, 0.07, h + tips * 1.2, L * i / m)


def upright_bars(k, name, color="#26282a", step=0.15, bar=0.03):
    """Lattice material with upright bars only (the level ones are 100 m apart)."""
    k.material(name, color, rough=0.6, metal=0.3, pattern="lattice", size=(step, 100.0), line=bar)


def headed(x, z, w, h, rise, n=10):
    """Shape of an opening with a round or elliptical head: h height of the straight sides, rise height of the head."""
    a = np.linspace(0, math.pi, n + 1)
    return Polygon([(x - w / 2, z), (x + w / 2, z), *[(x + w / 2 * math.cos(t), z + h + rise * math.sin(t)) for t in a]]).buffer(0)


def square(k, prof, depth=1.0, top=False):
    """Four-sided body around the origin from a profile [(half width, height), ...] from bottom to top; depth: ratio of the other half width."""
    for (a, z0), (b, z1) in zip(prof[:-1], prof[1:]):
        for (px, py), (qx, qy) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            e = [[px * a, py * a * depth, z0], [qx * a, qy * a * depth, z0], [qx * b, qy * b * depth, z1], [px * b, py * b * depth, z1]]
            if b < 1e-6:
                e = e[:3]
            elif a < 1e-6:
                e = [e[0], e[2], e[3]]
            k.face(e)
    if top:
        a, z = prof[-1]
        k.flat([(-a, -a * depth), (a, -a * depth), (a, a * depth), (-a, a * depth)], z)


def four(k, half, depth=1.0):
    """The four sides of a body around the origin, each as a frame whose x runs from the middle of the side (outside is -y); yields the side number."""
    for i in range(4):
        r = half * depth if i % 2 == 0 else half
        with k.at(*((0, -r), (r, 0), (0, r), (-r, 0))[i], 0, yaw=90 * i):
            yield i


def export(name, build, **options):
    """g8.export: coarse splitting for the light, small file. Level 1 leaves out what is smaller than 0.4 m."""
    g8.export(name, build, threads=2, **options)
