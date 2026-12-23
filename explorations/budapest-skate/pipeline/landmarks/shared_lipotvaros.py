"""Parts shared by the landmarks of Lipotvaros (group 1): parliament, szabadsag_ter, palace_of_justice, academy_of_sciences, postal_savings_bank.

All parts are drawn in the frame of a wall as in the kit: x along the wall, -y outside, z up.

stamp(k, part, ...) builds a part once for each level and then only copies it. This saves minutes for a building with thousands of windows and
pinnacles; the triangles are stored all the same. Lights of a part are copied with it, and every copy of a window gets its own random number, so that
the lit windows differ.
"""
import contextlib
import math

import numpy as np
import shapely
from shapely.geometry import Polygon, box as sbox
from shapely.geometry.polygon import orient

import kit.kit
from kit import Kit, arched
from kit.kit import _earcut, _parts


# ---- copies ------------------------------------------------------------------------------------------------------------------------------

def stamp(k, part, *args, **kw):
    """Draws part(k, *args, **kw) in the current frame. It is built once for each level, set of arguments and material.
    `part` must be a function of a module (no closure) and its arguments plain values, because they are the key of the store."""
    store = k.__dict__.setdefault("_stamps", {})
    key = (part.__module__, part.__qualname__, args, tuple(sorted(kw.items())), k.mat)
    if key not in store:
        q = Kit(k.lod)
        q.palette, q.names, q.mat, q._stamps, q.rng = k.palette, k.names, k.mat, store, k.rng
        part(q, *args, **kw)
        store[key] = (tuple(np.concatenate(a) for a in (q.v, q.n, q.uv, q.f, q.m, q.aux, q.solid)) if q.f else None, list(q.lights))
    arrays, lights = store[key]
    for x, y, z, power, channel, ax, ay, _ in lights:
        k._light(x, y, z, power, channel, (ax, ay) if ax or ay else None)
    if arrays is None:
        return
    v, n, uv, f, m, aux, solid = arrays
    R = k.M[:3, :3]
    w = v @ R.T + k.M[:3, 3]
    nn = n @ np.linalg.inv(R)
    nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]
    if np.linalg.det(R) < 0:
        f = f[:, ::-1]
    u, inv = np.unique(aux, return_inverse=True)
    if len(u) > 1:
        r = k.rng.random(len(u))
        r[u == 0] = 0
        aux = r[inv.reshape(-1)]
    k.v.append(w); k.n.append(nn); k.uv.append(uv); k.f.append(f + k.count); k.m.append(m); k.aux.append(aux); k.solid.append(solid & k.collide)
    k.count += len(w)


# ---- raw helpers -------------------------------------------------------------------------------------------------------------------------

def quads(k, q, uv=None):
    """Many four-cornered faces in one call: q [n, 4, 3], counter-clockwise from outside."""
    q = np.asarray(q, float).reshape(-1, 4, 3)
    if len(q):
        i = np.arange(len(q))[:, None] * 4
        k.mesh(q.reshape(-1, 3), np.concatenate([i + [0, 1, 2], i + [0, 2, 3]]), uv=uv)


def tris(k, t):
    """Many triangles in one call: t [n, 3, 3]."""
    t = np.asarray(t, float).reshape(-1, 3, 3)
    if len(t):
        k.mesh(t.reshape(-1, 3), np.arange(len(t) * 3).reshape(-1, 3))


def poly_face(k, poly, y, uv0=(0, 0), aux=0, flip=False):
    """A shape in x, z as one surface in the plane y, looking towards -y (or +y with flip)."""
    for p in _parts(poly):
        v, f = _earcut(p)
        k.mesh(np.column_stack([v[:, 0], np.full(len(v), y), v[:, 1]]), f[:, ::-1] if flip else f, uv=v - uv0, aux=aux)


def rim(k, poly, y0, y1, inside=True):
    """The narrow faces along the edge of a shape in x, z between the planes y0 and y1. inside: seen from within the shape (reveal), else from without."""
    for p in _parts(poly):
        p = orient(p)
        for ring in [p.exterior, *p.interiors]:
            c = np.asarray(ring.coords)
            a, b = c[:-1], c[1:]
            at = lambda s, y: np.column_stack([s[:, 0], np.full(len(s), y), s[:, 1]])
            q = np.stack([at(a, y0), at(b, y0), at(b, y1), at(a, y1)], 1)
            quads(k, q if inside else q[:, ::-1])


def sweep(k, profile, path, closed=False, z=0.0):
    """k.sweep with end caps that look outwards (those of the kit look into the moulding)."""
    Kit.sweep(k, profile, path, closed, z, caps=False)
    if closed or len(profile) < 3 or k.small(np.ptp([p[0] for p in profile]), np.ptp([p[1] for p in profile]), 1e3):
        return
    for (x0, y0), (x1, y1), turn in ((path[0], path[1], 1), (path[-1], path[-2], -1)):
        L = math.hypot(x1 - x0, y1 - y0) * turn
        ox, oy = (y1 - y0) / L, -(x1 - x0) / L                        # to the right of the path
        k.face([(x0 + ox * o, y0 + oy * o, z + u) for o, u in profile][::turn])


def far_windows(k, openings):
    """Level 2 only: windows that are too small to be holes in the wall, as dark rectangles on it (a wall without any looks blank from the other bank)."""
    if k.lod == 2:
        with k.use("glass"):
            for x0, z0, x1, z1 in (o[0].bounds for o in openings):
                k.face([(x0, -0.06, z0), (x1, -0.06, z0), (x1, -0.06, z1), (x0, -0.06, z1)])


def cornice(k, path, *args, **kw):
    """k.cornice with the end caps of sweep()."""
    k.sweep = lambda *a: sweep(k, *a)
    k.cornice(path, *args, **kw)
    del k.sweep


def ogive(x, z, w, h, rise, fill="window", n=5):
    """Opening with a pointed head of any steepness: sill z, width w, whole height h, rise of the arch (at least w / 2)."""
    a = w / 2
    rise = max(rise, a * 1.0001)
    R, s = (a * a + rise * rise) / (2 * a), z + h - rise
    t = np.linspace(0, math.asin(min(1, rise / R)), n + 1)
    right = [(x + a - R + R * math.cos(q), s + R * math.sin(q)) for q in t]
    left = [(2 * x - p, q) for p, q in right[::-1]]
    return Polygon([(x - a, z), (x + a, z), *right, *left[1:]]).buffer(0), fill


def quatrefoil(x, z, r, lobes=4, n=3, turn=0.0):
    """Outline of a foil with round lobes: radius r over all."""
    b, pts = r * 0.52, []
    for i in range(lobes):
        a = 2 * math.pi * i / lobes + turn
        for t in np.linspace(-1.25, 1.25, n):
            pts.append((x + (r - b) * math.cos(a) + b * math.cos(a + t), z + (r - b) * math.sin(a) + b * math.sin(a + t)))
    return Polygon(pts).buffer(0)


def gate_rim(k, poly, y0, y1):
    """Reveal of a gate or an arch that stands on the floor: all edges but the lowest one. With y1 < y0 it is the outer edge of a moulding."""
    p = orient(poly)
    c = np.asarray(p.exterior.coords)
    a, b = c[:-1], c[1:]
    keep = ~((np.abs(a[:, 1] - b[:, 1]) < 1e-6) & (a[:, 1] < p.bounds[1] + 1e-6))
    at = lambda s, y: np.column_stack([s[:, 0], np.full(len(s), y), s[:, 1]])
    quads(k, np.stack([at(a, y0), at(b, y0), at(b, y1), at(a, y1)], 1)[keep])                 # y1 < y0 turns the faces outwards


def panel(k, w, h, ops=(), depth=0.35, glass="glass", x=0.0, z=0.0, outline=None, reveal=None, door="door", back=None, flat=0.07):
    """Wall with openings like k.wall, with these differences: "open" is a gate that stands on the floor (reveal without a sill, `back` deep);
    "cut" leaves a hole without reveal at level 0 (tracery() or the caller fills it). At the coarser levels windows and doors are surfaces just in front
    of a whole wall; only gates stay open."""
    poly = outline if isinstance(outline, shapely.Geometry) else Polygon(outline) if outline is not None else sbox(x, z, x + w, z + h)
    gates = [p for p, fill in ops if fill == "open"]
    holes = gates + [p for p, fill in ops if fill == "cut" and k.lod == 0]
    if holes:
        poly = poly.difference(shapely.union_all(holes))
    rest = [o for o in ops if o[1] not in ("open", "cut")] if k.lod == 0 else []
    for part in _parts(poly):
        k.wall(w, h, rest, depth, x, z, outline=part, glass=glass, reveal=reveal, door=door)
    if k.lod < 2:
        for p in gates:
            with k.use(reveal) if reveal else contextlib.nullcontext():
                gate_rim(k, p, 0, back or depth)
    if k.lod == 0:
        return
    for p, fill in ops:
        if fill in ("window", "door") and (k.lod == 1 and p.area > 0.25 or p.area > 6):
            q = p.simplify(0.18 if k.lod == 1 else 0.6)
            with k.use(glass if fill == "window" else door):
                poly_face(k, q, -flat, uv0=q.bounds[:2], aux=k.rng.random() if fill == "window" else 0)


def hood(k, op, w=0.16, d=0.09, mat=None, foot=None):
    """Moulding around an opening (front and outer side); foot: height where it begins, by default the sill."""
    if k.lod:
        return
    p = op[0] if isinstance(op, tuple) else op
    x0, z0, x1, z1 = p.bounds
    foot = z0 if foot is None else foot
    clip = sbox(x0 - 2 * w, foot, x1 + 2 * w, z1 + 3 * w)
    out = p.buffer(w, join_style="mitre", mitre_limit=2).simplify(0.01).intersection(clip)
    with k.use(mat) if mat else contextlib.nullcontext():
        poly_face(k, out.difference(p), -d)
        gate_rim(k, out, 0, -d)
        if d >= 0.1:                                                 # inner side; of a thin moulding nobody sees that it is missing
            gate_rim(k, p.simplify(0.02).intersection(clip), -d, 0)
        quads(k, [[(a, 0, foot), (b, 0, foot), (b, -d, foot), (a, -d, foot)] for a, b in ((x0 - w, x0), (x1, x1 + w))])


def plate2(k, poly, y0, y1, back=False):
    """A shape in x, z that stands out from y1 to y0 (front): front face, edge and, if wanted, the back."""
    poly_face(k, poly, y0)
    rim(k, poly, y0, y1, inside=False)
    if back:
        poly_face(k, poly, y1, flip=True)


def tracery(k, outer, lights, y0=0.0, y1=0.28, y2=0.42, mat="trim", glass="glass", rims=True):
    """Stone tracery in a deep opening. outer: the opening in the wall (give it to panel() as "cut"), its reveal reaches from y0 to y1; lights: the glazed shapes.
    rims=False: the glass lies 2 cm behind the stone without reveals of its own (windows high above the ground)."""
    outer = outer[0] if isinstance(outer, tuple) else outer
    lights = [(q[0] if isinstance(q, tuple) else q).intersection(outer.buffer(-0.03)) for q in lights]
    if k.lod:
        if k.lod == 1:
            a = k.rng.random()
            with k.use(glass):
                for q in lights:
                    poly_face(k, q.simplify(0.2), y0 - 0.07, uv0=outer.bounds[:2], aux=a)
        return
    rim(k, outer, y0, y1)
    with k.use(mat):
        poly_face(k, outer.difference(shapely.union_all(lights)), y1)
        if rims:
            for q in lights:
                rim(k, q, y1, y2)
        else:
            y2 = y1 + 0.02
    with k.use(glass):
        a = k.rng.random()
        for q in lights:
            poly_face(k, q, y2, uv0=outer.bounds[:2], aux=a)


def colonnette(k, x, y, z, h, r, n=6):
    """Slim shaft with base and capital."""
    if not k.small(3 * r, 3 * r, h):
        k.lathe([(r * 1.7, 0), (r, r * 2), (r, h - r * 3.4), (r * 1.95, h)], n if k.lod == 0 else 7, x, y, z, crease=50)


def slab_yz(k, x, w, poly):
    """A shape given by (metres in front of the wall, height), as thick as w, centred on x: buttresses, brackets, cheeks of stairs."""
    with k.at(x - w / 2, 0, 0, yaw=-90):
        k.plate(poly if isinstance(poly, shapely.Geometry) else Polygon(poly).buffer(0), w)


def buttress(k, x, w, stages, z0=0.0, slope=1.4):
    """Pier in steps: stages ((top, depth), ...) from bottom to top; each step ends in a small drip and a sloping top."""
    if k.small(w, stages[0][1], stages[-1][0]):
        return
    if k.lod == 2:
        return k.box(w, stages[0][1], stages[-1][0] - z0, x, -stages[0][1] / 2, z0)
    p, e, foot = [(0, z0)], 0.06 if k.lod == 0 else 0, z0
    for i, (top, d) in enumerate(stages):
        nxt = stages[i + 1][1] if i + 1 < len(stages) else 0
        p += [(d, foot), (d, top)]
        if e:
            p += [(d + e, top), (d + e, top + 0.12)]
        foot = top + (0.12 if e else 0) + (d - nxt) * slope
        p.append((nxt, foot))
    q = [p[0]]
    for a in p[1:]:
        if math.hypot(a[0] - q[-1][0], a[1] - q[-1][1]) > 1e-6:
            q.append(a)
    slab_yz(k, x, w, q)


# ---- gothic ornament ---------------------------------------------------------------------------------------------------------------------

def _crockets(k, a, b, n, size, out):
    """n leaves along an edge from a to b (points in space), each a small fin with two sides; out: direction in which they stick out."""
    a, b, out = np.asarray(a, float), np.asarray(b, float), np.asarray(out, float)
    out = out / np.linalg.norm(out)
    d = (b - a) / np.linalg.norm(b - a)
    side = np.cross(d, out)
    side /= np.linalg.norm(side)
    c = a + (b - a) * ((np.arange(n) + 0.6) / n)[:, None]
    tip, lo, hi = c + out * size + d * size * 0.75, c - d * size * 0.5, c + d * size * 0.45
    t = []
    for s in (-1, 1):                                                 # the foot is thicker than the tip
        t.append(np.stack([lo + side * s * size * 0.07, tip, hi + side * s * size * 0.07] if s < 0 else [lo + side * s * size * 0.07, hi + side * s * size * 0.07, tip], 1))
    tris(k, np.concatenate(t))


def pinnacle(k, w=0.45, h=3.2, rows=4, shaft=0.4):
    """Square pinnacle on z = 0 with four little gables, crockets and a finial. w: width of the shaft, h: height over all, shaft: share of the shaft."""
    if k.lod == 2 or k.lod == 1 and w < 0.3:
        return
    s, a = h * shaft, w / 2
    if k.lod == 1:
        k.box(w, w, s, top=False)
        k.pyramid([(-a * 1.1, -a * 1.1), (a * 1.1, -a * 1.1), (a * 1.1, a * 1.1), (-a * 1.1, a * 1.1)], h - s, s)
        return
    k.box(w, w, s, top=False)
    g, b, e = h * 0.13, a * 1.22, s - h * 0.02
    for i in range(4):                                                # crossing gables
        with k.at(yaw=90 * i):
            tris(k, [[(-b, -b, e), (b, -b, e), (0, -b, e + g)], [(-b, -b, e), (0, -b, e + g), (0, 0, e + g)], [(0, -b, e + g), (b, -b, e), (0, 0, e + g)]])
    r, top, foot = a * 0.92, h * 0.94, s + g * 0.25
    k.pyramid([(-r, -r), (r, -r), (r, r), (-r, r)], top - foot, foot)
    R = r * math.sqrt(2)
    for i in range(4):
        c, d = math.cos(math.radians(45 + 90 * i)), math.sin(math.radians(45 + 90 * i))
        _crockets(k, (c * R * 0.82, d * R * 0.82, foot + (top - foot) * 0.18), (c * R * 0.12, d * R * 0.12, foot + (top - foot) * 0.88), rows, max(0.055, w * 0.24), (c, d, 0.25))
    f = w * 0.3
    k.lathe([(0, top - f * 0.9), (f, top), (0, h)], 4, crease=20)


def half_pinnacle(k, w=0.45, h=3.2, rows=4, shaft=0.45):
    """Pinnacle carved on a wall: like pinnacle(), but only what stands in front of the plane y = 0."""
    if k.lod == 2 or k.lod == 1 and w < 0.3:
        return
    s, a = h * shaft, w / 2
    top = h * 0.94
    quads(k, [[(-a, -a, 0), (a, -a, 0), (a, -a, s), (-a, -a, s)], [(a, -a, 0), (a, 0, 0), (a, 0, s), (a, -a, s)], [(-a, 0, 0), (-a, -a, 0), (-a, -a, s), (-a, 0, s)]])
    b, g, r = a * 1.25, h * 0.13, a * 0.92
    if k.lod == 0:
        tris(k, [[(-b, -b, s), (b, -b, s), (0, -b, s + g)], [(0, -b, s + g), (b, -b, s), (0, 0, s + g)], [(-b, -b, s), (0, -b, s + g), (0, 0, s + g)], [(b, -b, s), (-b, -b, s), (0, 0, s)]])
    tris(k, [[(-r, -r, s), (r, -r, s), (0, 0, top)], [(r, -r, s), (r, 0, s), (0, 0, top)], [(-r, 0, s), (-r, -r, s), (0, 0, top)]])
    if k.lod == 0:
        for d in (-1, 1):
            _crockets(k, (d * r * 0.82, -r * 0.82, s + (top - s) * 0.18), (d * r * 0.12, -r * 0.12, s + (top - s) * 0.88), rows, max(0.055, w * 0.24), (d, -1, 0.35))
        f = w * 0.3
        k.pyramid([(-f, -f), (f, -f), (f, f), (-f, f)], h - top + f, top - f * 0.3)


def finial(k, r=0.12, h=0.6):
    """Flower on top of a gable."""
    if k.lod == 0:
        k.lathe([(r * 0.4, 0), (r * 0.4, h * 0.3), (r * 1.3, h * 0.55), (0, h)], 4, crease=20)


def coping(k, a, b, w=0.3, d=0.4, y=0.0, crockets=0, size=0.18):
    """Sloping cover of a gable from a (foot) to b (top), given as (x, z); it lies on the edge, d thick across the wall, its middle in the plane y."""
    (ax, az), (bx, bz) = a, b
    L = math.hypot(bx - ax, bz - az)
    nx, nz = -(bz - az) / L, (bx - ax) / L
    if nz < 0:
        nx, nz = -nx, -nz
    if k.lod < 2 and not k.small(w, d, L):
        k.beam((ax + nx * w / 2, y, az + nz * w / 2), (bx + nx * w / 2, y, bz + nz * w / 2), d, w, up=(nx, 0, nz))
    if crockets and k.lod == 0:
        _crockets(k, (ax + nx * w, y, az + nz * w), (bx + nx * w, y, bz + nz * w), crockets, size, (nx, 0, nz))


def gablet(k, w, h, mat="trim", d=0.12, crockets=4, y=0.0, back=False):
    """Small flat gable in front of a wall, foot at z = 0 (over windows and doors). Without crockets it is only a plate."""
    if k.lod == 2 or k.small(w, h, 1e3):
        return
    t = Polygon([(-w / 2, 0), (w / 2, 0), (0, h)])
    with k.use(mat):
        plate2(k, t, y - d, y, back)
        if k.lod == 0 and crockets:
            for s in (-1, 1):
                coping(k, (s * w / 2, 0), (0, h), 0.13, d + 0.16, y - d / 2 - 0.04, crockets, 0.13)
            with k.at(0, y - d / 2, h + 0.1):
                finial(k, 0.12, 0.55)


def shield(k, x, z, s=0.55):
    """Coat of arms on a wall."""
    if k.lod == 0:
        plate2(k, Polygon([(x - s * 0.42, z + s * 0.5), (x - s * 0.42, z - s * 0.12), (x - s * 0.25, z - s * 0.42), (x, z - s * 0.6), (x + s * 0.25, z - s * 0.42),
                           (x + s * 0.42, z - s * 0.12), (x + s * 0.42, z + s * 0.5)]), -0.07, 0)


def corbels(k, L, z, h=0.3, w=0.24, d=0.2, step=0.7):
    """Row of small brackets under a cornice, from x = -L / 2 to L / 2: front, sides and underside."""
    if k.lod:
        return
    n, q = max(1, int(L / step)), []
    for c in (np.arange(n) + 0.5) * L / n - L / 2:
        a, b = c - w / 2, c + w / 2
        q += [[(a, -d, z), (b, -d, z), (b, -d, z + h), (a, -d, z + h)], [(b, -d, z), (b, 0, z), (b, 0, z + h), (b, -d, z + h)],
              [(a, 0, z), (a, -d, z), (a, -d, z + h), (a, 0, z + h)], [(a, 0, z), (b, 0, z), (b, -d, z), (a, -d, z)]]
    quads(k, q)


def _baluster_rows(x, r, h, z, y, sides=4, simple=False):
    """Faces of balusters at the places x. sides: 4, 3, or 2 for the front half only (in front of a wall)."""
    q = []
    turns = {4: [(0, 90), (90, 180), (180, 270), (270, 360)], 3: [(-150, -30), (-30, 90), (90, 210)], 2: [(180, 270), (270, 360)]}[sides]
    for c in x:
        for z0, z1, r0, r1 in (((0.18, 0.85, r * 1.05, r * 0.6),) if simple else ((0.18, 0.49, r * 0.58, r), (0.49, 0.85, r, r * 0.48))):
            for a, b in np.radians(turns):
                q.append([(c + r0 * math.cos(a), y + r0 * math.sin(a), z + h * z0), (c + r0 * math.cos(b), y + r0 * math.sin(b), z + h * z0),
                          (c + r1 * math.cos(b), y + r1 * math.sin(b), z + h * z1), (c + r1 * math.cos(a), y + r1 * math.sin(a), z + h * z1)])
    return q


def relief_balustrade(k, L, z=0.0, h=0.95, d=0.2, step=0.34, mat="trim", dark="shade"):
    """Balustrade in front of a wall (as under the windows of a main floor), centred on x."""
    if k.small(d * 1.4, h, 1e3):
        return
    with k.use(mat):
        if k.lod:
            return k.box(L, d, h, 0, -d / 2, z)
        k.box(L, d, h * 0.2, 0, -d / 2, z); k.box(L, d * 1.15, h * 0.17, 0, -d * 0.57, z + h * 0.83, bottom=True)
        for s in (-1, 1):
            k.box(0.26, d * 1.1, h * 0.66, s * (L / 2 - 0.13), -d * 0.55, z + h * 0.18, top=False)
        n = max(1, int((L - 0.6) / step))
        quads(k, _baluster_rows((np.arange(n) + 0.5) * (L - 0.56) / n - (L - 0.56) / 2, step * 0.27, h, z, -d * 0.45, 2, True))
    with k.use(dark):
        k.face([(-L / 2 + 0.2, -0.015, z + h * 0.2), (L / 2 - 0.2, -0.015, z + h * 0.2), (L / 2 - 0.2, -0.015, z + h * 0.83), (-L / 2 + 0.2, -0.015, z + h * 0.83)])


def balusters(k, L, h=1.0, step=0.36, w=0.3, post=0.0, simple=False):
    """Free balustrade from x = 0 to L on y = 0, lighter than k.balustrade: the balusters have four sides (simple: three sides and no belly, high up on a building).
    post: distance of the pillars, 0 = only at the ends."""
    if k.small(w, h, 1e3):
        return
    if k.lod:
        return k.box(L, w * 0.8, h, L / 2)
    k.box(L, w, h * 0.18, L / 2); k.box(L, w * 1.08, h * 0.15, L / 2, 0, h * 0.85, bottom=True)
    m = max(1, round(L / post)) if post else 1
    for i in range(m + 1):
        k.box(w * 1.15, w * 1.15, h * 0.7, L * i / m, 0, h * 0.16, top=False)
    n = max(1, int(L / step))
    x = L * (np.arange(n) + 0.5) / n
    near = np.abs(x[:, None] - L * np.arange(m + 1) / m).min(1)
    quads(k, _baluster_rows(x[near > 0.22], step * 0.27, h, 0, 0, 3 if simple else 4, simple))


def balustrade_path(k, path, z=0.0, h=1.0, post=2.6, closed=False):
    """Free balustrade along a level path."""
    P = list(path) + ([path[0]] if closed else [])
    for a, b in zip(P[:-1], P[1:]):
        with k.along(a, b, z) as L:
            stamp(k, balusters, round(L, 3), h, post=post)


def quatre_parapet(k, L, n, h=0.8, t=0.22, dark="shade"):
    """Parapet with a row of n quatrefoils (dark shapes on the front), centred on x and on y."""
    if k.small(t * 1.3, h, 1e3):
        return
    k.box(L, t, h * 0.86, top=False); k.box(L, t * 1.4, h * 0.14, 0, 0, h * 0.86, bottom=k.lod == 0)
    if k.lod:
        return
    r = min(h * 0.33, L / n * 0.43)
    with k.use(dark):
        for i in range(n):
            q = quatrefoil(-L / 2 + L * (i + 0.5) / n, h * 0.46, r, n=2)
            poly_face(k, q, -t / 2 - 0.012)


def gallery(k, L, n, h=2.4, t=0.34, crest=True, round_=False):
    """Parapet as an open arcade of n arches with a crest of little gables, centred on x and on y."""
    if k.small(t, h, 1e3):
        return
    if k.lod:
        k.box(L, t, h * 0.94)
        with k.use("shade"):
            k.face([(-L / 2 + 0.25, -t / 2 - 0.07, h * 0.13), (L / 2 - 0.25, -t / 2 - 0.07, h * 0.13), (L / 2 - 0.25, -t / 2 - 0.07, h * 0.68), (-L / 2 + 0.25, -t / 2 - 0.07, h * 0.68)])
        return
    s, z0, z1 = L / n, h * 0.1, h * 0.88
    w, at = s * 0.74, lambda i: -L / 2 + s * i
    ops = [arched(at(i + 0.5), z0, w, h * 0.62, n=4)[0] if round_ else ogive(at(i + 0.5), z0, w, h * 0.64, w * 0.62, n=2)[0] for i in range(n)]
    p = sbox(-L / 2, z0, L / 2, z1)
    if crest:
        p = shapely.union_all([p] + [Polygon([(at(i), z1 - 0.01), (at(i + 1), z1 - 0.01), (at(i + 0.5), h * 1.02)]) for i in range(n)])
    p = p.difference(shapely.union_all(ops))
    poly_face(k, p, -t / 2); poly_face(k, p, t / 2, flip=True)
    for o in ops:
        rim(k, o, -t / 2, t / 2)
    if crest:
        top = [(at(i / 2), z1 if i % 2 == 0 else h * 1.02) for i in range(2 * n + 1)]
        quads(k, [[(a[0], -t / 2, a[1]), (b[0], -t / 2, b[1]), (b[0], t / 2, b[1]), (a[0], t / 2, a[1])] for a, b in zip(top[:-1], top[1:])])
    k.box(L, t * 1.25, z0, bottom=True)
    if not crest:
        k.box(L, t * 1.2, h * 0.1, 0, 0, z1, bottom=True)


def cresting(k, path, z, h=1.0, mat="cresting", closed=False, posts=0.0):
    """Iron cresting on the edge of a roof: one thin surface with the lattice pattern, seen from both sides, and slim posts."""
    if k.lod == 2 or h * k._scale() < k.min:
        return
    P = list(path) + ([path[0]] if closed else [])
    with k.nocollide():
        for a, b in zip(P[:-1], P[1:]):
            with k.along(a, b, z) as L:
                with k.use(mat):
                    k.face([(0, 0, 0), (L, 0, 0), (L, 0, h), (0, 0, h)]); k.face([(L, 0.02, 0), (0, 0.02, 0), (0, 0.02, h), (L, 0.02, h)])
                if posts and k.lod == 0:
                    n = max(1, round(L / posts))
                    with k.use("iron"):
                        for i in range(n):
                            k.box(0.06, 0.06, h * 1.25, L * i / n, 0, 0, top=False)


def ngon(n, r, turn=0.0):
    """Corners of a regular polygon with radius r; without turn one side looks towards -y."""
    a = [2 * math.pi * (i + 0.5) / n - math.pi / 2 + math.radians(turn) for i in range(n)]
    return [(r * math.cos(t), r * math.sin(t)) for t in a]


def spire(k, r, h, rows=9, size=0.2, n=8):
    """Slender pyramid with n flat sides and crockets on its edges, foot at z = 0."""
    c = ngon(n if k.lod < 2 else 4, r)
    k.pyramid(c, h)
    if rows and k.lod == 0:
        for x, y in c:
            _crockets(k, (x * 0.97, y * 0.97, h * 0.03), (x * 0.16, y * 0.16, h * 0.87), rows, size, (x, y, 0.2 * r))


def flagpole(k, h, colours, flag=(2.6, 1.5), wave=0.18):
    """Pole on z = 0 with a flag of level bands that blows towards +x."""
    with k.nocollide():
        with k.use("iron"):
            k.cylinder(0.09, h, n=6, r1=0.04)
        if k.lod == 2:
            return
        n, (w, t), m = 6 if k.lod == 0 else 2, flag, len(colours)
        X = np.linspace(0.05, w, n + 1)
        Y, dz = wave * np.sin(X * 3.2) * X / w * 1.6, -0.12 * X
        for i, c in enumerate(colours):
            z0, z1 = h - 0.15 - t * (i + 1) / m, h - 0.15 - t * i / m
            q = [[(X[j], Y[j], z0 + dz[j]), (X[j + 1], Y[j + 1], z0 + dz[j + 1]), (X[j + 1], Y[j + 1], z1 + dz[j + 1]), (X[j], Y[j], z1 + dz[j])] for j in range(n)]
            with k.use(c):
                quads(k, q); quads(k, [[(a, b + 0.03, c) for a, b, c in s[::-1]] for s in q])


def street_lamp(k, h=4.2):
    """Old street lamp with a glass lantern, standing on z = 0; it gives light."""
    with k.use("iron"):
        k.lathe([(0.24, 0), (0.24, 0.35), (0.13, 0.55), (0.1, 1.0), (0.06, h * 0.75), (0.11, h * 0.78)], 8, crease=40)
        k.lathe([(0.27, h - 0.12), (0.06, h + 0.14), (0.02, h + 0.4)], 6, crease=20)
    with k.use("lamp"):
        k.lathe([(0.12, h * 0.78), (0.24, h - 0.12)], 6, crease=20)
    k.lamp(0, 0, h - 0.4, 9)


# ---- writing the file ---------------------------------------------------------------------------------------------------------------------

PAVEMENT = 0.12                                                      # the game lays pavements this much above the levelled ground (kerbs.PAVEMENT): a pad at z = -PAVEMENT gives a pavement at z = 0
REFINE = [(4.0, 26.0, 0.2, 2), (10.0, 50.0, 0.25, 1), None]          # splitting of faces for the light, see kit.kit.REFINE: the parts are small already
HIDDEN = 4.0                                                         # only faces with edges shorter than this are tested
LIGHT_STEP = 5 / 255                                                 # steps in which the light is stored; finer ones are the noise of the 64 rays and cost bytes


def drop_hidden(k):
    """Removes faces that nobody can see: backs of boxes inside a wall, ends of columns, parts of a stone inside another one. A face is hidden if no sky, no ground
    and nothing farther away than 6 m is seen from seven points on it. Large faces always stay."""
    v, n, uv, aux, f, m, s = k.arrays()
    p = v[f]
    edge = np.linalg.norm(p - np.roll(p, 1, 1), axis=2).max(1)
    normal = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    keep = edge >= HIDDEN
    a, b = 0.04, 0.44
    corner = np.array([[1 / 3] * 3, [1 - 2 * a, a, a], [a, 1 - 2 * a, a], [a, a, 1 - 2 * a], [b, b, 1 - 2 * b], [b, 1 - 2 * b, b], [1 - 2 * b, b, b]])
    for rays in (6, 40):                                             # most faces are seen by the first few rays, the others are looked at again
        small = np.flatnonzero(~keep)
        points = np.einsum("ab,fbc->fac", corner, p[small]).reshape(-1, 3)
        sky = kit.kit.bake(np.concatenate([v, points]), np.concatenate([n, np.repeat(normal[small], len(corner), 0)]), f, m, k.palette, [], rays, 2, len(v))[:, 0]
        keep[small] = sky.reshape(-1, len(corner)).max(1) > 0
    print(f"level {k.lod}: {len(f)} faces, {(~keep).sum()} of them hidden")
    n = n + (0.001, 0.0007, 0.0005)                                   # two opposite normals at the ends of an edge would have no mean
    n /= np.linalg.norm(n, axis=1)[:, None]
    k.v, k.n, k.uv, k.aux, k.f, k.m, k.solid = [v], [n], [uv], [aux], [f[keep]], [m[keep]], [s[keep]]


def write(name, build, **kw):
    """kit.export for this group: without hidden faces, and each pair of place and normal gets its light only once, so that faces can share their corners."""
    plain = kit.kit.bake

    def lean(k):
        build(k)
        if k.lod < 2:
            drop_hidden(k)

    def bake(v, n, f, m, palette, lights, rays, threads=2, first=0):
        scene = len(v) if first == 0 else first
        key = np.round(np.column_stack([v[first:] * 100, n[first:] * 50])).astype(np.int64)
        _, i, back = np.unique(key, axis=0, return_index=True, return_inverse=True)
        i = i + first
        light = plain(np.concatenate([v[:scene], v[i]]), np.concatenate([n[:scene], n[i]]), f, m, palette, lights, rays, threads, scene)
        step = lambda a: np.round(a / LIGHT_STEP) * LIGHT_STEP
        light = np.column_stack([step(light[:, 0]), 4 * step(np.sqrt(np.clip(light[:, 1:] / 4, 0, 1))) ** 2])    # lamps are stored as square roots
        return light[back.reshape(-1)]

    kit.kit.REFINE, kit.kit.bake = REFINE, bake
    kit.export(name, lean, rays=(64, 32, 24), **kw)
