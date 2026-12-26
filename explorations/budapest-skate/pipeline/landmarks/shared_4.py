"""Parts shared by the landmarks on the north part of Castle Hill (group 4): Gothic windows with tracery, pinnacles, buttresses, arched friezes,
pierced parapets, roofs whose coloured tiles are laid as real geometry, conical stone roofs, street lamps.

All functions draw in the current frame of the kit. In wall frames x runs along the wall, z up and -y is outside, as in Kit.wall.
"""
import contextlib
import math
from functools import lru_cache

import numpy as np
import shapely
from shapely.geometry import Polygon

from kit.kit import _earcut, _parts

CHURCH_SQUARE = 166.7                                                # altitude of the square on the south and east side of the Matthias Church and of the courtyards of the
#                                                                      Fisherman's Bastion. Terrain of 26 December 2026: 166.7 to 167.0 m there, 167.4 m before the west front


# ---- shapes in the plane of a wall (x, z) ----
def lancet(x, z, w, h, sharp=1.0, n=5):
    """Corners of a pointed opening, counter-clockwise from the lower left one. sharp: radius of the arcs divided by the width (0.5 = round arch)."""
    r = max(sharp, 0.5) * w
    a1 = math.acos((r - w / 2) / r)
    zs = z + h - r * math.sin(a1)
    t = np.linspace(0, a1, n + 1)
    right = [(x + w / 2 - r + r * math.cos(a), zs + r * math.sin(a)) for a in t]
    left = [(2 * x - px, pz) for px, pz in right[::-1]]
    return [(x - w / 2, z), (x + w / 2, z), *right, *left[1:]]


def ogee(x, z, w, h, tip, n=5):
    """Like lancet, but the point is drawn out into a tip (height of the tip above the arch)."""
    p = lancet(x, z, w, h, 0.8, n)
    k = 2 + n
    p[k] = (x, z + h + tip)
    return p


def circle(x, z, r, n=12, start=0.0):
    return [(x + r * math.cos(start + 2 * math.pi * i / n), z + r * math.sin(start + 2 * math.pi * i / n)) for i in range(n)]


@lru_cache(maxsize=None)
def _foil(leaves, n):
    s = math.sin(math.pi / leaves)
    q = 1 / (1 + s)                                                 # centre of a leaf
    r = q * s
    arc = {2: (-50, 50), 3: (-70, 0, 70), 4: (-80, -28, 28, 80)}[2 if n < 6 else 3 if n < 8 else 4]
    out = []
    for i in range(leaves):
        a = math.pi / 2 + 2 * math.pi * i / leaves
        out.append((q * math.cos(math.pi / leaves) * math.cos(a - math.pi / leaves), q * math.cos(math.pi / leaves) * math.sin(a - math.pi / leaves)))    # point between two leaves
        out += [(q * math.cos(a) + r * math.cos(a + math.radians(b)), q * math.sin(a) + r * math.sin(a + math.radians(b))) for b in arc]
    return out


def foil(x, z, r, leaves=4, n=8):
    """Quatrefoil and its relatives inside a circle of radius r. n: below 6 three corners for each leaf, below 8 four, else five."""
    return [(x + r * a, z + r * b) for a, b in _foil(leaves, n)]


def sheet(k, poly, y=0.0, back=False):
    """A shape in x, z as a flat face in the plane y that looks towards -y (back: towards +y)."""
    for p in _parts(poly if isinstance(poly, shapely.Geometry) else Polygon(poly).buffer(0)):
        v, f = _earcut(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f[:, ::-1] if back else f, uv=v)


def splay(k, outer, inner, y0, y1):
    """Slanting reveal between two outlines with the same number of corners: outer at y0, inner at y1 (deeper)."""
    n = len(outer)
    for i in range(n):
        j = (i + 1) % n
        k.face([(outer[i][0], y0, outer[i][1]), (outer[j][0], y0, outer[j][1]), (inner[j][0], y1, inner[j][1]), (inner[i][0], y1, inner[i][1])])


def rim(k, ring, y0, y1, outward=False):
    """Edge faces of a cut-out (or of a plate, outward) between the planes y0 (front) and y1 (back)."""
    n = len(ring)
    for i in range(n):
        a, b = ring[i], ring[(i + 1) % n]
        if outward:
            a, b = b, a
        k.face([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])])


def slab(k, poly, y0, y1):
    """A shape in x, z as a plate between the planes y0 (front) and y1 (back) with all its edges."""
    for p in _parts(poly if isinstance(poly, shapely.Geometry) else Polygon(poly).buffer(0)):
        p = shapely.geometry.polygon.orient(p)
        sheet(k, p, y0); sheet(k, p, y1, back=True)
        rim(k, list(p.exterior.coords)[:-1], y0, y1, outward=True)
        for ring in p.interiors:                                    # nobody bumps into the edge of a small hole
            with k.nocollide() if Polygon(ring).area < 1.0 else contextlib.nullcontext():
                rim(k, list(ring.coords)[:-1][::-1], y0, y1)


def relief(k, poly, d):
    """Flat ornament on the wall y = 0 that stands out by d: like slab, but without the hidden back."""
    with k.nocollide():
        for p in _parts(poly if isinstance(poly, shapely.Geometry) else Polygon(poly).buffer(0)):
            p = shapely.geometry.polygon.orient(p)
            sheet(k, p, -d); rim(k, list(p.exterior.coords)[:-1], -d, 0, outward=True)
            for ring in p.interiors:
                rim(k, list(ring.coords)[:-1][::-1], -d, 0)


def sloped(k, pts, t=0.08):
    """Thin sloping plate: pts are the corners of its upper side, counter-clockwise from above."""
    low = [(x, y, z - t) for x, y, z in pts]
    k.face(pts); k.face(low[::-1])
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        k.face([low[i], low[j], pts[j], pts[i]])


def doorway(k, shape, y, depth, mat="door", reveal="trim"):
    """Leaf of a door behind an opening in the plane y: reveal of the given depth and the leaf."""
    p = shapely.geometry.polygon.orient(shape if isinstance(shape, shapely.Geometry) else Polygon(shape).buffer(0))
    with k.use(reveal):
        rim(k, list(p.exterior.coords)[:-1], y, y + depth)
    with k.use(mat):
        sheet(k, p, y + depth)


def tracery_holes(x, z, w, h, lights, sharp=1.0, bar=0.12):
    """The openings between the bars of a Gothic window: lancets below, circles with foils above. (x, z, w, h) is the glass."""
    r = max(sharp, 0.5) * w
    rise = r * math.sin(math.acos((r - w / 2) / r))
    spring = z + h - rise
    lw = w / lights
    holes = []
    head = lw * 0.9
    top = spring - (0.0 if lights < 3 else 0.12 * w)
    for i in range(lights):
        cx = x - w / 2 + lw * (i + 0.5)
        holes.append(lancet(cx, z, lw - bar, top - z + head * 0.55, 0.75, 3))
    if lights == 2:
        holes.append(foil(x, spring + rise * 0.50, w * 0.235, 4))
    elif lights == 3:
        holes += [foil(x, spring + rise * 0.56, w * 0.21, 4), foil(x - w * 0.25, spring + rise * 0.18, w * 0.13, 3), foil(x + w * 0.25, spring + rise * 0.18, w * 0.13, 3)]
    elif lights >= 4:
        holes += [foil(x, spring + rise * 0.55, w * 0.235, 6, 6), foil(x - w * 0.25, spring + rise * 0.14, w * 0.145, 4), foil(x + w * 0.25, spring + rise * 0.14, w * 0.145, 4)]
    return holes


def gothic_window(k, x, z, w, h, lights=2, depth=0.55, inset=0.28, sharp=1.0, trim="trim", glass="glass", n=5, hood=0.0, round_arch=False, sill=True):
    """Draws reveal, glass, tracery and hood of a pointed window. (x, z, w, h) is the outer edge in the wall; the glass is smaller by inset on each side.
    -> the hole to cut out of the wall."""
    if round_arch:
        sharp = 0.5
    n = n if k.lod == 0 else 3
    outer = lancet(x, z, w, h, sharp, n)
    if k.lod == 2:
        with k.use(glass):
            sheet(k, outer, -0.03)
        return None
    iw, ih = w - 2 * inset, h - inset * 1.3 - (0.35 if sill else 0.1)
    iz = z + (0.35 if sill else 0.1)
    inner = lancet(x, iz, iw, ih, sharp, n)
    with k.use(trim):
        splay(k, outer, inner, 0, depth)
    with k.use(glass):
        k.mesh(*_glass(inner, depth), aux=k.rng.random())
    if k.lod == 0 and lights > 0:
        with k.use(trim), k.nocollide():
            bar = min(0.14, iw * 0.09)
            holes = [Polygon(q).buffer(0) for q in tracery_holes(x, iz, iw, ih, lights, sharp, bar)]
            sheet(k, Polygon(inner).buffer(0).difference(shapely.union_all(holes)), depth - 0.12)
    if hood and k.lod == 0:
        with k.use(trim), k.nocollide():
            o2 = lancet(x, z, w + 2 * hood, h + hood * 1.2, sharp, n)
            band = [(a, b) for a, b in zip(outer, o2)][1:]
            for i in range(len(band) - 1):
                (a0, b0), (a1, b1) = band[i], band[i + 1]
                if min(a0[1], a1[1]) < z + h * 0.45:
                    continue
                k.face([(a0[0], 0, a0[1]), (b0[0], -0.10, b0[1]), (b1[0], -0.10, b1[1]), (a1[0], 0, a1[1])])
                k.face([(b0[0], -0.10, b0[1]), (b0[0], 0, b0[1]), (b1[0], 0, b1[1]), (b1[0], -0.10, b1[1])])
    return outer


def _glass(ring, y):
    v, f = _earcut(Polygon(ring).buffer(0))
    x0, z0 = v.min(0)
    return np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f, v - [x0, z0]


def pierced(k, outline, holes):
    """The wall itself: outline (points in x, z or a shapely shape) without the holes; None in the list is ignored."""
    p = outline if isinstance(outline, shapely.Geometry) else Polygon(outline)
    h = [Polygon(q).buffer(0) for q in holes if q is not None]
    sheet(k, p.difference(shapely.union_all(h)) if h else p)


def frieze(k, length, z, step=0.95, h=0.75, out=0.14, x=0.0, sharp=0.9, mat=None):
    """Row of small pointed arches under a cornice, hanging from z + h down to z."""
    if k.lod:
        return
    n = max(1, round(length / step))
    s = length / n
    foot = s * 0.10
    with k.use(mat) if mat else k.nocollide(), k.nocollide():
        for i in range(n):
            x0 = x + i * s
            a = lancet(x0 + s / 2, z, s - 2 * foot, h * 0.72, sharp, 2)
            under = [(x0, z), (x0 + foot, z), *[(p[0], p[1]) for p in a[2:][::-1]], (x0 + s - foot, z), (x0 + s, z)]
            under = [under[0], *[q for j, q in enumerate(under[1:]) if np.hypot(q[0] - under[j][0], q[1] - under[j][1]) > 1e-3]]
            sheet(k, Polygon([*under, (x0 + s, z + h), (x0, z + h)]).buffer(0), -out)
            for p, q in zip(under[:-1], under[1:]):
                k.face([(p[0], 0, p[1]), (q[0], 0, q[1]), (q[0], -out, q[1]), (p[0], -out, p[1])])


def string(k, length, z, out=0.18, h=0.22, x=0.0):
    """Thin weathered course along a wall."""
    if k.small(out * 2, h, 1e3):
        return
    p = [(0, 0), (out, h * 0.25), (out, h * 0.5), (0, h)]
    for (a, b), (c, d) in zip(p[:-1], p[1:]):
        k.face([(x, -a, z + b), (x + length, -a, z + b), (x + length, -c, z + d), (x, -c, z + d)])
    k.face([(x, -a, z + b) for a, b in p]); k.face([(x + length, -a, z + b) for a, b in p][::-1])


# ---- free-standing Gothic parts ----
def spike(k, a, out, size):
    """Crocket: a small thorn at a that points along out and up."""
    a, out = np.asarray(a, float), np.asarray(out, float)
    s = np.cross(out, (0, 0, 1.0))
    s = s / max(np.linalg.norm(s), 1e-9) * size * 0.42
    tip = a + out * size + (0, 0, size * 0.75)
    lo, hi = a - (0, 0, size * 0.55), a + (0, 0, size * 0.55)
    k.mesh([lo, a + s, hi, a - s, tip], [[1, 0, 4], [2, 1, 4], [3, 2, 4], [0, 3, 4]])


def finial(k, r, h, x=0.0, y=0.0, z=0.0):
    """Knob with a cross-shaped flower at the tip of gables and pinnacles."""
    if k.small(2 * r, 2 * r, h):
        return
    with k.at(x, y, z):
        c = r * 0.38
        k.mesh([(c, 0, 0), (0, c, 0), (-c, 0, 0), (0, -c, 0), (c, 0, h * 0.45), (0, c, h * 0.45), (-c, 0, h * 0.45), (0, -c, h * 0.45)],
               [t for i in range(4) for t in ((i, (i + 1) % 4, (i + 1) % 4 + 4), (i, (i + 1) % 4 + 4, i + 4))])
        k.mesh([(r, 0, h * 0.55), (0, r, h * 0.55), (-r, 0, h * 0.55), (0, -r, h * 0.55), (0, 0, h * 0.32), (0, 0, h * 0.78)], [t for i in range(4) for t in ((i, 4, (i + 1) % 4), (i, (i + 1) % 4, 5))])
        q = r * 0.5
        k.mesh([(q, 0, h * 0.86), (0, q, h * 0.86), (-q, 0, h * 0.86), (0, -q, h * 0.86), (0, 0, h * 0.72), (0, 0, h)], [t for i in range(4) for t in ((i, 4, (i + 1) % 4), (i, (i + 1) % 4, 5))])


def pinnacle(k, w, h, x=0.0, y=0.0, z=0.0, shaft=0.42, crockets=5, yaw=0.0, gablets=True):
    """Square shaft with four gablets and a spire with crockets and finial; h is the whole height."""
    if k.small(w, w, h):
        return
    with k.at(x, y, z, yaw=yaw):
        s = h * shaft
        a = w / 2
        k.box(w, w, s, top=not gablets)
        b = a * 0.80
        top = h * 0.95
        if k.lod == 0 and gablets:
            g = w * 0.95
            for i in range(4):
                with k.at(yaw=90 * i):
                    k.face([(-a * 1.12, -a * 1.12, s - g * 0.25), (a * 1.12, -a * 1.12, s - g * 0.25), (0, -a * 1.12, s + g)])
                    k.face([(a * 1.12, -a * 1.12, s - g * 0.25), (a * 1.12, 0, s - g * 0.25), (0, 0, s + g), (0, -a * 1.12, s + g)])
                    k.face([(-a * 1.12, 0, s - g * 0.25), (-a * 1.12, -a * 1.12, s - g * 0.25), (0, -a * 1.12, s + g), (0, 0, s + g)])
        else:
            b = a
        k.pyramid([(-b, -b), (b, -b), (b, b), (-b, b)], top - s, s)
        if k.lod == 0:
            with k.nocollide():
                for i in range(crockets):
                    t = (i + 0.8) / (crockets + 0.6)
                    r = b * (1 - t)
                    if r * 2 < 0.06:
                        continue
                    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
                        spike(k, (sx * r, sy * r, s + (top - s) * t), (sx * 0.707, sy * 0.707, 0), max(0.09, w * 0.24))
                finial(k, max(0.1, w * 0.26), max(0.3, h * 0.10), z=h * 0.90)


def buttress(k, w, profile, x=0.0):
    """Pier before a wall. profile: [(depth, z), ...] from the ground upwards; the slopes are where depth and height change together."""
    if k.small(w, max(d for d, _ in profile), 1e3):
        return
    a, b = x - w / 2, x + w / 2
    for (d0, z0), (d1, z1) in zip(profile[:-1], profile[1:]):
        if abs(d0 - d1) + abs(z0 - z1) > 1e-6 and max(d0, d1) > 0:
            k.face([(a, -d0, z0), (b, -d0, z0), (b, -d1, z1), (a, -d1, z1)])
    side = [(0, profile[0][1]), *profile, (0, profile[-1][1])]
    side = [q for i, q in enumerate(side) if i == 0 or abs(q[0] - side[i - 1][0]) + abs(q[1] - side[i - 1][1]) > 1e-6]
    k.face([(b, -d, z) for d, z in side][::-1]); k.face([(a, -d, z) for d, z in side])


def gable_coping(k, w, h, z, out=0.35, t=0.35, depth=0.6, x=0.0, crockets=0, size=0.3):
    """Sloping stone edge of a gable in the plane y = 0: width w at height z, tip at z + h; it stands t above the roof and out before the wall."""
    L = math.hypot(w / 2, h)
    for s in (-1, 1):
        foot, tip = np.array([x + s * w / 2, z]), np.array([x, z + h])
        d = (tip - foot) / L
        nrm = np.array([-d[1], d[0]]) * (1 if s < 0 else -1)
        if nrm[1] < 0:
            nrm = -nrm
        f2, t2 = foot + nrm * t, np.array([x, z + h + t * L / (w / 2)])
        def q(p, y):
            return (p[0], y, p[1])
        fr = [q(foot, -out), q(tip, -out), q(t2, -out), q(f2, -out)]
        bk = [q(foot, depth), q(tip, depth), q(t2, depth), q(f2, depth)]
        if s < 0:
            k.face(fr); k.face(bk[::-1]); k.face([fr[3], fr[2], bk[2], bk[3]]); k.face([fr[1], fr[0], bk[0], bk[1]]); k.face([fr[0], fr[3], bk[3], bk[0]])
        else:
            k.face(fr[::-1]); k.face(bk); k.face([fr[2], fr[3], bk[3], bk[2]]); k.face([fr[0], fr[1], bk[1], bk[0]]); k.face([fr[3], fr[0], bk[0], bk[3]])
        if crockets and k.lod == 0:
            with k.nocollide():
                for i in range(crockets):
                    p = f2 + (t2 - f2) * (i + 0.7) / (crockets + 0.4)
                    spike(k, (p[0], (depth - out) / 2, p[1]), (s * 0.8, 0, 0.2), size)


def parapet(k, length, z, h=1.0, step=1.0, w=0.18, x=0.0, foils=4, mat=None):
    """Pierced stone parapet: a plate with a row of foils, on the line y = 0; both faces, coping on top."""
    if k.small(w * 2, h, 1e3):
        return
    n = max(1, round(length / step))
    s = length / n
    body = shapely.box(x, z, x + length, z + h * 0.88)
    if k.lod == 0:
        holes = [Polygon(foil(x + s * (i + 0.5), z + h * 0.46, min(s, h * 0.86) * 0.46, foils, 5)) for i in range(n)]
        body = body.difference(shapely.union_all(holes))
    with k.use(mat or "trim"):
        slab(k, body, -w / 2, w / 2)
        k.box(length + 0.1, w * 1.7, h * 0.14, x + length / 2, 0, z + h * 0.88, bottom=True)


# ---- roofs with a laid pattern ----
def plane_frame(pts):
    """Unit vectors of a sloping plane: u level, v up the slope, n outwards; pts counter-clockwise from outside."""
    p = np.asarray(pts, float)
    n = np.zeros(3)
    for a, b in zip(p, np.roll(p, -1, 0)):
        n += np.cross(a, b)
    n /= np.linalg.norm(n)
    u = np.array([-n[1], n[0], 0.0])
    u /= np.linalg.norm(u)
    return u, np.cross(n, u), n


def on_plane(k, poly, u, v, o, mat, lift=0.0, uv0=(0.0, 0.0)):
    """Shape in the (u, v) coordinates of a plane through o, drawn in space with the material's pattern counted from uv0."""
    n = np.cross(u, v)
    with k.use(mat):
        for p in _parts(poly):
            q, f = _earcut(p)
            k.mesh(o + q[:, :1] * u + q[:, 1:] * v + n * lift, f, uv=q - uv0)


def tiled_roof(k, pts, cell=(1.1, 1.6), field="roof", band="roof_band", far="roof_far", ridge="roof_ridge", white="tile_white", second="tile_blue", green="tile_green",
               eaves=0.5, crown=1.15, chevrons=1.15, center=None, flowers=True, tips=True, details=True, inset=0.0):
    """One plane of the roof of the Matthias Church, eaves first. From below: a red band with white flowers, a row of upright chevrons, the field of diamonds with brown
    outlines (drawn by the shader) whose lower edges carry a V of white and turquoise tiles in turn, a second band of flowers, orange courses at the ridge."""
    p = np.asarray(pts, float)
    u, v, n = plane_frame(p)
    lo = p[np.argmin(p @ v)]
    q = np.column_stack([(p - lo) @ u, (p - lo) @ v])
    area = Polygon(q).buffer(0)
    U0 = (q[:, 0].min() + q[:, 0].max()) / 2 if center is None else float((np.asarray(center, float) - lo) @ u)
    x0, _, x1, H = area.bounds
    if k.lod:
        return on_plane(k, area, u, v, lo, far, uv0=(U0, eaves + chevrons))
    if not details:
        return on_plane(k, area, u, v, lo, field, uv0=(U0, eaves))
    row = lambda a, b: area.intersection(shapely.box(x0 - 1, a, x1 + 1, b))
    top = H - crown
    on_plane(k, row(0, eaves), u, v, lo, band)
    base = eaves + chevrons
    # the lattice of the shader: lines of a diamond pass through the origin of uv, so that a tip of a diamond stands on the upper edge of the chevrons
    on_plane(k, row(eaves, top), u, v, lo, field, uv0=(U0, base))
    on_plane(k, row(top, top + 0.5), u, v, lo, band)
    on_plane(k, row(top + 0.5, H + 1), u, v, lo, ridge)
    safe = area.buffer(-0.04)
    a, b = cell[0] / 2, cell[1] / 2
    pieces = {white: [], second: [], green: []}
    i0, i1 = math.floor((x0 - U0) / a) - 1, math.ceil((x1 - U0) / a) + 1
    if top - base > cell[1] * 0.4:
        for j in range(-1, math.ceil((top - base) / b) + 1):
            for i in range(i0, i1 + 1):
                if (i + j) % 2 == 0:
                    continue                                        # centres of the diamonds of the shader's lattice
                cx, cy = U0 + i * a, base + j * b
                if cy - b * 0.7 < eaves + 0.75 or cy > top - 0.1:
                    continue
                s1, s2 = 0.80, 0.47
                pieces[white if j % 2 else second].append(Polygon([(cx - a * s1, cy), (cx, cy - b * s1), (cx + a * s1, cy), (cx + a * s2, cy), (cx, cy - b * s2), (cx - a * s2, cy)]))
                if tips:
                    pieces[green].append(Polygon([(cx - a * 0.26, cy + b * 0.42), (cx, cy + b * 0.18), (cx + a * 0.26, cy + b * 0.42), (cx, cy + b * 0.66)]))
    if chevrons > 0.5:                                              # upright chevrons over the eaves
        w = cell[0] * 2
        for i in range(math.floor((x0 - U0) / w) - 1, math.ceil((x1 - U0) / w) + 2):
            cx = U0 + (i + 0.5) * w
            for m, s, t in ((white, 0.62, 0.40), (green, 0.95, 0.78)):
                hh, y0 = chevrons * 0.98, eaves + 0.06
                pieces[m].append(Polygon([(cx - w / 2 * s, y0), (cx, y0 + hh * s * 1.1), (cx + w / 2 * s, y0), (cx + w / 2 * t, y0), (cx, y0 + hh * t * 1.1), (cx - w / 2 * t, y0)]))
    if flowers:
        for y in ([eaves * 0.5] if eaves else []) + [top + 0.25]:
            m = max(1, round((x1 - x0) / 0.62))
            for i in range(m):
                cx = x0 + (x1 - x0) * (i + 0.5) / m
                pieces[white].append(Polygon([(cx - 0.21, y), (cx - 0.1, y - 0.16), (cx + 0.1, y - 0.16), (cx + 0.21, y), (cx + 0.1, y + 0.16), (cx - 0.1, y + 0.16)]))
                pieces[green].append(Polygon([(cx + 0.24, y - 0.1), (cx + 0.36, y), (cx + 0.24, y + 0.1)]))
    shapely.prepare(safe)
    with k.nocollide():
        for m, ps in pieces.items():
            corners, faces, count = [], [], 0
            for g in ps:
                if not safe.intersects(g):
                    continue
                for c in _parts(g if safe.contains(g) else g.intersection(safe)):
                    if c.area > 0.004:
                        a_, f_ = _earcut(c)
                        corners.append(a_); faces.append(f_ + count); count += len(a_)
            if count:
                g = np.concatenate(corners)
                with k.use(m):
                    k.mesh(lo + g[:, :1] * u + g[:, 1:] * v + n * 0.025, np.concatenate(faces), uv=g)


def ridge_roll(k, a, b, r=0.16, mat="roof_ridge"):
    """Row of ridge tiles on a hip or ridge."""
    if k.lod == 0:
        with k.use(mat), k.nocollide():
            k.beam(a, b, r * 1.7, r * 1.3, caps=False)


# ---- round towers of the bastion ----
def ring_wall(k, r, z0, z1, n=32, a0=0.0, a1=360.0):
    k.lathe([(r, z0), (r, z1)], n, a0=a0, a1=a1)


def old_lamp(k, x, y, z, h=4.2, power=16, arms=1):
    """Black cast-iron street lamp of the castle district with a six-sided lantern."""
    with k.at(x, y, z):
        if k.lod == 0:
            with k.use("iron"):
                k.lathe([(0.2, 0), (0.2, 0.25), (0.11, 0.45), (0.13, 0.7), (0.06, 0.95), (0.05, h * 0.75), (0.08, h * 0.76), (0.04, h * 0.8), (0.05, h - 0.75)], 6, crease=60)
            with k.use("lantern"), k.nocollide():
                k.lathe([(0.11, h - 0.72), (0.19, h - 0.25)], 6, crease=10)
            with k.use("iron"), k.nocollide():
                k.lathe([(0, h - 0.26), (0.23, h - 0.25), (0.12, h - 0.08), (0, h + 0.1)], 6, crease=20)
        k.lamp(0, 0, h - 0.4, power)


def cross(k, h, mat, x=0.0, y=0.0, z=0.0, arms=1, t=0.09):
    """Iron or stone cross on a gable, facing -y."""
    if k.small(h * 0.6, h * 0.6, h):
        return
    with k.use(mat), k.nocollide(), k.at(x, y, z):
        k.box(t, t, h)
        for i in range(arms):
            w = h * (0.55 - 0.16 * i)
            k.box(w, t, t, z=h * (0.62 + 0.18 * i), bottom=True)


# ---- plain facades ----
def facade(k, p, q, base, top, rows, wall="wall", trim="trim", glass="glass", strings=(), depth=0.22, sills=True, flat=False):
    """Wall from p to q with rows of windows. rows: [(z of the sill, width, height, shape, [places along the wall]), ...]; shape: r rectangle, a round arch, g pointed.
    Level 0 has real openings (unless flat, for courtyards), level 1 flat panes, level 2 none. strings: heights of thin courses."""
    real = k.lod == 0 and not flat
    with k.along(p, q) as L:
        holes = []
        for z, w, h, shape, xs in rows if k.lod < 2 else ():
            for x in xs:
                g = [(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + h), (x - w / 2, z + h)] if shape == "r" else lancet(x, z, w, h, 0.5 if shape == "a" else 0.85, 2)
                with k.use(glass):
                    k.mesh(*_glass(g, depth if real else -0.03), aux=k.rng.random())
                if real:
                    holes.append(g)
                    with k.use(trim):
                        rim(k, g, 0, depth)
                        if sills:
                            k.face([(x - w / 2 - 0.12, -0.12, z), (x + w / 2 + 0.12, -0.12, z), (x + w / 2 + 0.12, 0, z + 0.03), (x - w / 2 - 0.12, 0, z + 0.03)])
                            k.face([(x - w / 2 - 0.12, -0.12, z - 0.14), (x + w / 2 + 0.12, -0.12, z - 0.14), (x + w / 2 + 0.12, -0.12, z), (x - w / 2 - 0.12, -0.12, z)])
        with k.use(wall):
            pierced(k, shapely.box(0, base, L, top), holes)
        with k.use(trim):
            for z in strings:
                string(k, L, z, 0.16, 0.28)


def spread(L, n, margin):
    """n places at even distances along a wall of length L."""
    return [margin + (L - 2 * margin) * (i + 0.5) / n for i in range(n)]


def pairs(xs, d):
    return [x + s * d for x in xs for s in (-1, 1)]


def roof_ring(k, area, z, h, d, mats, flat):
    """Roof over a block with courtyards: from the eaves (height z) the planes rise by h over the distance d on all sides; what is left in the middle is flat.
    mats: [(material, shape of the part of the plan it covers), ...]; flat: material of the top."""
    inner = area.buffer(-d, join_style="mitre")
    edge = area.boundary
    for mat, part in mats:
        for g in _parts(area.difference(inner).intersection(part)):
            v, f = _earcut(shapely.geometry.polygon.orient(g))
            t = np.clip(shapely.distance(shapely.points(v), edge) / d, 0, 1)
            x = np.column_stack([v, z + h * t])
            with k.use(mat):
                for tri in f:
                    k.face(x[tri])
    for g in _parts(inner):
        with k.use(flat):
            k.flat(g, z + h)


def light_weight(shortest=2.8, always=20.0, tolerance=0.2, rounds=2):
    """To be called before export(): the coarse splitting of lit faces and the smaller packing of group 5, and no details below 0.8 m at level 1, which is seen from more than 220 m.
    With the settings of the kit this group's models became 2 to 2.4 times heavier than drawn. Changes the kit in this process only."""
    import kit.kit as kit
    from shared_5 import save_weight
    save_weight(shortest, always, tolerance, rounds)
    kit.MIN_SIZE[1] = 0.8
