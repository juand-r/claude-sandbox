"""Details near the eye for the well-known buildings of the theatre and synagogue quarter: window frames, wrought iron, garlands of fruit, rows of eggs, swellings, leaves, figures.

All functions take the kit `k` first and draw in its current frame. "Wall frame" means: x along the wall, z up, the outside is -y, the wall face lies in y = 0.
Everything here belongs to level 0 alone: at the far levels the shader draws the frames of the windows (materials with the pattern "panes"), and ornament is left out.

Two glass materials per window colour: one for level 0 whose pattern has no bars (NO_BARS), because real bars stand before it, and one for the far levels with bars in the colour of the paint; pane() picks.
"""
import contextlib
import math

import numpy as np
import shapely
from shapely.geometry import LineString
from shapely.geometry.polygon import orient

from kit.kit import _earcut, _parts
from landmarks import shared_group8 as s8

NO_BARS = dict(pattern="panes", size=(9.0, 9.0), line=0.0)            # the pattern stays "panes", so that the shader knows the size of the window and hangs its curtains inside


def glass(k, name, color="#252b30", paint="#e4e0d6", size=(0.7, 1.2), line=0.1, lit=0.5, rough=0.1):
    """The two materials of a window: `name` for level 0 (real frames stand before it) and `name`_far with painted bars."""
    k.material(name, color, rough=rough, kind="window", color2=paint, lit=lit, **NO_BARS)
    k.material(name + "_far", color, rough=rough, kind="window", color2=paint, lit=lit, pattern="panes", size=size, line=line)


def pane(k, name):
    """Name of the glass for the present level."""
    return name if k.lod == 0 else name + "_far"


def casement(k, op, y, paint, posts=(0.5,), rails=(), w=0.075, bar=0.055, out=0.07, whole_head=False, sides=True):
    """Painted frame with real bars before the glass of one opening. Wall frame; the glass lies in the plane y, the front of the wood `out` metres before it.
    op: outline or (outline, fill); posts: places of the upright bars in shares of the width; rails: heights of the level bars in metres over the foot of the opening, each alone or as (height, width);
    whole_head: no upright above the highest rail. sides: inner edges of the wood (away for windows high above the street)."""
    if k.lod:
        return
    p = orient(op[0] if isinstance(op, tuple) else op)
    x0, z0, x1, z1 = p.bounds
    rails = [r if isinstance(r, tuple) else (r, bar) for r in rails]
    top = z0 + max(r[0] for r in rails) if rails and whole_head else z1 + 1
    wood = [shapely.box(x0 + (x1 - x0) * s - bar / 2, z0 - 1, x0 + (x1 - x0) * s + bar / 2, top) for s in posts] + [shapely.box(x0 - 1, z0 + h - b / 2, x1 + 1, z0 + h + b / 2) for h, b in rails]
    panes_ = p.buffer(-w, join_style="mitre").difference(shapely.union_all(wood)) if wood else p.buffer(-w, join_style="mitre")
    lattice(k, p, panes_, y, out, paint, sides)


def lattice(k, outline, holes, y, out, paint, sides=True):
    """Flat board `outline` with `holes`, its front `out` metres before the plane y; the edges of the holes reach back to y."""
    if k.lod:
        return
    with k.use(paint), k.nocollide():
        for g in _parts(outline.difference(holes)):
            v, f = _earcut(orient(g))
            k.mesh(np.column_stack([v[:, 0], np.full(len(v), y - out), v[:, 1]]), f, uv=v)
        if sides:
            for g in _parts(holes):
                c = np.asarray(orient(g).exterior.coords)
                for a, b in zip(c[:-1], c[1:]):
                    if abs(a[0] - b[0]) + abs(a[1] - b[1]) > 1e-4:
                        k.face([[a[0], y - out, a[1]], [b[0], y - out, b[1]], [b[0], y, b[1]], [a[0], y, a[1]]])


# ---- walls without streaks ------------------------------------------------------------------------------------------------------------------

def calm_wall(k, whole, groups, covered, material, depth, top=0.45, foot=0.0, glass="glass", more=()):
    """Wall with openings whose large plain parts show no dark streaks at dusk. The light is baked for each corner: a corner under a ledge or behind a frame is dark, and its dark runs across the whole
    triangle. Here the openings with their frames are pieces of their own (groups: [(outline with the frame, [openings]), ...], a third entry names another material), raised parts stay free (covered), and the zones under the upper ledge
    (top, metres) and over the lower one (foot) are pieces of their own too, so that their dark stays there. more: further heights at which the plain wall is cut."""
    pieces = []
    for shape, openings, *own in groups:
        piece = shape.buffer(0.08, join_style="mitre").intersection(whole).difference(shapely.union_all(pieces))
        with k.use(own[0] if own else material):
            k.wall(1, 1, openings, depth, outline=piece, glass=glass)
        pieces.append(piece)
    x0, z0, x1, z1 = whole.bounds
    hidden = [g.buffer(-0.02) for g in covered]                        # nobody sees the wall behind a raised part
    rest = whole.difference(shapely.union_all(pieces + hidden))
    cuts = sorted({z0, z1, *([z1 - top] if top else []), *([z0 + foot] if foot else []), *more})
    with k.use(material):
        for a, b in zip(cuts[:-1], cuts[1:]):
            for g in _parts(rest.intersection(shapely.box(x0, a, x1, b))):
                v, f = _earcut(orient(g))
                k.mesh(np.column_stack([v[:, 0], np.zeros(len(v)), v[:, 1]]), f, uv=v)


# ---- iron --------------------------------------------------------------------------------------------------------------------------------

def spiral(cx, cz, r0, r1, a0, a1, n=10):
    """Points (x, z) of a curl round (cx, cz): from radius r0 at the angle a0 to r1 at a1 (degrees)."""
    t = np.linspace(0, 1, n + 1)
    r, a = r0 + (r1 - r0) * t, np.radians(a0 + (a1 - a0) * t)
    return list(zip(cx + r * np.cos(a), cz + r * np.sin(a)))


def ribbon(k, line, w=0.03, y=0.0, slope=None):
    """Flat band of iron along a line, seen from both sides (4 triangles for each piece). The line holds points (x, z) in the plane y of the wall frame;
    slope: then it holds points (x, y) instead and z = slope(y): bands that lie in a roof of glass."""
    if k.lod:
        return
    p = np.asarray(line, float)
    d = np.gradient(p, axis=0)
    d /= np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    n = np.column_stack([-d[:, 1], d[:, 0]]) * w / 2
    a, b = p + n, p - n
    put = (lambda q: np.column_stack([q[:, 0], np.full(len(q), y), q[:, 1]])) if slope is None else (lambda q: np.column_stack([q, [slope(t) for t in q[:, 1]]]))
    m = len(p)
    f = np.array([t for i in range(m - 1) for t in ([i, m + i, m + i + 1], [i, m + i + 1, i + 1])])
    v = np.concatenate([put(a), put(b)])
    thick = np.array([0, 0.002, 0] if slope is None else [0, 0, -0.002])             # the two sides lie 4 mm apart
    front = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]]) @ thick < 0
    k.mesh(v - thick, f if front else f[:, ::-1])
    k.mesh(v + thick, f[:, ::-1] if front else f)


# ---- ornament on walls -------------------------------------------------------------------------------------------------------------------

def _knobs(k, at, rx, rz, d, y, n):
    """Many round knobs in one mesh. at: [(x, z, angle in radians of the long axis), ...]"""
    a = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    ring = np.column_stack([np.cos(a), np.sin(a)])
    v, m, f = [], [], []
    for i, (x, z, t) in enumerate(at):
        c, s = math.cos(t), math.sin(t)
        q = ring * [rx, rz] @ np.array([[c, s], [-s, c]])
        e = ring / [rx, rz] @ np.array([[c, s], [-s, c]])
        e /= np.linalg.norm(e, axis=1)[:, None]
        v += [[x, y - d, z], *np.column_stack([x + q[:, 0], np.full(n, y), z + q[:, 1]])]
        m += [[0, -1, 0], *np.column_stack([e[:, 0] * 0.9, np.full(n, -0.45), e[:, 1] * 0.9])]
        o = i * (n + 1)
        f += [[o, o + 1 + j, o + 1 + (j + 1) % n] for j in range(n)]
    if v:
        k.mesh(np.array(v), np.array(f), n=np.array(m))


def beads(k, line, step, r, d=None, y=0.0, n=5, long=None, closed=False):
    """Row of round knobs (pearls, eggs) along a line (x, z) on a wall, n triangles each. long: half length of an egg across the line."""
    if k.lod:
        return
    p = np.asarray(line, float)
    if closed:
        p = np.vstack([p, p[:1]])
    u = np.diff(p, axis=0)
    L = np.linalg.norm(u, axis=1)
    s = np.concatenate([[0], np.cumsum(L)])
    m = max(1, round(s[-1] / step))
    at = []
    for t in (np.arange(m) + 0.5) * s[-1] / m:
        i = min(int(np.searchsorted(s, t, side="right")) - 1, len(u) - 1)
        x, z = p[i] + u[i] * (t - s[i]) / L[i]
        at.append((x, z, math.atan2(u[i][1], u[i][0])))
    _knobs(k, at, r, long or r, d or r * 0.8, y, n)


def boss(k, x, z, rx, rz, d, y=0.0, n=10):
    """Round swelling on a wall: fruit, belly of a shield, head. 3 n triangles."""
    if k.lod:
        return
    a = np.linspace(0, 2 * math.pi, n + 1)[:-1]
    c, s = np.cos(a), np.sin(a)
    v = np.concatenate([[[x, y - d, z]], np.column_stack([x + 0.66 * rx * c, np.full(n, y - 0.72 * d), z + 0.66 * rz * s]), np.column_stack([x + rx * c, np.full(n, y), z + rz * s])])
    j = np.arange(n)
    i = (j + 1) % n
    f = np.concatenate([np.column_stack([np.zeros(n, int), 1 + j, 1 + i]), np.column_stack([1 + j, 1 + n + j, 1 + n + i]), np.column_stack([1 + j, 1 + n + i, 1 + i])])
    s8.smooth(k, v, f)


def vine(k, line, w, d, y=0.0, taper=1.0):
    """Raised band with a rounded back along a line (x, z) on a wall: scrolls, stems, ribs. taper: width at the end in shares of that at the start. 4 triangles for each piece."""
    if k.lod:
        return
    p = np.asarray(line, float)
    t = np.gradient(p, axis=0)
    t /= np.maximum(np.linalg.norm(t, axis=1), 1e-9)[:, None]
    n = np.column_stack([-t[:, 1], t[:, 0]]) * (w / 2 * np.linspace(1, taper, len(p)))[:, None]
    m = len(p)
    put = lambda q, o: np.column_stack([q[:, 0], np.full(m, y - o), q[:, 1]])
    v = np.concatenate([put(p + n, 0), put(p, d), put(p - n, 0)])
    f = [t for i in range(m - 1) for r in (0, m) for t in ([r + i, r + m + i, r + m + i + 1], [r + i, r + m + i + 1, r + i + 1])]
    s8.smooth(k, v, f)


def fruit(k, x0, x1, z, drop, r=0.08, y=0.0, n=7, z1=None, hang=0.0):
    """Garland from (x0, z) to (x1, z1): a cord of leaves that is thickest in the middle, covered with fruits and flowers; hang: length of the two ends that hang down. 14 n triangles and more."""
    if k.lod:
        return
    low = lambda t: z + ((z1 if z1 is not None else z) - z) * t - 4 * drop * t * (1 - t)
    strands = [(lambda t: x0 + (x1 - x0) * t, low, lambda t: r * (0.45 + 0.6 * np.sin(math.pi * t)), n)]
    if hang:
        for x, zz in ((x0, low(0.0)), (x1, low(1.0))):
            strands.append((lambda t, x=x: np.full_like(t, x), lambda t, zz=zz: zz - hang * t, lambda t: r * (0.35 + 0.6 * np.sin(math.pi * np.minimum(0.25 + 0.75 * t, 1.0))), max(3, n // 2)))
    for fx, fz, fr, m in strands:
        t = np.linspace(0, 1, m + 1)
        k.tube(np.column_stack([fx(t), np.full(m + 1, y - r * 0.3), fz(t)]), fr(t), 4, caps=False)
        s = (np.arange(2 * m) + 0.5) / (2 * m)                         # fruits, in zigzag on the front of the cord
        u = np.array([float(fx(s[i:i + 1])[0]) for i in range(len(s))]), np.array([float(fz(s[i:i + 1])[0]) for i in range(len(s))])
        d = np.array([np.gradient(u[0]), np.gradient(u[1])])
        d /= np.maximum(np.linalg.norm(d, axis=0), 1e-9)
        w = fr(s)
        side_ = np.where(np.arange(len(s)) % 2, 0.42, -0.42) * w
        _knobs(k, list(zip(u[0] - d[1] * side_, u[1] + d[0] * side_, np.zeros(len(s)))), float(np.mean(w)) * 0.72, float(np.mean(w)) * 0.72, r * 1.05, y - r * 0.45, 5)


def acanthus(k, x, z, w, h, out, y=0.0, n=1):
    """One or more leaves side by side on a wall that rise from z, bend outwards and curl over."""
    if k.lod:
        return
    for i in range(n):
        with k.at(x - w / 2 + w * (i + 0.5) / n, y, z):
            s8._leaf(k, w / n, h, out)


def shell(k, x, z, r, d, y=0.0, n=7, a0=0, a1=180):
    """Shell or fan palm of n ribs that open from (x, z)."""
    if k.lod:
        return
    step = math.radians(a1 - a0) / n
    for i in range(n):
        m = math.radians(a0) + step * (i + 0.5)
        v = [[x, y - d * 0.3, z], [x + r * 0.94 * math.cos(m - step / 2), y, z + r * 0.94 * math.sin(m - step / 2)], [x + r * 0.72 * math.cos(m), y - d, z + r * 0.72 * math.sin(m)],
             [x + r * math.cos(m), y - 0.35 * d, z + r * math.sin(m)], [x + r * 0.94 * math.cos(m + step / 2), y, z + r * 0.94 * math.sin(m + step / 2)]]
        s8.smooth(k, v, [[0, 1, 2], [0, 2, 4], [1, 3, 2], [2, 3, 4]])


def mask(k, x, z, w, h, d, y=0.0):
    """Face with hair and beard as on keystones: 90 triangles."""
    if k.lod:
        return
    boss(k, x, z + h * 0.08, w * 0.5, h * 0.5, d * 0.55, y, 9)
    boss(k, x, z, w * 0.31, h * 0.36, d, y, 8)
    boss(k, x, z - h * 0.02, w * 0.07, h * 0.13, d * 1.25, y, 5)


def leafy_console(k, x, z, w, h, d):
    """Tall bracket with a rolled head and a leaf on its front: top at z + h. Wall frame."""
    from landmarks import shared_known_quarter as q
    q.scroll_console(k, x, z, w, h, d)
    if k.lod == 0:
        acanthus(k, x, z + h * 0.06, w * 0.84, h * 0.58, d * 0.32, y=-d * 0.36)
        for s in (-1, 1):
            boss(k, x + s * w * 0.3, z + h * 0.84, w * 0.15, h * 0.1, d * 0.16, y=-d * 0.97, n=6)


CLOTH = ((0, 0, 0), (-0.25, 0.06, -0.5), (-0.34, 0.2, -1.0), (-0.52, 0.16, -1.5))                     # how a flag hangs from its pole in still air


def flag_colours(k):
    """Cloth of the flags; to be called with the other materials."""
    for name, color in (("red", "#9c2b2b"), ("white", "#d8d6d0"), ("green", "#3c6b46"), ("blue", "#2b4479")):
        k.material("flag_" + name, color, rough=0.8)


def flag(k, foot, tip, bands, wide=1.05, pole="iron"):
    """Flag on a slanting pole from foot to tip (x, y, z), hanging down. bands: its colours from the tip inwards ("red", "white", "green": Hungary). Only near."""
    if k.lod:
        return
    foot, tip = np.array(foot, float), np.array(tip, float)
    u = (foot - tip) / np.linalg.norm(foot - tip) * wide / len(bands)
    with k.nocollide():
        with k.use(pole):
            k.tube([foot, tip], 0.03, 5)
        for i, c in enumerate(bands):
            a = tip + u * i
            with k.use("flag_" + c):
                for p, r in zip(CLOTH[:-1], CLOTH[1:]):
                    f = [a + p, a + u + p, a + u + r, a + r]
                    k.face(f); k.face([w + [0.004, 0.0, 0.0] for w in f][::-1])


def offset(line, o):
    """Line (x, z) moved by o metres to its left side, corners mitred."""
    p = np.asarray(line, float)
    d = np.diff(p, axis=0)
    d /= np.linalg.norm(d, axis=1)[:, None]
    nrm = np.column_stack([-d[:, 1], d[:, 0]])
    out = []
    for i in range(len(p)):
        a, b = nrm[max(i - 1, 0)], nrm[min(i, len(nrm) - 1)]
        m = a + b
        out.append(p[i] + o * m / (m @ a) if m @ a > 0.3 else p[i] + o * a)
    return [tuple(q) for q in out]


def along_line(k, line, step, ends=0.0):
    """Frames at equal distances along a line (x, z) on a wall: local x runs along it, z to its left side. -> iterator over (number, count)"""
    p = np.asarray(line, float)
    u = np.diff(p, axis=0)
    L = np.linalg.norm(u, axis=1)
    s = np.concatenate([[0], np.cumsum(L)])
    m = max(1, round((s[-1] - 2 * ends) / step))
    for j in range(m):
        t = ends + (s[-1] - 2 * ends) * (j + 0.5) / m
        i = min(int(np.searchsorted(s, t, side="right")) - 1, len(u) - 1)
        x, z = p[i] + u[i] * (t - s[i]) / L[i]
        with k.at(x, 0, z, roll=math.degrees(math.atan2(u[i][1], u[i][0]))):
            yield j, m


# ---- figures -----------------------------------------------------------------------------------------------------------------------------
# Specifications for k.blobs in the size of a person of 1.8 m who looks to -y; x to the right of the viewer.

def person(k, spec, h, x, y, z, yaw=0.0, tris=900, res=0.03, smooth=0.38):
    """Figure of height h with its feet at (x, y, z)."""
    if k.lod == 2:
        return
    with k.at(x, y, z, yaw=yaw, scale=h / 1.8), k.nocollide():
        k.blobs(spec, res, smooth=smooth, tris=tris)


def limb(*pts):
    """Arm or leg through points (x, y, z, radius)."""
    return [("cap", *a[:3], *b[:3], a[3], b[3]) for a, b in zip(pts[:-1], pts[1:])]


def head(x, y, z, turn=0.0, bun=True, beard=False):
    """Head with hair; (x, y, z) is its middle, turn > 0 looks to the right of the viewer."""
    t = math.radians(turn)
    s, c = math.sin(t), math.cos(t)
    out = [(x, y, z, 0.072, 0.088, 0.108), (x + 0.06 * s, y - 0.06 * c, z - 0.045, 0.045, 0.045, 0.05), (x + 0.093 * s, y - 0.093 * c, z - 0.01, 0.014, 0.018, 0.026),
           (x - 0.02 * s, y + 0.02 * c, z + 0.045, 0.085, 0.09, 0.08), *limb((x * 0.6, y + 0.02, z - 0.24, 0.046), (x, y + 0.01, z - 0.1, 0.043)), *limb((-0.13, 0.01, z - 0.265, 0.045), (x * 0.6, y + 0.02, z - 0.2, 0.04), (0.13, 0.01, z - 0.265, 0.045))]
    if bun:
        out.append((x - 0.10 * s, y + 0.10 * c, z + 0.03, 0.06, 0.06, 0.06))
    if beard:
        out.append((x + 0.06 * s, y - 0.065 * c, z - 0.105, 0.05, 0.045, 0.07))
    return out


def robe(x0, x1, foot=0.0, knee=0.07, wide=0.19, folds=7, top=0.95, y=0.0):
    """Long skirt with folds from the hip (x0, height `top`) to the ground (x1); the knee on the side of its sign stands out."""
    out = limb((x0, y, top, 0.155), (0.5 * (x0 + x1), y + 0.01, 0.5, 0.135), (x1, y + 0.03, 0.07 + foot, wide))
    out += limb((x0 + knee * 0.7, y - 0.05, top - 0.12, 0.095), (x0 + knee, y - 0.15, 0.52, 0.08), (x1 + knee * 1.1, y - 0.06, 0.1 + foot, 0.06))
    for i in range(folds):
        t = -1 + 2 * (i + 0.5) / folds
        a = math.radians(90 * t)
        out += limb((x0 + 0.14 * math.sin(a), y - 0.11 * math.cos(a), top - 0.08 - 0.1 * (i % 2), 0.02), (0.5 * (x0 + x1) + 0.13 * math.sin(a) + 0.02 * (i % 2), y - 0.13 * math.cos(a), 0.5, 0.024),
                    (x1 + (wide + 0.015) * math.sin(a), y + 0.03 - (wide + 0.01) * math.cos(a), 0.05 + foot, 0.034))
    return out


BUST = [*limb((-0.14, 0.0, 1.4, 0.058), (0.14, 0.0, 1.4, 0.058)), (-0.066, -0.085, 1.285, 0.062, 0.055, 0.062), (0.066, -0.085, 1.285, 0.062, 0.055, 0.062), (0, 0, 1.27, 0.15, 0.095, 0.16), (0, 0, 1.08, 0.122, 0.09, 0.12),
        (0, 0.005, 0.95, 0.165, 0.12, 0.12)]
CHEST = [*limb((-0.18, 0.0, 1.43, 0.075), (0.18, 0.0, 1.43, 0.075)), (-0.08, -0.07, 1.32, 0.095, 0.06, 0.075), (0.08, -0.07, 1.32, 0.095, 0.06, 0.075), (0, 0, 1.28, 0.18, 0.11, 0.17), (0, 0, 1.08, 0.145, 0.1, 0.13), (0, 0.005, 0.94, 0.155, 0.115, 0.11)]
FEET = [(-0.12, -0.15, 0.035, 0.045, 0.11, 0.04), (0.08, -0.12, 0.035, 0.045, 0.1, 0.04)]


@contextlib.contextmanager
def side(k, x, y=0.0, z=0.0):
    """Frame for a flat shape that stands at right angles to the wall at x: local x runs out from the wall, z up."""
    with k.at(x, y, z, yaw=-90):
        yield


def relief_figure(k, x, z, h, y=0.0, lean=0.0, turn=1, seated=False, d=0.12):
    """Figure in flat relief on a wall with its feet at (x, z), about 110 triangles: free pose, no portrait. turn: side to which it looks; lean: metres to the side for each metre of height."""
    if k.lod:
        return
    s = h / 1.8
    p = lambda u, v: (x + s * (turn * u + lean * v), z + s * v)
    line = lambda w, *pts: vine(k, [p(*q) for q in pts][::turn], w * s, d * 0.8, y)
    boss(k, *p(0.03, 1.64), 0.11 * s, 0.145 * s, d, y, 6)
    boss(k, *p(0.0, 1.22), 0.2 * s, 0.33 * s, d, y, 7)
    if seated:
        line(0.24, (-0.04, 0.95), (0.42, 0.88), (0.46, 0.3), (0.62, 0.22))
        boss(k, *p(-0.02, 0.5), 0.3 * s, 0.42 * s, d * 0.8, y, 7)
    else:
        boss(k, *p(-0.02, 0.62), 0.23 * s, 0.55 * s, d * 0.9, y, 7)
        line(0.13, (-0.08, 0.6), (-0.16, 0.06), (0.0, 0.0))
        line(0.13, (0.1, 0.6), (0.2, 0.06), (0.36, 0.0))
    line(0.1, (0.14, 1.42), (0.42, 1.2), (0.62, 1.36))
    line(0.1, (-0.14, 1.42), (-0.36, 1.12), (-0.2, 0.92))
