"""Traffic signs and posts with street names.  Also the tools for flat pictures (letters, pictograms, plates, posts) that stops.py and boards.py use.

    python props/signs.py                      all kinds of this file
    python props/signs.py sign_stop ...        only these
    python props/signs.py preview DIR [names]  quick contact sheets without a browser

A picture is a list of layers (material, shapely polygon in x and z), each 2 mm before the last one.  No kind has a texture.
Letters are outlines of free fonts (SIL Open Font Licence) in RAW/fonts; docs/sources/street.md says where they come from.
Signs in Budapest: zinc grey tubes of 60 mm, plates of aluminium with a folded edge, lower edge about 2.2 m above the pavement, grey backs with two rails.
"""
import functools
import math
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
from kit import Kit, export  # noqa: E402,F401
from kit.kit import _earcut, _parts, preview  # noqa: E402

FONTS = common.RAW / "fonts"
FONT = {"bold": "Barlow-Bold.ttf", "semi": "Barlow-SemiBold.ttf", "medium": "Barlow-Medium.ttf", "narrow": "BarlowCondensed-Bold.ttf", "narrow_semi": "BarlowCondensed-SemiBold.ttf",
        "fat": "AbrilFatface-Regular.ttf"}
STEP = 0.002                                                       # metres between two layers of a picture
TOL = (0.0012, 0.004, 0.02)                                        # by how much an outline may be simplified, for each level
RAYS = (64, 32, 16)                                                # rays for the baked light: small things need few

# colours that all signs share, name: (colour, roughness, metal)
COLOURS = {
    "zinc": ("#878c8e", 0.55, 0.35), "alu": ("#a3a7a8", 0.5, 0.3), "white": ("#e4e5e1", 0.45, 0), "black": ("#1d1e20", 0.5, 0), "red": ("#b01f27", 0.45, 0), "blue": ("#1d5fae", 0.45, 0),
    "navy": ("#1d3560", 0.5, 0), "yellow": ("#eebb1c", 0.5, 0), "grey": ("#6b6f72", 0.6, 0), "green": ("#1f6b45", 0.5, 0), "plastic": ("#26282a", 0.7, 0),
}


def colours(k, *names):
    """Defines materials from COLOURS."""
    for n in names:
        c, rough, metal = COLOURS[n]
        k.material(n, c, rough=rough, metal=metal, vary=0.05)


# ---- shapes in the plane of a sign: x to the right, z up ----
def rnd(w, h, r=0.03, x=0.0, z=0.0, n=3):
    """Rectangle with round corners, centred on x, z."""
    r = min(r, w / 2, h / 2)
    if r <= 0:
        return box(x - w / 2, z - h / 2, x + w / 2, z + h / 2)
    return box(x - w / 2 + r, z - h / 2 + r, x + w / 2 - r, z + h / 2 - r).buffer(r, quad_segs=n)


def disc(r, x=0.0, z=0.0, n=24, start=0.0):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) + math.radians(start)
    return Polygon(np.column_stack([x + r * np.cos(a), z + r * np.sin(a)]))


def bar(a, b, w):
    """Straight stroke of width w with square ends."""
    return LineString([a, b]).buffer(w / 2, cap_style="flat")


def limb(points, widths, n=3):
    """Limb of a pictogram: round joints of the given widths."""
    c = [Point(p).buffer(w / 2, quad_segs=n) for p, w in zip(points, widths)]
    return shapely.union_all([shapely.MultiPolygon([a, b]).convex_hull for a, b in zip(c, c[1:])])


def moved(g, x=0.0, z=0.0, s=1.0, sx=None, turn=0.0):
    """Scaled about the origin, turned (degrees), then moved."""
    g = affinity.scale(g, sx if sx is not None else s, s, origin=(0, 0))
    if turn:
        g = affinity.rotate(g, turn, origin=(0, 0))
    return affinity.translate(g, x, z)


@functools.lru_cache(None)
def _font(name):
    from fontTools.ttLib import TTFont
    f = TTFont(FONTS / FONT[name])
    return f, f.getGlyphSet(), f.getBestCmap(), f["OS/2"].sCapHeight


@functools.lru_cache(None)
def glyph(font, ch):
    """-> outline in units of the height of a capital letter, advance."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    f, glyphs, cmap, cap = _font(font)
    if ord(ch) not in cmap:
        raise ValueError(f"{FONT[font]} has no letter {ch!r}")
    g = glyphs[cmap[ord(ch)]]
    pen = DecomposingRecordingPen(glyphs)
    g.draw(pen)
    rings, p = [], []
    for op, a in pen.value:
        if op == "moveTo":
            p = [a[0]]
        elif op == "lineTo":
            p.append(a[0])
        elif op == "qCurveTo":
            q = list(a)
            if q[-1] is None:                                       # a loop without a point on the curve: begin half way between two control points
                p = [tuple((np.array(q[0]) + np.array(q[-2])) / 2)]
                q[-1] = p[0]
            for i in range(len(q) - 1):                             # points on the curve between two control points
                c, e = np.array(q[i]), np.array(q[i + 1])
                e = e if i == len(q) - 2 else (c + e) / 2
                s = np.array(p[-1])
                p += [tuple((1 - t) ** 2 * s + 2 * t * (1 - t) * c + t * t * e) for t in (0.25, 0.5, 0.75, 1.0)]
        elif op == "closePath":
            rings.append(np.array(p) / cap)
        else:
            raise ValueError(f"outline with {op}")
    area = lambda r: 0.5 * np.sum(r[:, 0] * np.roll(r[:, 1], -1) - np.roll(r[:, 0], -1) * r[:, 1])
    solid, holes = [Polygon(r).buffer(0) for r in rings if area(r) < 0], [Polygon(r).buffer(0) for r in rings if area(r) > 0]
    out = shapely.union_all(solid)
    return (out.difference(shapely.union_all(holes)) if holes else out), g.width / cap


def text(s, h, x=0.0, z=0.0, font="bold", align=0.5, gap=0.0, wide=1.0):
    """Outline of a line of text: h = height of a capital letter, z = foot of the letters, align 0 left, 0.5 middle, 1 right of x; gap: extra space between letters, in capitals."""
    at, out = 0.0, []
    for ch in s:
        g, w = glyph(font, ch) if ch != " " else (None, 0.28)
        if g is not None:
            out.append(affinity.translate(g, at, 0))
        at += w + gap
    at -= gap
    return moved(shapely.union_all(out), x - align * at * h * wide, z, h, h * wide)


def words(x0, x1, z, h, seed, share=0.9, long=(1.5, 5.0)):
    """A line of small print as bars: lengths of the words in multiples of h."""
    r, x, out = np.random.default_rng(seed), x0, []
    end = x0 + (x1 - x0) * share
    while x < end - h:
        w = min(r.uniform(*long) * h, end - x)
        out.append(box(x, z, x + w, z + h))
        x += w + h * 0.7
    return MultiPolygon(out)


def print_(x0, x1, z1, z0, h, step, seed, share=(0.6, 1.0)):
    """A block of small print from z1 down to z0."""
    r, out, z = np.random.default_rng(seed), [], z1 - h
    while z >= z0 - 1e-6:
        out += list(words(x0, x1, z, h, r.integers(1 << 30), r.uniform(*share)).geoms)
        z -= step
    return MultiPolygon(out)


# ---- from shapes to triangles ----
def lay(k, geom, y=0.0, tol=None, back=False):
    """Flat geometry in the plane y, looking to -y (or to +y and mirrored, so that it reads the right way)."""
    t = TOL[k.lod] if tol is None else tol
    for p in _parts(geom.simplify(t)):
        if k.lod and p.area < (0.0, 1e-4, 4e-3)[k.lod]:
            continue
        v, f = _earcut(p)
        x = -v[:, 0] if back else v[:, 0]
        k.mesh(np.column_stack([x, np.full(len(v), y), v[:, 1]]), f, n=np.tile((0, 1.0 if back else -1.0, 0), (len(v), 1)))


def picture(k, layers, y=0.0, tol=None, back=False, step=STEP):
    for i, (mat, g) in enumerate(layers):
        with k.use(mat):
            lay(k, g, y + i * step if back else y - i * step, tol, back)


def rim(k, shape, y0, y1, tol=None):
    """Edge of a plate between the planes y0 (front) and y1 (back)."""
    c = np.asarray(shapely.geometry.polygon.orient(shape.simplify(TOL[k.lod] if tol is None else tol)).exterior.coords)
    for a, b in zip(c[:-1], c[1:]):
        k.mesh([[a[0], y0, a[1]], [a[0], y1, a[1]], [b[0], y1, b[1]], [b[0], y0, b[1]]], [[0, 1, 2], [0, 2, 3]])


def tube(k, h, r=0.03, x=0.0, y=0.0, z=0.0, n=8, cap="plastic"):
    """Upright tube with a flat cap.  At level 2 three sides, a little thicker, because less than a pixel remains of it."""
    if k.lod == 2:
        a = np.radians([90, 210, 330])
        c = np.column_stack([x + 1.35 * r * np.cos(a), y + 1.35 * r * np.sin(a)])
        nn = np.column_stack([np.cos(a), np.sin(a), np.zeros(3)])
        v = np.concatenate([np.column_stack([c, np.full(3, z)]), np.column_stack([c, np.full(3, z + h)])])
        k.mesh(v, [t for i in range(3) for j in [(i + 1) % 3] for t in ([i, j, j + 3], [i, j + 3, i + 3])], n=np.tile(nn, (2, 1)))
        return
    m = n if k.lod == 0 else 5
    a = np.linspace(0, 2 * math.pi, m + 1)
    nn = np.column_stack([np.cos(a), np.sin(a), np.zeros(m + 1)])
    c = nn * r + [x, y, 0]
    v = np.concatenate([c + [0, 0, z], c + [0, 0, z + h]])
    k.mesh(v, [t for i in range(m) for t in ([i, i + 1, i + m + 2], [i, i + m + 2, i + m + 1])], n=np.tile(nn, (2, 1)))
    if k.lod == 0 and cap:
        with k.use(cap):
            k.lathe([(r * 1.08, 0), (r * 1.08, 0.02), (0, 0.03)], n, x, y, z + h - 0.005)


POST = 0.03                                                        # radius of a sign post
FACE = -0.055                                                      # plane of the front of a plate


def plate(k, shape, layers, z, back="alu", rails=True, y=FACE, post=True, flange=0.018, label=True):
    """A sign on its post: outline and picture around the middle of the plate at height z."""
    with k.at(0, 0, z):
        picture(k, layers, y)
        with k.use(back):
            lay(k, affinity.scale(shape, -1, 1, origin=(0, 0)), y + (flange if k.lod == 0 else 0.004), back=True)
        if k.lod or not post:
            return
        x0, z0, x1, z1 = shape.bounds
        with k.use(back):
            rim(k, shape, y, y + flange)
            if rails:
                for q in ((0.26, 0.74) if z1 - z0 > 0.4 else (0.5,)):
                    h = z0 + (z1 - z0) * q
                    cut = shape.intersection(LineString([(x0, h), (x1, h)])).bounds
                    w = (cut[2] - cut[0]) * 0.84
                    k.box(w, 0.014, 0.03, (cut[0] + cut[2]) / 2, y + flange + 0.007, h - 0.015, bottom=True)
        if rails:
            with k.use("zinc"):
                for q in ((0.26, 0.74) if z1 - z0 > 0.4 else (0.5,)):
                    k.lathe([(POST + 0.006, 0), (POST + 0.006, 0.026)], 8, 0, 0, z0 + (z1 - z0) * q - 0.013)          # clamp
        if label:
            with k.use("white"):                                    # the maker's label
                lay(k, box(0.07, -0.02, 0.14, 0.03), y + flange + STEP, back=True)


def foot(k, r=POST):
    """Where the post leaves the pavement: a flat collar."""
    if k.lod == 0:
        k.lathe([(r + 0.05, 0), (r + 0.045, 0.012), (r, 0.03)], 8)


def sign(k, shape, layers, z, h):
    with k.use("zinc"):
        tube(k, h)
        foot(k)
    plate(k, shape, layers, z)


# ---- pictograms, about 1 high, foot at z = 0 ----
def walker():
    """Man who walks to the left."""
    return shapely.union_all([Point(-0.035, 0.905).buffer(0.085, quad_segs=4), limb([(0.0, 0.745), (0.03, 0.47)], [0.17, 0.15]),
                              limb([(0.02, 0.47), (-0.1, 0.27), (-0.17, 0.05)], [0.13, 0.10, 0.075]), limb([(-0.17, 0.035), (-0.25, 0.03)], [0.07, 0.05]),
                              limb([(0.04, 0.47), (0.12, 0.25), (0.25, 0.09)], [0.13, 0.10, 0.075]), limb([(0.25, 0.08), (0.21, 0.02)], [0.07, 0.05]),
                              limb([(-0.03, 0.77), (-0.14, 0.60), (-0.25, 0.50)], [0.09, 0.075, 0.06]), limb([(0.04, 0.77), (0.14, 0.59), (0.17, 0.44)], [0.09, 0.075, 0.06])])


def child():
    """Child who runs to the left."""
    return shapely.union_all([Point(-0.06, 0.88).buffer(0.11, quad_segs=3), limb([(0.0, 0.70), (0.04, 0.42)], [0.17, 0.15]), limb([(0.02, 0.42), (-0.17, 0.30), (-0.2, 0.05)], [0.13, 0.1, 0.08]),
                              limb([(0.05, 0.42), (0.18, 0.24), (0.36, 0.2)], [0.13, 0.1, 0.08]), limb([(0.0, 0.70), (-0.26, 0.66)], [0.09, 0.07]), limb([(0.02, 0.70), (0.2, 0.56)], [0.09, 0.07])])


def car_side():
    """Car from the side, 1 long, 0.36 high."""
    body = Polygon([(0.0, 0.08), (0.0, 0.17), (0.03, 0.21), (0.2, 0.235), (0.33, 0.35), (0.66, 0.36), (0.83, 0.235), (0.97, 0.21), (1.0, 0.17), (1.0, 0.08)])
    return shapely.union_all([body, Point(0.21, 0.08).buffer(0.08, quad_segs=3), Point(0.79, 0.08).buffer(0.08, quad_segs=3)]).difference(shapely.union_all([Polygon([(0.26, 0.24), (0.355, 0.32), (0.48, 0.325), (0.48, 0.24)]), Polygon([(0.52, 0.24), (0.52, 0.325), (0.64, 0.325), (0.75, 0.24)])]))


def house():
    """Gable house with a chimney, 1 wide, 1 high."""
    h = shapely.union_all([box(-0.38, 0, 0.38, 0.62), Polygon([(-0.52, 0.55), (0, 1.0), (0.52, 0.55), (0.52, 0.47), (-0.52, 0.47)]), box(0.2, 0.7, 0.32, 1.0)])
    return h.difference(shapely.union_all([box(-0.25, 0.26, -0.06, 0.46), box(0.07, 0, 0.25, 0.42)]))


def arrow(length, shaft, head, head_l):
    """Upright arrow around the origin."""
    a, b = -length / 2, length / 2
    return Polygon([(-shaft / 2, a), (shaft / 2, a), (shaft / 2, b - head_l), (head / 2, b - head_l), (0, b), (-head / 2, b - head_l), (-shaft / 2, b - head_l)])


# ---- the signs ----
LOW = 2.2                                                          # lower edge of the lowest plate


def sign_stop(k):
    colours(k, "zinc", "alu", "red", "white", "plastic")
    r = 0.36
    outer, z = disc(r / math.cos(math.pi / 8), n=8, start=22.5), LOW + r
    if k.lod == 2:
        layers = [("white", outer), ("red", disc(0.36, n=8, start=22.5)), ("white", box(-0.25, -0.09, 0.25, 0.09))]
    else:
        layers = [("white", outer), ("red", disc((r - 0.022) / math.cos(math.pi / 8), n=8, start=22.5)), ("white", text("STOP", 0.235, 0, -0.1175, "narrow", gap=0.04, wide=1.0))]
    sign(k, outer, layers, z, z + r + 0.02)


def sign_give_way(k):
    colours(k, "zinc", "alu", "red", "white", "plastic")
    s = 0.9
    h = s * math.sqrt(3) / 2
    tri = Polygon([(-s / 2, h / 3), (s / 2, h / 3), (0, -2 * h / 3)])
    corner = lambda d, r: tri.buffer(-d - r, join_style="mitre").buffer(r, quad_segs=2 if k.lod == 0 else 1) if k.lod < 2 else tri.buffer(-d - 0.02, join_style="mitre")
    outer, z = corner(0, 0.035), LOW + 2 * h / 3 - 0.05
    sign(k, outer, [("white", outer), ("red", corner(0.008, 0.03)), ("white", corner(0.088, 0.012))], z, z + h / 3 + 0.03)


def sign_crossing(k):
    colours(k, "zinc", "alu", "blue", "white", "black", "plastic")
    s, z = 0.62, LOW + 0.31
    outer = rnd(s, s, 0.035, n=2) if k.lod < 2 else box(-s / 2, -s / 2, s / 2, s / 2)
    tri = Polygon([(-0.255, -0.215), (0.255, -0.215), (0, 0.235)])
    layers = [("white", outer), ("blue", rnd(s - 0.02, s - 0.02, 0.028, n=2)), ("white", tri)] if k.lod < 2 else [("blue", outer), ("white", tri)]
    if k.lod == 2:
        layers.append(("black", Polygon([(-0.09, -0.17), (0.09, -0.17), (0.02, 0.08), (-0.03, 0.08)])))
    else:
        stripes = MultiPolygon([Polygon([(x, -0.2), (x + 0.035, -0.2), (x * 0.9 + 0.03, -0.165), (x * 0.9, -0.165)]) for x in np.arange(-0.21, 0.2, 0.077)])
        layers += [("black", shapely.union_all([moved(walker(), 0.005, -0.165, 0.30), stripes]))]
    sign(k, outer, layers, z, z + s / 2 + 0.02)


def sign_one_way(k):
    colours(k, "zinc", "alu", "blue", "white", "plastic")
    w, h = 0.6, 0.6
    z = LOW + 0.05 + h / 2
    outer = rnd(w, h, 0.035, n=2) if k.lod < 2 else box(-w / 2, -h / 2, w / 2, h / 2)
    a = arrow(0.46, 0.115, 0.30, 0.17)
    layers = [("white", outer), ("blue", rnd(w - 0.02, h - 0.02, 0.028, n=2)), ("white", a)] if k.lod < 2 else [("blue", outer), ("white", a)]
    sign(k, outer, layers, z, z + h / 2 + 0.02)


def sign_no_entry(k):
    colours(k, "zinc", "alu", "red", "white", "plastic")
    r, z, n = 0.3, LOW + 0.35, k.seg(28)
    outer = disc(r, n=n)
    layers = [("white", outer), ("red", disc(r - 0.012, n=n)), ("white", rnd(0.46, 0.115, 0.008, n=1))] if k.lod < 2 else [("red", outer), ("white", box(-0.23, -0.06, 0.23, 0.06))]
    sign(k, outer, layers, z, z + r + 0.02)


def sign_zone_30(k):
    colours(k, "zinc", "alu", "white", "black", "red", "plastic")
    w, h, n = 0.6, 0.9, k.seg(28)
    z, zr = LOW + h / 2, 0.13
    outer = rnd(w, h, 0.035, n=2) if k.lod < 2 else box(-w / 2, -h / 2, w / 2, h / 2)
    if k.lod == 2:
        layers = [("white", outer), ("red", disc(0.255, 0, zr, n)), ("white", disc(0.18, 0, zr, n)), ("black", box(-0.12, zr - 0.07, 0.12, zr + 0.07)), ("black", box(-0.2, -0.36, 0.2, -0.25))]
    else:
        frame = rnd(w - 0.024, h - 0.024, 0.026, n=2).difference(rnd(w - 0.044, h - 0.044, 0.018, n=2))
        ring = disc(0.25, 0, zr, n).difference(disc(0.187, 0, zr, n))
        layers = [("white", outer), ("black", frame if k.lod == 0 else MultiPolygon()), ("red", ring), ("black", shapely.union_all([text("30", 0.205, 0, zr - 0.1025, "narrow", gap=0.02, wide=1.05), text("ZÓNA", 0.115, 0, -0.355, "semi", gap=0.05)]))]
    sign(k, outer, layers, z, z + h / 2 + 0.02)


def sign_living_street(k):
    colours(k, "zinc", "alu", "blue", "white", "plastic")
    w, h = 0.9, 0.62
    z = LOW + h / 2
    outer = rnd(w, h, 0.035, n=2) if k.lod < 2 else box(-w / 2, -h / 2, w / 2, h / 2)
    if k.lod == 2:
        layers = [("blue", outer), ("white", Polygon([(0.08, -0.05), (0.38, -0.05), (0.38, 0.13), (0.23, 0.25), (0.08, 0.13)])), ("white", box(-0.32, -0.24, -0.2, 0.2)), ("white", box(0.0, -0.24, 0.36, -0.13))]
    else:
        art = shapely.union_all([moved(house(), 0.235, -0.02, 0.29), moved(walker(), -0.27, -0.22, 0.44, 0.40), moved(child(), -0.02, -0.215, 0.235), moved(car_side(), 0.07, -0.235, 0.34), Point(-0.125, -0.185).buffer(0.024, quad_segs=2)])
        layers = [("white", outer), ("blue", rnd(w - 0.02, h - 0.02, 0.028, n=2)), ("white", art)]
    sign(k, outer, layers, z, z + h / 2 + 0.02)


def sign_city_limit(k):
    colours(k, "zinc", "alu", "white", "black", "plastic")
    w, h, z = 1.7, 0.5, 1.95
    outer = rnd(w, h, 0.04, n=2) if k.lod < 2 else box(-w / 2, -h / 2, w / 2, h / 2)
    frame = rnd(w - 0.03, h - 0.03, 0.03, n=2).difference(rnd(w - 0.075, h - 0.075, 0.02, n=2)) if k.lod < 2 else MultiPolygon()
    layers = [("white", outer), ("black", frame), ("black", text("BUDAPEST", 0.2, 0, -0.1, "semi", gap=0.04) if k.lod < 2 else box(-0.7, -0.09, 0.7, 0.09))]
    with k.use("zinc"):
        for s in k.mirrored("x"):
            with k.at(0.58, 0):
                tube(k, z + h / 2 + 0.03)
                foot(k)
    plate(k, outer, layers, z, rails=False)
    if k.lod == 0:
        with k.use("alu"):
            for s in (-0.15, 0.15):
                k.box(1.5, 0.014, 0.03, 0, FACE + 0.025, z + s, bottom=True)


def sign_parking(k):
    colours(k, "zinc", "alu", "blue", "white", "black", "plastic")
    s = 0.6
    z = LOW + 0.36 + s / 2
    outer = rnd(s, s, 0.035, n=2) if k.lod < 2 else box(-s / 2, -s / 2, s / 2, s / 2)
    p = text("P", 0.4, 0.01, -0.2, "bold", wide=1.05) if k.lod < 2 else box(-0.1, -0.18, 0.1, 0.18)
    sign(k, outer, [("white", outer), ("blue", rnd(s - 0.02, s - 0.02, 0.028, n=2)), ("white", p)] if k.lod < 2 else [("blue", outer), ("white", p)], z, z + s / 2 + 0.02)
    low = rnd(0.6, 0.33, 0.02, n=1)
    more = [("white", low)]
    if k.lod == 0:
        hammer = shapely.union_all([moved(shapely.union_all([box(-0.012, -0.10, 0.012, 0.075), box(-0.045, 0.062, 0.05, 0.098)]), -0.21, 0.055, 0.62, turn=t) for t in (45, -45)])
        more += [("black", shapely.union_all([rnd(0.585, 0.315, 0.015, n=1).difference(rnd(0.572, 0.302, 0.01, n=1)), hammer, text("8 – 20 h", 0.085, 0.055, 0.025, "semi"), words(-0.24, 0.24, -0.045, 0.028, 4, 1.0), words(-0.24, 0.24, -0.10, 0.028, 9, 0.8)]))]
    elif k.lod == 1:
        more += [("black", MultiPolygon([box(-0.2, 0.03, 0.2, 0.1), box(-0.22, -0.09, 0.2, -0.04)]))]
    plate(k, low, more, LOW + 0.165, label=False)


def name_plate(k, name, kind, right):
    """White enamel plate with a thin blue frame that begins at the post: a line for the district and one for the name.  The name is worn: the outlines of its letters are too
    coarse to be read (the plate stands at thousands of corners).  right: side of the post on which it is seen."""
    w, h, s = 0.80, 0.32, 1 if right else -1
    x = s * (w / 2 + 0.04)
    outer = rnd(w, h, 0.012, x, 0, 1)
    layers = [("white", outer)]
    if k.lod == 0:
        layers.append(("blue", rnd(w - 0.018, h - 0.018, 0.01, x, 0, 1).difference(rnd(w - 0.032, h - 0.032, 0.006, x, 0, 1))))
        a, b = text(name, 0.085, x - 0.345, -0.095, "narrow_semi", 0, gap=0.07), text(kind, 0.085, x + 0.345, -0.095, "narrow_semi", 1, gap=0.07)
        layers += [("black", shapely.union_all([a.simplify(0.014).buffer(0), b])), ("blue", words(x - 0.13, x + 0.14, 0.075, 0.032, len(name), 1.0, (2, 4)))]
    elif k.lod == 1:
        layers += [("black", MultiPolygon([box(x - 0.34, -0.09, x + 0.10, -0.02), box(x + 0.16, -0.09, x + 0.33, -0.02)]))]
    return outer, layers


def sign_street_name(k):
    colours(k, "zinc", "alu", "white", "blue", "black", "plastic")
    with k.use("zinc"):
        tube(k, 2.72)
        foot(k)
    for z, yaw, name, kind in ((2.52, 0, "Kernheb", "utca"), (2.17, 90, "Harsenbo", "utca")):
        with k.at(0, 0, z, yaw=yaw):
            for back in (False, True):                              # both sides carry the name
                outer, layers = name_plate(k, name, kind, not back)
                with k.at(yaw=180 if back else 0):
                    picture(k, layers, -0.008)
                if k.lod == 0 and not back:
                    with k.use("alu"):
                        rim(k, outer, -0.008, 0.008)
                        for q in (-0.12, 0.10):                     # clamps
                            k.box(0.10, 0.035, 0.03, 0.045, 0, q, bottom=True), k.lathe([(POST + 0.006, 0), (POST + 0.006, 0.03)], 8, 0, 0, q)


KINDS = {n: f for n, f in globals().items() if n.startswith("sign_")}


def run(kinds, info=None):
    """Command line of the three files with signs, stops and boards."""
    a = sys.argv[1:]
    if a[:1] == ["preview"]:
        d = Path(a[1])
        d.mkdir(parents=True, exist_ok=True)
        for n in a[2:] or kinds:
            for lod in (0, 1, 2):
                preview(kinds[n], d / f"{n}_{lod}.png", size=(420, 300), lod=lod)
        return
    for n in a or kinds:
        export(n, kinds[n], group="props", rays=RAYS, info={"edges": (info or {}).get(n, [])}, solid_level=(info or {}).get((n, "solid"), 1))


if __name__ == "__main__":
    run(KINDS)
