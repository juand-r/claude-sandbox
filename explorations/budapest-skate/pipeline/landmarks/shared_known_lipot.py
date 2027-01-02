"""Parts shared by the well-known houses and churches of the group "lipot" (docs/handover/round6/known.md): ministry_agriculture, bedo_house, adria_palace, white_house, ...

Everything is drawn in the frame of a wall as in the kit: x along the wall, -y outside, z up.

The houses are described as fronts with rows of windows: front() draws a wall with Row entries at every level of detail: with reveals, frames, sills and hoods near by,
as surfaces on the wall at level 1, and as one striped surface for each row at level 2 (material "rows", whose bars are the wall between the windows).
"""
import math
import sys
from pathlib import Path
from typing import NamedTuple

import numpy as np
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_group8 as g8  # noqa: E402
import shared_lipotvaros as lv  # noqa: E402
from kit import arched, rect, segmental  # noqa: E402
from kit.kit import _earcut, _parts  # noqa: E402

FOOT = -1.5                                                          # walls reach this far below the pavement
FLOOR = 0.015                                                        # floors of a model lie this much above the pavement, which stops with the hole of the old house
WINDOW_SHARE = 0.42                                                  # share of the glass in the pattern of the material "rows"
AGED = 0.85                                                          # what the game leaves of the light of pale stone (weathered() in web/src/world/models.js)
HOODS_AT_1 = 0.25                                                    # hoods that stand out at least this far are drawn at level 1


# ---- materials ---------------------------------------------------------------------------------------------------------------------------

def shade(colour, factor):
    c = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{min(255, round(v * factor)):02x}" for v in c)


def rows_material(k, wall, glass="#2c3134", lit=0.4):
    """The pattern for rows of windows seen from far away; its bars have the colour of the aged wall."""
    k.material("rows", glass, rough=0.12, kind="window", pattern="panes", size=(1.0, 1000.0), color2=shade(wall, AGED), line=1 - WINDOW_SHARE, lit=lit)


def balusters_material(k, colour, name="balusters", step=0.3, bar=0.17):
    """Upright bars with holes between them: balusters as two surfaces."""
    k.material(name, colour, pattern="lattice", size=(step, 1000.0), line=bar, vary=0.05)


# ---- windows -----------------------------------------------------------------------------------------------------------------------------

class Row(NamedTuple):
    """Equal openings side by side. xs: their middles, z: sill, w, h: width and height of the glass."""
    xs: tuple
    z: float
    w: float
    h: float
    kind: str = "rect"                                               # rect, arch, seg
    top: str = ""                                                    # hood: "", flat, triangle, segment
    frame: float = 0.15                                              # width of the frame, 0: none
    sill: float = 0.16                                               # how far the sill stands out, 0: none
    fill: str = "window"                                             # window, door, blind
    hood_w: float = 0.0                                              # width of the hood, 0: from the window
    hood_d: float = 0.32
    gap: float = 0.12                                                # between frame and hood
    rise: float = 0.0                                                # of a gable, 0: from the width
    consoles: float = 0.0
    flat: bool = False                                               # drawn on the wall without a reveal (backs, courts, high up)
    glass: str = ""                                                  # another material for the glass
    far: bool = True                                                 # shown at level 2
    bars: tuple = (2, 0.34, 1)                                       # sashes side by side, share of the height above the cross bar (0: no cross bar), rows of panes below it
    shut: tuple = ()                                                 # roller shutters: their material, then the closed share of the height for each window in turn


SHAPES = {"rect": rect, "arch": lambda *a: arched(*a, n=7), "seg": lambda x, z, w, h, fill="window": segmental(x, z, w, h, None, fill, 4)}


def span(a, b, z0, z1):
    """Rectangle on a wall between two places along it, given in either order."""
    return sbox(min(a, b), z0, max(a, b), z1)


def spread(L, n, margin=0.0):
    """Middles of n equal bays between margin and L - margin."""
    return tuple(margin + (L - 2 * margin) * (i + 0.5) / n for i in range(n))


def pairs(xs, d):
    """Two windows for each middle, d apart."""
    return tuple(q for x in xs for q in (x - d / 2, x + d / 2))


def pane(k, poly, y, mat):
    with k.use(mat):
        lv.poly_face(k, poly, y, uv0=poly.bounds[:2], aux=k.rng.random())


BEAM = 0.7                                                           # height of the cross bar that the shader draws in a window with sash="transom" (web/src/world/models.js)


def glazed(k, poly, y, mat, nx=2, head=0.34, ny=1):
    """One window of the kit (kit/windows.py draws the frame all round it) with its bars where the real window has them: nx parts side by side, a cross bar with the share `head` of the height above it
    (0: none), ny rows of panes below.  The net of the pattern is stretched for this, so `size` of the material should be near the size of one pane.
    A window with a round head keeps its true measures there, so that the frame follows the arch; its bars stand where `size` puts them."""
    x0, z0, x1, z1 = poly.bounds
    p = k.palette[k.names[mat]]
    (sx, sz), w, h = p["size"], x1 - x0, z1 - z0
    level, transom = poly.area > 0.995 * w * h, p.get("sash") == "transom"
    fx, cut = nx * sx / w if level else 1.0, z1 - h * head
    if transom:
        full = h if level or not head else h * head / (1 - BEAM)
    else:
        full, head = ((ny + bool(head)) * sz, head) if level else (h, 0)
    share = BEAM if transom else ny / (ny + 1)
    parts = [(z0, cut, 0.0, full * share), (cut, z1, full * share, full)] if head else [(z0, z1, 0.0, full)]
    aux = k.rng.random()
    for a, b, u, v in parts:
        for q in g8._parts(poly.intersection(sbox(x0 - 1, a, x1 + 1, b)) if head else poly):
            c, f = g8._earcut(q)
            with k.use(mat):
                k.mesh(np.column_stack([c[:, 0], np.full(len(c), y), c[:, 1]]), f, uv=np.column_stack([(c[:, 0] - x0) * fx, u + (c[:, 1] - a) * (v - u) / (b - a)]), aux=aux)


def shaded(k, poly, y, closed, mat="blind", glass="glass", bars=(2, 0.34, 1)):
    """Window with a roller shutter that covers the share `closed` of its height from above."""
    x0, z0, x1, z1 = poly.bounds
    cut = z1 - (z1 - z0) * closed
    pane(k, poly.intersection(sbox(x0 - 1, cut, x1 + 1, z1 + 1)), y - 0.04, mat)
    glazed(k, poly.intersection(sbox(x0 - 1, z0 - 1, x1 + 1, cut)), y, glass, *((bars[0], 0, 1) if closed > 0.3 else bars))


def far_row(k, r, y=-0.07):
    """A row as one surface (or one pane for each window when they do not stand at equal distances)."""
    xs = sorted(r.xs)
    step = xs[1] - xs[0] if len(xs) > 1 else 0
    if len(xs) < 3 or r.fill != "window" or max(abs(b - a - step) for a, b in zip(xs[:-1], xs[1:])) > 0.02:
        for x in xs:
            pane(k, sbox(x - r.w / 2, r.z, x + r.w / 2, r.z + r.h), y, (r.glass or "glass") if r.fill == "window" else "door")
        return
    parts = max(1, round(len(xs) / 6))                                 # each part has its own light in the evening
    cut = [round(len(xs) * i / parts) for i in range(parts + 1)]
    for a, b in zip(cut[:-1], cut[1:]):
        x0, x1, u0, u1 = xs[a] - step / 2, xs[b - 1] + step / 2, 0.0, float(b - a)
        with k.use("rows"):
            k.mesh([[x0, y, r.z], [x1, y, r.z], [x1, y, r.z + r.h], [x0, y, r.z + r.h]], [[0, 1, 2], [0, 2, 3]], uv=[[u0, 1], [u1, 1], [u1, 1 + r.h], [u0, 1 + r.h]], aux=k.rng.random())


def front(k, L, z0, z1, rows=(), gates=(), depth=0.22, back=None, trim="trim", glass="glass", door="door", outline=None, reveal=None, frame_d=0.08, x0=0.0):
    """Wall from x0 to L and from z0 to z1 with rows of windows and gates (shapes that stay open at every level, their reveal is `back` deep)."""
    ops = [(p, "open") for p in gates]
    near = [(SHAPES[r.kind](x, r.z, r.w, r.h, r.fill), r, r.shut[1 + i % (len(r.shut) - 1)] if r.shut else 0) for r in rows if not (k.lod or r.flat) for i, x in enumerate(r.xs)]
    windows = [(p, r, shut) for (p, fill), r, shut in near if fill == "window"]   # cut here, their reveals and panes follow
    lv.panel(k, L - x0, z1 - z0, ops + [o for o, r, _ in near if o[1] != "window"] + [(p, "cut") for p, *_ in windows], depth, glass, x0, z0, outline, reveal, door, back)
    for p, r, shut in windows:
        with k.use(reveal) if reveal else k.at():
            lv.rim(k, p, 0, depth)
        if shut:
            shaded(k, p, depth, shut, r.shut[0], r.glass or glass, r.bars)
        else:
            glazed(k, p, depth, r.glass or glass, *r.bars)
    for r in rows:
        if k.lod == 2:
            if r.far:
                far_row(k, r)
            continue
        if k.lod or r.flat:
            for x in r.xs:
                p, _ = SHAPES[r.kind](x, r.z, r.w, r.h)
                p, y = (p.simplify(0.15), -0.07) if k.lod else (p, -0.03)
                if r.fill == "door":
                    pane(k, p, y, door)
                elif k.lod:
                    glazed(k, p, y, r.glass or glass, r.bars[0], 0, r.bars[2] + bool(r.bars[1]))
                else:
                    glazed(k, p, y, r.glass or glass, *r.bars)
        if k.lod == 0 or r.top and r.hood_d >= HOODS_AT_1:
            for x in r.xs:
                dress(k, r, x, trim, frame_d)


def slab(k, x0, x1, z0, z1, d, top=True, bottom=True, ends=True, y=0.0):
    """Block on a wall: front and the wanted sides. Cheaper than g8.block, whose top and bottom are often hidden."""
    a, b = y - d, y
    q = [[(x0, a, z0), (x1, a, z0), (x1, a, z1), (x0, a, z1)]]
    if ends:
        q += [[(x1, a, z0), (x1, b, z0), (x1, b, z1), (x1, a, z1)], [(x0, b, z0), (x0, a, z0), (x0, a, z1), (x0, b, z1)]]
    if top:
        q.append([(x0, a, z1), (x1, a, z1), (x1, b, z1), (x0, b, z1)])
    if bottom:
        q.append([(x0, b, z0), (x1, b, z0), (x1, a, z0), (x0, a, z0)])
    lv.quads(k, q)


def hood(k, x, z, w, kind="flat", d=0.32, h=0.2, rise=0.0, consoles=0.0):
    """Cornice over a window with its lower edge at z: flat, or with a gable (triangle) or a flat arch (segment) on it."""
    a, b = x - w / 2, x + w / 2
    if kind == "flat" or k.lod:
        slab(k, a, b, z, z + h, d)
    if kind != "flat":
        rise = rise or w * 0.2
        n = 1 if kind == "triangle" else 3 if k.lod == 0 else 2
        half = [(b, 0.0), (x, rise)] if n == 1 else [(x + w / 2 * math.cos(t), rise * math.sin(t)) for t in np.linspace(0, math.pi / 2, n + 1)]
        line = half + [(2 * x - q, u) for q, u in half[-2::-1]]           # from right to left
        if k.lod:
            lv.poly_face(k, Polygon([(q, z + h + u) for q, u in line]), -d)
        else:
            t = h * 0.75
            slab(k, a, b, z, z + h * 0.7, d, top=False)
            lv.poly_face(k, Polygon([(q, z + h * 0.7 + u) for q, u in line]), -d * 0.3)
            q = []
            for (x0, u0), (x1, u1) in zip(line[:-1], line[1:]):
                z0, z1 = z + h * 0.7 + u0, z + h * 0.7 + u1
                if d > 0.5 and u0 == 0 or d > 0.5 and u1 == 0:                # ends of the big ones
                    e, y = (x0, z0) if u0 == 0 else (x1, z1), (-d, 0) if u0 == 0 else (0, -d)
                    q.append([(e[0], y[0], e[1]), (e[0], y[1], e[1]), (e[0], y[1], e[1] + t), (e[0], y[0], e[1] + t)])
                q += [[(x1, -d, z1), (x0, -d, z0), (x0, -d, z0 + t), (x1, -d, z1 + t)], [(x0, -d, z0 + t), (x0, 0, z0 + t), (x1, 0, z1 + t), (x1, -d, z1 + t)], [(x1, -d, z1), (x1, 0, z1), (x0, 0, z0), (x0, -d, z0)]]
            lv.quads(k, q)
    if consoles and not k.lod:
        for s in (-1, 1):
            c = x + s * (w / 2 - 0.2)
            lv.quads(k, [[(c - 0.09, -0.06, z - consoles), (c + 0.09, -0.06, z - consoles), (c + 0.09, -d * 0.8, z), (c - 0.09, -d * 0.8, z)]])
            lv.tris(k, [[(c + 0.09, -0.06, z - consoles), (c + 0.09, 0, z), (c + 0.09, -d * 0.8, z)], [(c - 0.09, 0, z), (c - 0.09, -0.06, z - consoles), (c - 0.09, -d * 0.8, z)]])


def curved_hood(k, x, z, half, rise, th, d, n):
    """Curved moulding over a window, thin at its two ends."""
    p = [(x + half * math.cos(t), z + rise * math.sin(t), z + rise * math.sin(t) + th * math.sin(t) + 0.03) for t in np.linspace(0, math.pi, n + 1)]
    q = []
    for (a, b, bt), (c, e, et) in zip(p[:-1], p[1:]):
        q += [[(c, -d, e), (a, -d, b), (a, -d, bt), (c, -d, et)], [(a, -d, bt), (a, 0, bt), (c, 0, et), (c, -d, et)], [(c, -d, e), (c, 0, e), (a, 0, b), (a, -d, b)]]
    lv.quads(k, q)


def dress(k, r, x, trim="trim", d=0.08):
    """Frame, sill and hood of one window of a row."""
    f, w = r.frame, r.w + 2 * r.frame
    if not (f or r.sill or r.top):
        return
    with k.use(trim):
        if k.lod == 0 and f:
            g8.frame(k, SHAPES[r.kind](x, r.z, r.w, r.h), f, d)
        if k.lod == 0 and r.sill:
            slab(k, x - w / 2 - 0.06, x + w / 2 + 0.06, r.z - 0.13, r.z, r.sill, bottom=r.z > 4, ends=r.sill > 0.1)
        if r.top:
            hood(k, x, r.z + r.h + f + r.gap, r.hood_w or w + 0.35, r.top, r.hood_d, 0.2, r.rise, r.consoles)


# ---- mouldings ---------------------------------------------------------------------------------------------------------------------------

PROFILES = {"cornice": [(0, 0), (0.25, 0.28), (0.85, 0.42), (0.85, 0.66), (1.0, 1.0), (0, 1.08)],
            "string": [(0, 0), (1, 0.3), (1, 0.85), (0, 1.0)],
            "crown": [(0, 0), (0.55, 0.45), (1, 0.6), (1, 1), (0, 1.05)]}
COARSE = [(0, 0), (1, 0.45), (1, 1), (0, 1.05)]


def mould(k, path, out, h, z, closed=False, kind="cornice"):
    """Cornice or string course along a level path whose right side is the outside."""
    if k.lod == 2 and min(out, h) < 0.45 or k.lod == 1 and min(out, h) < 0.12:
        return
    lv.sweep(k, [(a * out, b * h) for a, b in (PROFILES[kind] if k.lod == 0 else COARSE)], path, closed, z)


def band(k, L, z0, z1, d, x0=0.0):
    """Flat raised band on a wall from x0 to L: front, top, underside; with ends."""
    if d * 1.3 < k.min or k.lod == 2:
        return
    g8.block(k, x0, L, z0, z1, d)


def pilasters(k, xs, w, z0, z1, d=0.1, cap=0.35, head=None):
    """Flat pillars on a wall between two mouldings, with a simple head; head: another material for it."""
    for x in xs if k.lod == 0 else ():
        slab(k, x - w / 2, x + w / 2, z0, z1 - cap, d, top=False, bottom=False)
        if cap:
            with k.use(head) if head else k.at():
                slab(k, x - w / 2 - 0.06, x + w / 2 + 0.06, z1 - cap, z1, d + 0.07, top=False)
            if head:                                                 # plate on the leaves, ring below them
                slab(k, x - w / 2 - 0.12, x + w / 2 + 0.12, z1 - 0.1, z1, d + 0.15, top=False); slab(k, x - w / 2 - 0.08, x + w / 2 + 0.08, z1 - cap - 0.06, z1 - cap, d + 0.1)


def wedges(k, x, spring, r0, r1, n=11, y=-0.05, mat="wedge", rise=None):
    """Ring of wedge stones round an arch: one surface whose pattern has joints across the arch."""
    if k.lod == 2:
        return
    n = n if k.lod == 0 else 6
    t = np.linspace(0, math.pi, n + 1)
    e = (rise or r0) / r0
    inner = [(x + r0 * math.cos(a), spring + r0 * e * math.sin(a)) for a in t]
    outer = [(x + r1 * math.cos(a), spring + (r0 * e + r1 - r0) * math.sin(a)) for a in t]
    arc = t * (r0 + r1) / 2
    v = [q for (a, b), (c, d) in zip(inner, outer) for q in ([a, y, b], [c, y, d])]
    uv = [q for s in arc for q in ([0.2, s], [0.2 + r1 - r0, s])]
    with k.use(mat):
        k.mesh(v, [f for i in range(n) for f in ([2 * i, 2 * i + 1, 2 * i + 3], [2 * i, 2 * i + 3, 2 * i + 2])], uv=uv)


# ---- columns and railings ----------------------------------------------------------------------------------------------------------------

def corinthian(k, h, r, n=10, leaves=True):
    """Slender column of about 170 triangles with base and leaf capital, standing on z = 0."""
    cap = 2.35 * r
    if k.lod == 2:
        k.box(1.7 * r, 1.7 * r, h, top=False)
        return
    if k.lod == 1:
        k.lathe([(1.25 * r, 0), (r, 0.7 * r), (0.87 * r, h - cap), (1.4 * r, h)], 6, crease=60)
        return
    k.box(2.7 * r, 2.7 * r, 0.28 * r)
    k.lathe([(1.32 * r, 0.28 * r), (1.32 * r, 0.5 * r), (1.02 * r, 0.8 * r)], n, crease=40)
    k.lathe([(r, 0.8 * r), (0.98 * r, h * 0.45), (0.87 * r, h - cap)], n, crease=60)
    k.lathe([(0.95 * r, h - cap), (0.93 * r, h - cap * 0.5), (1.25 * r, h - cap * 0.13)], 8, crease=60)
    k.box(2.65 * r, 2.65 * r, cap * 0.13, z=h - cap * 0.13, bottom=True)
    if leaves:
        for i in range(8):
            with k.at(0, 0, 0, yaw=45 * i):
                hh, w, o = (0.5, 0.42, 1.22) if i % 2 else (0.84, 0.4, 1.5)       # tall leaves at the corners carry the volutes
                a, b, c = h - cap * 0.96, h - cap + cap * hh * 0.66, h - cap + cap * hh
                lv.quads(k, [[(-w * r, -0.93 * r, a), (w * r, -0.93 * r, a), (w * r, -1.06 * r, b), (-w * r, -1.06 * r, b)],
                             [(-w * r, -1.06 * r, b), (w * r, -1.06 * r, b), (w * 0.5 * r, -o * r, c), (-w * 0.5 * r, -o * r, c)]])


def railing(k, a, b, z, h=0.95, w=0.3, posts=(), mat="trim", bars="balusters", post_w=0.42):
    """Stone balustrade from a to b on the height z, drawn as two rails and two surfaces with bars; posts: places of pillars along it."""
    with k.along(a, b, z) as L:
        if k.lod == 2:
            with k.use(bars):
                lv.poly_face(k, sbox(0, 0, L, h), 0)
            return
        with k.use(mat):
            k.box(L, w, h * 0.16, L / 2); k.box(L, w * 1.1, h * 0.15, L / 2, 0, h * 0.85, bottom=True)
            for x in posts:
                k.box(post_w, w * 1.3, h * 1.04, x)
        with k.use(bars):
            for y, flip in ((-w * 0.28, False), (w * 0.28, True)):
                lv.poly_face(k, sbox(0, h * 0.14, L, h * 0.87), y, flip=flip)


# ---- small parts of a front ----------------------------------------------------------------------------------------------------------------

def teeth_material(k, colour, name="teeth", step=0.26, tooth=0.15):
    """A strip of it is a row of small blocks: bars with holes between them."""
    k.material(name, colour, pattern="lattice", size=(step, 1000.0), line=tooth, vary=0.04)


def teeth(k, path, z, h=0.17, d=0.1, mat="teeth"):
    """Row of small teeth under a cornice along a level path whose right side is the outside; two triangles for each piece of the path."""
    if k.lod:
        return
    for a, b in zip(path[:-1], path[1:]):
        with k.along(a, b) as L, k.use(mat):
            lv.poly_face(k, sbox(0, z, L, z + h), -d)


def guilloche(k, x0, x1, z0, z1, y=0.0, mat="trim", step=0.8, w=0.055):
    """Two bands that cross each other in waves, with a knob in each loop: relief of a parapet, drawn as flat strips just before its darker ground."""
    if k.lod:
        return
    n = max(1, round((x1 - x0) / step))
    m, h, d = (z0 + z1) / 2, (z1 - z0) / 2 - w, (x1 - x0) / n
    wave = lambda q: LineString([(x0 + d * i / 4, m + q * h * (0, 1, 0, -1)[i % 4]) for i in range(4 * n + 1)]).buffer(w, cap_style="flat", quad_segs=1)
    shape = unary_union([wave(1), wave(-1)] + [disc(x0 + d * (i + 0.5) / 2, m, h * 0.34, 4) for i in range(2 * n)])
    with k.use(mat):
        lv.poly_face(k, shape.simplify(0.01), y - 0.02)


def downpipe(k, x, z0, z1, y=0.0, r=0.07, mat="zinc", funnel=True):
    """Downpipe on a wall with a small funnel at its head."""
    if k.lod:
        return
    with k.use(mat), k.nocollide():
        slab(k, x - r, x + r, z0, z1, 2 * r + 0.05, top=False, bottom=False, y=y)
        if funnel:
            slab(k, x - 2.2 * r, x + 2.2 * r, z1, z1 + 0.34, 4 * r + 0.06, y=y)


def leaf_of_door(k, x0, x1, z0, z1, rows=((0.0, 0.3), (0.36, 1.0)), d=0.05, mat="door", y=0.0):
    """Raised panels on one leaf of a door; rows: their lower and upper edges as shares of the height."""
    if k.lod:
        return
    m = min(0.11, (x1 - x0) * 0.14)
    with k.use(mat):
        for a, b in rows:
            p, q = z0 + (z1 - z0) * a + m, z0 + (z1 - z0) * b - m * 0.4
            i = (x0 + m, p), (x1 - m, p), (x1 - m, q), (x0 + m, q)
            o = (x0 + 2 * m, p + m), (x1 - 2 * m, p + m), (x1 - 2 * m, q - m), (x0 + 2 * m, q - m)
            lv.quads(k, [[(u, y - 0.004, v), (s_, y - 0.004, w), (s2, y - d, w2), (u2, y - d, v2)] for (u, v), (s_, w), (u2, v2), (s2, w2) in zip(i, i[1:] + i[:1], o, o[1:] + o[:1])] + [[(u, y - d, v) for u, v in o]])


def box_tree(k, x, y, z=0.0, h=1.45, r=0.34, box="trim", leaf="leaf", side=0.62):
    """Clipped box tree in a square box of wood."""
    if k.lod:
        return
    with k.use(box):
        k.box(side, side, 0.56, x, y, z); k.box(side + 0.08, side + 0.08, 0.07, x, y, z + 0.56, bottom=True)
    with k.use(leaf), k.nocollide():
        k.box(0.05, 0.05, h - 0.9, x, y, z + 0.63, top=False)
        k.lathe([(0.0, h - r), (0.72 * r, h - 0.7 * r), (r, h), (0.72 * r, h + 0.7 * r), (0.0, h + r)], 8, x, y, z, crease=60)


def carved(k, path, z, h, mat, out=0.02, closed=False, most=1):
    """Band of carved ornament (pattern "carved" of the kit) along a level path whose right side is the outside: two triangles a side, always whole pieces. most: the coarsest level that has it."""
    if k.lod > most:
        return
    (w, high), c = k.palette[k.names[mat]]["size"], [*path, path[0]] if closed else list(path)
    for a, b in zip(c[:-1], c[1:]):
        with k.along(a, b, z) as L, k.use(mat):
            n = round(L * high / (w * h))
            if n:
                k.mesh([[-out, -out, 0], [L + out, -out, 0], [L + out, -out, h], [-out, -out, h]], [[0, 1, 2], [0, 2, 3]], uv=[[0, 0], [n * w, 0], [n * w, high], [0, high]])


FLAGS = {"hungary": ("flag_red", "flag_white", "flag_green"), "europe": ("flag_blue",), "szekely": ("flag_sky", "flag_gold", "flag_sky")}


def flag_materials(k):
    for name, colour in (("flag_red", "#b3282f"), ("flag_white", "#e4e2dc"), ("flag_green", "#3c6b4b"), ("flag_blue", "#25408f"), ("flag_sky", "#4a93c9"), ("flag_gold", "#c9a545")):
        k.material(name, colour, rough=0.68, vary=0.05)


def flag(k, x, y, z, name="hungary", length=2.4, lift=40.0, yaw=0.0, cloth=(1.0, 1.5), pole="iron"):
    """Flag that hangs from a pole which slants out of a wall: foot of the pole, its length and how far it lifts (degrees). cloth: width along the pole and length downwards."""
    if k.lod == 2:
        return
    with k.at(x, y, z, yaw=yaw), k.nocollide():
        c, s_ = math.cos(math.radians(lift)), math.sin(math.radians(lift))
        at = lambda u: np.array([0.0, -u * c, u * s_])
        with k.use(pole):
            k.beam(tuple(at(0)), tuple(at(length)), 0.05)
        bands = FLAGS[name]
        w, drop = cloth[0] / len(bands), np.linspace(0, cloth[1], 4 if k.lod == 0 else 2)
        for i, colour in enumerate(bands):
            a, b = at(length - 0.06 - w * i), at(length - 0.06 - w * (i + 1))
            p = lambda q, j, e: (0.11 * math.sin(2.1 * j + 1.7 * (i + e)) * (drop[j] > 0), q[1] * (1 - 0.1 * drop[j]) - 0.05 * j, q[2] - drop[j] - 0.06 * math.sin(3.0 * (i + e)) * (drop[j] > 0))
            q = [[p(a, j + 1, 0), p(b, j + 1, 1), p(b, j, 1), p(a, j, 0)] for j in range(len(drop) - 1)]
            with k.use(colour):
                lv.quads(k, q); lv.quads(k, [[(u - 0.02, v, t) for u, v, t in r[::-1]] for r in q])


# ---- shapes and crosses of churches -------------------------------------------------------------------------------------------------------

def disc(x, z, r, n=12, a0=0.0):
    return Polygon([(x + r * math.cos(t + a0), z + r * math.sin(t + a0)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)])


def window_frame(k, poly, w, d):
    g8.frame(k, (poly, "window"), w, d)


def foil(x, z, r, n=4, a0=0.0):
    """Quatrefoil or trefoil of radius r."""
    return unary_union([disc(x + 0.52 * r * math.cos(a0 + 2 * math.pi * i / n), z + 0.52 * r * math.sin(a0 + 2 * math.pi * i / n), 0.5 * r, 8) for i in range(n)] + [disc(x, z, 0.4 * r, 8)]).buffer(0)


def arch(x, z0, w, top, n=8):
    """Opening with a round head: foot, width, height of the crown."""
    r = w / 2
    return Polygon([(x - r, z0), (x + r, z0), *[(x + r * math.cos(t), top - r + r * math.sin(t)) for t in np.linspace(0, math.pi, n + 1)]])


def cross(k, h, arm, x, y, z, t=0.14):
    """Gilded cross with round ends on a ball."""
    with k.use("gold"), k.nocollide():
        k.box(t, t, h, x, y, z)
        k.box(2 * arm, t, t, x, y, z + h * 0.66, bottom=True)
        if k.lod == 0:
            for a, b in ((-arm, h * 0.66 + t / 2), (arm, h * 0.66 + t / 2), (0, h)):
                k.lathe([(0, -0.16), (0.16, 0), (0, 0.16)], 5, x + a, y, z + b)


# ---- vaults ------------------------------------------------------------------------------------------------------------------------------

def vaults(k, x0, x1, y0, y1, n, z, rise, rib=0.5, mat="vault"):
    """n cross vaults in a row over a passage, with a flat arch between two of them; at level 2 a flat ceiling."""
    s = (x1 - x0) / n
    with k.use(mat):
        if k.lod == 2:
            return k.flat([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z + rise, up=False)
        for i in range(n):
            a, b = x0 + s * i, x0 + s * (i + 1)
            g8.groin(k, a, b, y0, y1, z, rise, 6)
            if i and k.lod == 0:
                t = np.linspace(0, math.pi, 7)
                Y, Z = (y0 + y1) / 2 - (y1 - y0) / 2 * np.cos(t), z + (rise - 0.14) * np.sin(t)
                q = []
                for j in range(6):
                    u, v = (Y[j], Z[j]), (Y[j + 1], Z[j + 1])
                    q.append([(a - rib / 2, *v), (a + rib / 2, *v), (a + rib / 2, *u), (a - rib / 2, *u)])
                    for x, flip in ((a - rib / 2, 1), (a + rib / 2, -1)):
                        q.append([(x, *u), (x, u[0], u[1] + 0.35), (x, v[0], v[1] + 0.35), (x, *v)][::flip])
                lv.quads(k, q)


# ---- roofs -------------------------------------------------------------------------------------------------------------------------------

def hip(k, x0, x1, y0, y1, z0, z1, ridge):
    """Hipped roof over a rectangle with a ridge along x; ridge: how much shorter it is at each end."""
    ym, a, b = (y0 + y1) / 2, x0 + ridge, x1 - ridge
    lv.quads(k, [[(x0, y0, z0), (x1, y0, z0), (b, ym, z1), (a, ym, z1)], [(x1, y1, z0), (x0, y1, z0), (a, ym, z1), (b, ym, z1)]])
    lv.tris(k, [[(x1, y0, z0), (x1, y1, z0), (b, ym, z1)], [(x0, y1, z0), (x0, y0, z0), (a, ym, z1)]])


def dormer(k, x, y, z, w=1.3, h=0.9, d=1.6, roof="roof", wall="wood", glass="glass", rise=0.7, over=0.2):
    """Small dormer with a hipped roof; the frame looks towards -y, (x, y, z) is the middle of its sill, d how deep it reaches into the roof."""
    if k.lod == 2:
        return
    with k.at(x, y, z):
        with k.use(wall):
            lv.quads(k, [[(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)]])
            lv.tris(k, [[(w / 2, 0, 0), (w / 2, d, h), (w / 2, 0, h)], [(-w / 2, d, h), (-w / 2, 0, 0), (-w / 2, 0, h)]])
        if k.lod == 0:
            pane(k, sbox(-w / 2 + 0.16, 0.1, w / 2 - 0.16, h - 0.08), -0.03, glass)
        with k.use(roof):
            a, t = w / 2 + over, h + rise
            back = d * t / h
            lv.quads(k, [[(a, -over, h), (a, d, h), (0, back, t), (0, w * 0.35, t)], [(-a, d, h), (-a, -over, h), (0, w * 0.35, t), (0, back, t)]])
            lv.tris(k, [[(-a, -over, h), (a, -over, h), (0, w * 0.35, t)]])
            if k.lod == 0:
                lv.quads(k, [[(-a, -over, h), (-a, d * 0.8, h), (a, d * 0.8, h), (a, -over, h)]])


def knob(k, x, y, z, h=1.4, r=0.28, mat="copper", n=6):
    """Ball with a spike on a roof."""
    if k.lod == 2 or k.lod and h < 1:
        return
    with k.use(mat), k.nocollide():
        k.lathe([(r * 0.5, 0), (r, h * 0.4), (r * 0.3, h * 0.62), (0, h)], n if k.lod == 0 else 4, x, y, z, crease=50)


# ---- plans -------------------------------------------------------------------------------------------------------------------------------

def point(a, b, d):
    """Point d metres from a towards b."""
    L = math.dist(a, b)
    return a[0] + (b[0] - a[0]) * d / L, a[1] + (b[1] - a[1]) * d / L


def ring_cornice(k, ring, *args, **kw):
    mould(k, ring, *args, closed=True, **kw)


def compare(build, path, photo, eye, at, fov, crop=None, height=800, lod=0, **kw):
    """Preview from the place of a photograph beside the photograph. fov: vertical angle in degrees of the cropped picture."""
    from PIL import Image

    from kit.kit import preview
    a = Image.open(photo).convert("RGB")
    a = a.crop(crop) if crop else a
    w = round(a.width * height / a.height)
    preview(build, path, views=[(eye, at, fov)], size=(w, height), lod=lod, **kw)
    b = Image.open(path)
    s = Image.new("RGB", (2 * w + 8, height), "white")
    s.paste(a.resize((w, height)), (0, 0)); s.paste(b, (w + 8, 0))
    s.save(path)



def paved(k, ground, area, inside, mat, kerb, edges, step=8.0, lift=0.12, wide=0.25):
    """Floor that a model brings itself (export(cut=[area])) where the map knows a lawn and the photograph shows paving: it follows the ground of the city `ground` (shared_ground.Ground),
    `lift` above it like every pavement. inside: polygon under the building, left out. edges: lines along which a kerb of the material `kerb` runs, `wide` metres wide."""
    area, step = Polygon(area), step if k.lod < 2 else 3 * step
    free = area.difference(Polygon(inside)); stone = unary_union([LineString(e).buffer(wide, cap_style=3, join_style=2) for e in edges]).intersection(free) if k.lod < 2 else Polygon()
    x0, y0, x1, y1 = free.bounds
    for m, g in ((mat, free.difference(stone)), (kerb, stone)):
        with k.use(m):
            for x in np.arange(math.floor(x0 / step) * step, x1, step):
                for y in np.arange(math.floor(y0 / step) * step, y1, step):
                    for p in _parts(g.intersection(sbox(x, y, x + step, y + step))):
                        if p.area < 1e-3:
                            continue
                        v, f = _earcut(p)
                        k.mesh(np.column_stack([v, ground(v[:, 0], v[:, 1]) + lift]), f)
                        r = np.array(orient(p, 1.0).exterior.coords)
                        for a, b in zip(r[:-1], r[1:]):                    # the edge of the floor reaches 0.4 m down, as that of the city does
                            if area.exterior.distance(Point((a + b) / 2)) < 1e-5:
                                za, zb = (float(ground(*q)) + lift for q in (a, b))
                                k.face([(*a, za - 0.4), (*b, zb - 0.4), (*b, zb), (*a, za)])


def write(name, build, refine=(6.0, 32.0, 0.28, 1), **kw):
    """lv.write with fewer triangles split for the light: the walls of these houses have many openings and are in small pieces already."""
    lv.REFINE[:2] = refine, (12.0, 60.0, 0.3, 1)
    lv.HIDDEN = 1.0                                                  # drop_hidden looks at seven points of a face only: a long sliver of a wall whose ends lie behind two sills was dropped, a hole in the wall
    lv.write(name, build, **kw)
