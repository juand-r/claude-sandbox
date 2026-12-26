"""Advertising columns, billboards, posters, maps, guideposts, flags, kiosks and market stalls.

    python props/boards.py                     all kinds of this file
    python props/boards.py column ...          only these
    python props/boards.py preview DIR [names]

All posters are inventions of ours: coloured fields, simple figures, one large Hungarian word.  A design is a function (w, h, d) -> layers [(ink, polygon)] in a frame
with its lower left corner in 0, 0; d is the level of detail.  The same designs go round columns, into lit cases, onto billboards and into the shelters of stops.py.
The columns are dark blue with a wide brim, as on photographs of 2013 to 2026 (docs/sources/street.md), not green.
"""
import contextlib
import math

import numpy as np
import shapely
import shapely.affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box

from grain import along_posts
from signs import RAYS, STEP, TOL, Kit, arrow, bar, colours, disc, export, foot, glyph, lay, limb, moved, picture, plate, print_, rim, rnd, run, text, tube, words  # noqa: F401
from kit.kit import _earcut, _parts

# ---- inks and designs of the posters ----
INKS = {"cream": "#e6dcc4", "paper": "#deded8", "ink": "#24252b", "red": "#ad2f2a", "orange": "#d07a30", "yellow": "#dcb23c", "blue": "#2c5a8f", "navy": "#212d49", "teal": "#2f7672", "green": "#4a7748",
        "pink": "#cc9a9c", "violet": "#57427a", "sky": "#8fb3c6", "wine": "#7c2230"}


def inks(k, lit=0.0):
    """Materials p_<ink>.  lit > 0: the posters are lit from behind at night."""
    for n, c in INKS.items():
        k.material("p_" + n, c, rough=0.75, vary=0.05, **(dict(kind="light", lit=lit) if lit else {}))


def fit(word, w, h, font="narrow", x=0.0, z=0.0, align=0.5, wide=1.0):
    """The word as large as it can be in w x h, but never wider than its letters allow; -> (outline, height)."""
    long = sum(glyph(font, c)[1] if c != " " else 0.28 for c in word) * wide
    s = min(h, w / long)
    return text(word, s, x, z, font, align, wide=wide), s


def small_print(d, x0, x1, z1, z0, h, step, seed, share=(0.6, 1.0)):
    return print_(x0, x1, z1, z0, h, step, seed, share) if d == 0 else MultiPolygon([box(x0, z1 - h - step * i * 2, x0 + (x1 - x0) * 0.85, z1 - step * i * 2) for i in range(max(1, int((z1 - z0) / step / 2)))]) if d == 1 else MultiPolygon()


def poster_concert(w, h, d):
    m = min(w, h)
    n = (28, 14, 6)[d]
    cx, cz, out = w * 0.5, h * 0.66, [("navy", box(0, 0, w, h))]
    for r, c in ((0.40, "red"), (0.31, "orange"), (0.215, "yellow"), (0.10, "cream"))[: (4, 4, 2)[d]]:
        out.append((c, disc(r * m, cx, cz, n)))
    if d < 2:
        out.append(("navy", MultiPolygon([box(cx - 0.42 * m, cz - q * m, cx + 0.42 * m, cz - (q - 0.028) * m) for q in (0.36, 0.28, 0.20, 0.12)])))
        t, s = fit("KONCERT", w * 0.86, h * 0.13, x=cx, z=h * 0.16)
        out += [("cream", t), ("yellow", small_print(d, w * 0.08, w * 0.92, h * 0.13, h * 0.04, h * 0.016, h * 0.03, 3))]
    return out


def poster_theatre(w, h, d):
    out, m, cx, cz = [("wine", box(0, 0, w, h))], min(w, h), w * 0.5, h * 0.56
    if d < 2:                                                       # folds of a curtain
        n = 7
        out.append(("red", MultiPolygon([Polygon([(w * (i + 0.12) / n, h * 0.27), (w * (i + 0.55) / n, h * 0.27), (w * (i + 0.62) / n, h), (w * (i + 0.2) / n, h)]) for i in range(n)])))
    q = 6 if d == 0 else 3 if d == 1 else 1
    face = shapely.union_all([Point(0, 0.02).buffer(0.24, quad_segs=q), Polygon([(-0.235, 0.0), (0.235, 0.0), (0.12, -0.32), (0, -0.37), (-0.12, -0.32)])])
    holes = [moved(Point(0, 0).buffer(0.055, quad_segs=2), s * 0.1, 0.03, 0.8, 1.35, turn=-s * 12) for s in (-1, 1)] + [LineString([(-0.12, -0.13), (-0.06, -0.185), (0.06, -0.185), (0.12, -0.13)]).buffer(0.024, quad_segs=1)]
    out.append(("cream", moved(face if d == 2 else face.difference(shapely.union_all(holes)), cx, cz, m * 1.15, turn=-8)))
    if d < 2:
        out += [("wine", box(0, 0, w, h * 0.27)), ("cream", fit("SZÍNHÁZ", w * 0.88, h * 0.12, x=cx, z=h * 0.11)[0]), ("pink", small_print(d, w * 0.08, w * 0.92, h * 0.085, h * 0.02, h * 0.014, h * 0.027, 11))]
    return out


def poster_exhibition(w, h, d):
    m, n = min(w, h), (24, 12, 8)[d]
    out = [("cream", box(0, 0, w, h)), ("red", disc(0.27 * m, w * 0.36, h * 0.70, n)), ("ink", Polygon([(w * 0.12, h * 0.34), (w * 0.24, h * 0.34), (w * 0.95, h * 0.93), (w * 0.83, h * 0.93)]))]
    if d < 2:
        out += [("blue", moved(shapely.intersection(disc(0.30, n=n), box(0, -1, 1, 0)), w * 0.55, h * 0.62, m)), ("yellow", box(w * 0.10, h * 0.42, w * 0.33, h * 0.42 + w * 0.10)),
                ("ink", MultiPolygon([box(w * 0.08, h * 0.31, w * 0.92, h * 0.316), *shapely.get_parts(fit("KIÁLLÍTÁS", w * 0.84, h * 0.13, x=w * 0.08, z=h * 0.17, align=0)[0])])), ("red", small_print(d, w * 0.08, w * 0.7, h * 0.13, h * 0.03, h * 0.016, h * 0.03, 5))]
    return out


def poster_jazz(w, h, d):
    out, n = [("teal", box(0, 0, w, h))], (9, 7, 4)[d]
    keys = [Polygon([(w * i / n + 0.012 * w, h * (0.36 + 0.035 * i)), (w * (i + 1) / n - 0.004 * w, h * (0.36 + 0.035 * (i + 1))), (w * (i + 1) / n - 0.004 * w, h * 0.97), (w * i / n + 0.012 * w, h * 0.97)]) for i in range(n)]
    out.append(("cream", MultiPolygon(keys)))
    if d < 2:
        out.append(("ink", MultiPolygon([box(w * (i + 1) / n - 0.032 * w, h * (0.60 + 0.02 * i), w * (i + 1) / n + 0.034 * w, h * 0.97) for i in range(n - 1) if i % 7 not in (2, 6)])))
        out += [("yellow", fit("JAZZ", w * 0.84, h * 0.22, "bold", w * 0.08, h * 0.115, 0)[0]), ("cream", small_print(d, w * 0.08, w * 0.9, h * 0.085, h * 0.02, h * 0.016, h * 0.03, 8))]
    return out


def poster_circus(w, h, d):
    out, cx, cz, n = [("yellow", box(0, 0, w, h))], w * 0.5, h * 0.58, (12, 8, 5)[d]
    frame, big = box(0, 0, w, h), 2 * max(w, h)
    rays = [Polygon([(cx, cz), (cx + big * math.cos(a), cz + big * math.sin(a)), (cx + big * math.cos(a + math.pi / n), cz + big * math.sin(a + math.pi / n))]) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    out.append(("red", shapely.intersection(shapely.union_all([r.buffer(-1e-4) for r in rays]), frame)))
    if d < 2:
        m = min(w, h)
        out += [("navy", moved(star(5, 0.42), cx, cz, 0.36 * m)), ("cream", disc(0.13 * m, cx, cz, 14)), ("navy", box(0, h * 0.09, w, h * 0.29)), ("cream", fit("CIRKUSZ", w * 0.86, h * 0.135, "narrow", cx, h * 0.12)[0])]
    return out


def poster_dance(w, h, d):
    out, n = [("violet", box(0, 0, w, h))], (14, 7, 3)[d]
    t = np.linspace(0, 1, n + 1)
    for c, a, b, f in (("pink", 0.16, 0.30, 0.0), ("orange", 0.12, 0.46, 1.3), ("cream", 0.05, 0.58, 2.2))[: (3, 3, 2)[d]]:
        x0, x1 = w * (b + 0.18 * np.sin(5.2 * t + f)), w * (b + 0.18 * np.sin(5.2 * t + f) + a * (0.6 + 0.9 * np.sin(3.0 * t)))
        out.append((c, Polygon([*zip(x0, h * (0.27 + 0.73 * t)), *zip(x1[::-1], h * (0.27 + 0.73 * t[::-1]))]).buffer(0)))
    if d < 2:
        out += [("cream", fit("TÁNC", w * 0.84, h * 0.17, "bold", w * 0.08, h * 0.085, 0)[0]), ("pink", small_print(d, w * 0.08, w * 0.9, h * 0.065, h * 0.02, h * 0.015, h * 0.028, 21))]
    return out


def poster_film(w, h, d):
    out = [("ink", box(0, 0, w, h)), ("yellow", Polygon([(w * 0.12, h * 0.90), (w * 0.22, h * 0.94), (w * 0.98, h * 0.60), (w * 0.86, h * 0.36)]))]
    if d < 2:
        n = 7 if d == 0 else 5
        out += [("sky", disc(0.10 * min(w, h), w * 0.17, h * 0.92, 14)), ("cream", box(0, h * 0.27, w, h * 0.345)), ("ink", MultiPolygon([box(w * (i + 0.25) / n, h * 0.288, w * (i + 0.75) / n, h * 0.327) for i in range(n)])),
                ("cream", fit("FILMHÉT", w * 0.86, h * 0.14, x=w * 0.5, z=h * 0.09)[0]), ("yellow", small_print(d, w * 0.08, w * 0.7, h * 0.065, h * 0.02, h * 0.015, h * 0.028, 31))]
    return out


def poster_opera(w, h, d):
    m, cx = min(w, h), w * 0.5
    out = [("green", box(0, 0, w, h)), ("cream", Point(cx, h * 0.62).buffer(0.34 * m, quad_segs=(6, 4, 2)[d]))]
    if d < 2:                                                       # a rose of overlapping circles
        out += [("red", shapely.union_all([disc(0.12 * m, cx + 0.11 * m * math.cos(a), h * 0.62 + 0.11 * m * math.sin(a), (14, 8)[d]) for a in np.arange(5) * 2 * math.pi / 5 + 0.3])), ("wine", disc(0.085 * m, cx, h * 0.62, (12, 8)[d])),
                ("cream", fit("OPERA", w * 0.84, h * 0.17, "fat", cx, h * 0.12)[0]), ("yellow", small_print(d, w * 0.08, w * 0.92, h * 0.085, h * 0.02, h * 0.015, h * 0.028, 41))]
    return out


def poster_programme(w, h, d, seed=1, head="MŰSOR", ink="red"):
    """Theatre programme: a white sheet full of small print, the usual lower ring of a column."""
    out = [("paper", box(0, 0, w, h)), (ink, box(0, h * 0.84, w, h))]
    if d == 0:
        out += [("paper", fit(head, w * 0.8, h * 0.10, x=w * 0.5, z=h * 0.87)[0]), ("ink", MultiPolygon([*print_(w * 0.07, w * 0.46, h * 0.79, h * 0.05, h * 0.030, h * 0.075, seed).geoms, *print_(w * 0.54, w * 0.93, h * 0.62, h * 0.05, h * 0.030, h * 0.075, seed + 1).geoms])), (ink, box(w * 0.54, h * 0.68, w * 0.9, h * 0.79))]
    elif d == 1:
        out.append(("ink", MultiPolygon([box(w * a, h * z, w * (a + 0.37), h * (z + 0.045)) for a in (0.07, 0.55) for z in (0.08, 0.27, 0.46, 0.65)])))
    return out


def poster_summer(w, h, d):
    """Wide picture for billboards: a lake with sails under a low sun."""
    n = (24, 12, 8)[d]
    hills = Polygon([(0, 0.44 * h), *[(w * t, h * (0.50 + 0.09 * math.sin(4.5 * t + 0.4) * math.sin(9 * t + 1.0) + 0.04 * t)) for t in np.linspace(0, 1, (14, 8, 4)[d])], (w, 0.44 * h)])
    out = [("sky", box(0, 0, w, h)), ("yellow", disc(0.17 * h, w * 0.72, h * 0.70, n)), ("teal", hills), ("blue", box(0, 0, w, 0.45 * h))]
    sail = shapely.union_all([Polygon([(-0.02, 0.1), (-0.02, 1.0), (-0.42, 0.1)]), Polygon([(0.03, 0.1), (0.03, 0.86), (0.33, 0.1)]), Polygon([(-0.4, 0.05), (0.36, 0.05), (0.26, -0.06), (-0.3, -0.06)])])
    out.append(("cream", shapely.union_all([moved(sail, w * 0.86, h * 0.30, h * 0.42), moved(sail, w * 0.60, h * 0.38, h * 0.2)])))
    if d < 2:
        out += [("cream", MultiPolygon([box(w * x, h * z, w * (x + s), h * (z + 0.012)) for x, z, s in ((0.56, 0.22, 0.13), (0.78, 0.12, 0.16), (0.60, 0.10, 0.08), (0.47, 0.31, 0.07), (0.90, 0.20, 0.08))])),
                ("navy", fit("NYÁR", w * 0.46, h * 0.36, "bold", w * 0.05, h * 0.52, 0)[0]), ("cream", fit("A VÍZEN", w * 0.38, h * 0.17, "semi", w * 0.055, h * 0.22, 0)[0]), ("yellow", rnd(w * 0.26, h * 0.095, 0.02, w * 0.185, h * 0.105, 2)), ("navy", words(w * 0.08, w * 0.29, h * 0.085, h * 0.04, 5, 1.0))]
    return out


def poster_fair(w, h, d):
    """Wide picture: rows of coloured arches for an autumn fair."""
    out, n = [("cream", box(0, 0, w, h))], (6, 6, 3)[d]
    for i in range(n):
        x, r = w * (0.46 + 0.54 * (i + 0.5) / n), w * 0.54 / n / 2
        a = shapely.union_all([box(x - r, 0, x + r, h * (0.35 + 0.11 * (i % 3))), Point(x, h * (0.35 + 0.11 * (i % 3))).buffer(r, quad_segs=(5, 3, 1)[d])])
        out.append((("red", "teal", "yellow", "navy", "orange", "green")[i % 6], a))
        if d < 2:
            out.append((("cream", "yellow", "wine", "pink", "navy", "cream")[i % 6], box(x - r * 0.45, 0, x + r * 0.45, h * (0.2 + 0.11 * (i % 3)))))
    if d < 2:
        out += [("wine", fit("VÁSÁR", w * 0.38, h * 0.34, "fat", w * 0.04, h * 0.50, 0)[0]), ("ink", small_print(d, w * 0.045, w * 0.40, h * 0.42, h * 0.2, h * 0.04, h * 0.085, 6)), ("red", box(w * 0.045, h * 0.90, w * 0.41, h * 0.92))]
    return out


def star(n, inner):
    a = np.linspace(0, 2 * math.pi, 2 * n, endpoint=False) + math.pi / 2
    r = np.where(np.arange(2 * n) % 2 == 0, 1.0, inner)
    return Polygon(np.column_stack([r * np.cos(a), r * np.sin(a)]))


def inked(layers):
    return [("p_" + c, g) for c, g in layers]


def poster_on(k, design, w, h, x=0.0, z=0.0, y=0.0, **more):
    """A design as a flat sheet: lower edge at z, middle at x, in the plane y, looking to -y."""
    with k.at(x - w / 2, 0, z):
        picture(k, inked(design(w, h, k.lod, **more)), y)


# ---- flat pictures on bent surfaces ----
def bent(k, layers, us, A, V, two=False, step=STEP, d=None):
    """Lays pictures over a surface of straight strips.  At the distance us[i] the foot of the strip is A[i] and one unit of height is the vector V[i].
    Layers lie one above the other to the outside, which is where us runs to the right.  two: also the other side.  d: directions along the surface, where the shape closes."""
    us, A, V = np.asarray(us, float), np.asarray(A, float), np.asarray(V, float)
    d = np.gradient(A, us, axis=0) if d is None else d
    N = np.cross(d, V)
    N /= np.linalg.norm(N, axis=1)[:, None]
    for j, (mat, g) in enumerate(layers):
        g = g.simplify(TOL[k.lod])
        with k.use(mat):
            for i in range(len(us) - 1):
                lo, hi = max(us[i], g.bounds[0]) if not g.is_empty else 0, min(us[i + 1], g.bounds[2]) if not g.is_empty else -1
                if hi - lo < 1e-4:
                    continue
                for p in _parts(shapely.intersection(g, box(us[i], -99, us[i + 1], 99))):
                    if k.lod and p.area < (0, 6e-4, 4e-3)[k.lod]:
                        continue
                    v, f = _earcut(p)
                    t = ((v[:, 0] - us[i]) / (us[i + 1] - us[i]))[:, None]
                    n = N[i] * (1 - t) + N[i + 1] * t
                    n /= np.linalg.norm(n, axis=1)[:, None]
                    q = A[i] * (1 - t) + A[i + 1] * t + (V[i] * (1 - t) + V[i + 1] * t) * v[:, 1:]
                    k.mesh(q + n * step * (j + 0.5), f, n=n, uv=v)
                    if two:
                        k.mesh(q - n * step * (j + 0.5), f[:, ::-1], n=-n, uv=v)


def around(k, layers, r, n):
    """Pictures round an upright cylinder of n flat strips: x = 0 of the picture is at the front (-y), x is the length of the arc."""
    a = np.linspace(-2 * math.pi, 2 * math.pi, 2 * n + 1)
    c, s, o = np.cos(a - math.pi / 2), np.sin(a - math.pi / 2), np.zeros(2 * n + 1)
    bent(k, layers, a * r, np.column_stack([r * c, r * s, o]), np.tile((0.0, 0.0, 1.0), (len(a), 1)), d=np.column_stack([-s, c, o]))


# ---- advertising columns ----
ROUND = (24, 12, 8)                                                # sides of a column at each level: multiples of 4, so that posters and body have the same corners


def pasted(k, r, rows, n):
    """Posters round a column.  rows: (lower edge, height, [(design, width, further values), ...]); they are spread evenly, the first one begins at the front."""
    total = 2 * math.pi * r
    for z, h, sheets in rows:
        gap = (total - sum(q[1] for q in sheets)) / len(sheets)
        x = -sheets[0][1] / 2
        for design, w, more in sheets:
            x0 = x if x + w <= total else x - total
            around(k, [(c, moved(g, x0, z)) for c, g in inked(design(w, h, k.lod, **more))], r, n)
            x += w + gap


def drum(k, r, z0, z1, n):
    """Upright wall with n sides whose corners are those of around()."""
    a = np.linspace(0, 2 * math.pi, n + 1)
    c = np.column_stack([np.cos(a), np.sin(a), np.zeros(n + 1)])
    k.mesh(np.concatenate([c * r + [0, 0, z0], c * r + [0, 0, z1]]), [t for i in range(n) for t in ([i, i + 1, i + n + 2], [i, i + n + 2, i + n + 1])], n=np.tile(c, (2, 1)))


def old_column(k, rows, torn=()):
    """torn: patches where the upper sheets are gone, outlines in the frame of around()."""
    k.material("iron", "#1c2440", rough=0.4, vary=0.08)
    k.material("base", "#26438a", rough=0.6, vary=0.14)
    k.material("sheet", "#cbc8bf", rough=0.85, vary=0.16)
    inks(k)
    r, n = 0.62, ROUND[k.lod]
    if k.lod == 2:
        n, q = 5, 2 * math.pi * r / 5
        around(k, [("base", box(-math.pi * r, 0, math.pi * r, 0.96))], r + 0.04, n)
        around(k, [("p_" + c, box(i * q, 0.96, (i + 1) * q, 3.36)) for i, c in enumerate(("navy", "cream", "wine", "paper", "teal"))], r, n)
        with k.use("iron"):
            k.mesh([[f * math.cos(a), f * math.sin(a), z] for z, f in ((3.34, 0.64), (3.72, 0.86)) for a in np.arange(n) * 2 * math.pi / n], [t for i in range(n) for j in [(i + 1) % n] for t in ([i, j, j + n], [i, j + n, i + n])] + [[n, n + i, n + i + 1] for i in range(1, n - 1)])
        return
    m = n / (1, 0.6)[k.lod]
    with k.use("iron"):
        k.lathe([(0.755, 0), (0.755, 0.07), (0.73, 0.10), (0.68, 0.11)], m)
        k.lathe([(0.665, 0.85), (0.705, 0.875), (0.715, 0.91), (0.70, 0.945), (0.65, 0.965), (0.62, 0.97)] if k.lod == 0 else [(0.665, 0.85), (0.71, 0.91), (0.62, 0.97)], m)
        prof = [(0.62, 3.33), (0.655, 3.335), (0.665, 3.36), (0.655, 3.385), (0.64, 3.39), (0.645, 3.50), (0.68, 3.58), (0.75, 3.645), (0.83, 3.68), (0.845, 3.70), (0.845, 3.735), (0.82, 3.75), (0.50, 3.80), (0.10, 3.83), (0.05, 3.84)]
        k.lathe(prof if k.lod == 0 else [prof[i] for i in (0, 2, 5, 7, 10, 12, 14)], m)
        if k.lod == 0:
            k.sphere(0.075, 0, 0, 3.90, 10)
            for a in range(12):                                     # ribs that carry the brim
                with k.at(yaw=30 * a + 15):
                    k.face([(0.645, -0.01, 3.40), (0.645, 0.01, 3.40), (0.80, 0.01, 3.675), (0.80, -0.01, 3.675)][::-1])
                    k.face([(0.645, -0.01, 3.40), (0.80, -0.01, 3.675), (0.645, -0.01, 3.55)]), k.face([(0.645, 0.01, 3.40), (0.645, 0.01, 3.55), (0.80, 0.01, 3.675)])
    with k.use("base"):
        k.lathe([(0.665, 0.10), (0.665, 0.86)], m)
    with k.use("sheet"):
        drum(k, r, 0.96, 3.34, n)
    pasted(k, r, rows, n)
    around(k, [("sheet", t) for t in torn], r + 4 * STEP, n)


def ragged(x, z, w, h, seed, n=11):
    """Patch with a torn edge."""
    q = np.random.default_rng(seed)
    a = np.sort(q.uniform(0, 2 * math.pi, n))
    f = q.uniform(0.62, 1.0, n)
    return Polygon(np.column_stack([x + w / 2 * f * np.cos(a), z + h / 2 * f * np.sin(a)])).buffer(0)


def column(k):
    small = [(poster_programme, 0.60, dict(seed=i, head=t, ink=c)) for i, (t, c) in enumerate((("MŰSOR", "red"), ("BÁBSZÍNHÁZ", "blue"), ("HANGVERSENY", "ink"), ("KAMARA", "green"), ("SZÍNHÁZ", "wine"), ("OPERETT", "violet")))]
    old_column(k, [(1.0, 0.74, small), (1.78, 1.52, [(poster_concert, 1.05, {}), (poster_exhibition, 1.02, {}), (poster_theatre, 1.05, {})])],
               [ragged(-0.42, 1.80, 0.42, 0.34, 4), ragged(1.62, 1.10, 0.62, 0.30, 7), ragged(-1.55, 2.02, 0.35, 0.55, 9)])


def column_lit(k):
    k.material("steel", "#4a4e52", rough=0.45, metal=0.5)
    k.material("rail", "#8f9496", rough=0.4, metal=0.5)
    inks(k, 0.28)
    r, n = 0.62, ROUND[k.lod]
    designs = [(poster_jazz, 1.2, {}), (poster_dance, 1.2, {}), (poster_film, 1.2, {})]
    if k.lod == 2:
        n, q = 5, 2 * math.pi * r / 5
        around(k, [("steel", box(-math.pi * r, 0, math.pi * r, 0.55)), ("steel", box(-math.pi * r, 3.2, math.pi * r, 3.5))], r + 0.03, n)
        with k.use("steel"):
            k.mesh([[(r + 0.03) * math.cos(a), (r + 0.03) * math.sin(a), 3.5] for a in np.arange(n) * 2 * math.pi / n], [[0, i, i + 1] for i in range(1, n - 1)])
        around(k, [("p_" + c, box(i * q, 0.55, (i + 1) * q, 3.2)) for i, c in enumerate(("teal", "cream", "violet", "orange", "ink"))], r, n)
        return
    m = n / (1, 0.6)[k.lod]
    with k.use("steel"):
        k.lathe([(0.60, 0), (0.60, 0.06), (0.665, 0.07), (0.665, 0.50), (0.655, 0.52), (0.62, 0.53)], m)
        k.lathe([(0.62, 3.20), (0.655, 3.21), (0.68, 3.24), (0.68, 3.42), (0.655, 3.46), (0.50, 3.52), (0.0, 3.56)], m)
    with k.use("rail"):
        for i in range(3):
            a = math.radians(30 + 120 * i)
            with k.at(0.632 * math.cos(a), 0.632 * math.sin(a), 0.5, yaw=30 + 120 * i + 90):
                k.box(0.09, 0.035, 2.72)
    with k.use("steel"):
        drum(k, r, 0.5, 3.22, n)
    pasted(k, r, [(0.53, 2.68, designs)], n)


# ---- boards ----
def billboard_with(k, design):
    colours(k, "zinc", "alu", "white")
    k.material("post", "#5d6467", rough=0.6, metal=0.2, vary=0.12)
    k.material("sheet", "#8b8f8e", rough=0.7, metal=0.1, pattern="corrugated", size=(0.2, 1.0), vary=0.12)
    inks(k)
    w, h, z = 5.04, 2.38, 2.5
    with k.at(0, -0.12):
        poster_on(k, design, w, h, 0, z)
    if k.lod == 2:
        with k.use("sheet"):
            lay(k, box(-w / 2, z, w / 2, z + h), -0.10, back=True)
        with k.use("post"):
            for x in (-1.5, 1.5):
                k.face([(x - 0.12, -0.05, 0), (x + 0.12, -0.05, 0), (x + 0.12, -0.05, z), (x - 0.12, -0.05, z)]), k.face([(x + 0.12, -0.05, 0), (x - 0.12, -0.05, 0), (x - 0.12, -0.05, z), (x + 0.12, -0.05, z)])
        return
    with k.use("alu"):
        for x, zz, a, b in ((0, z - 0.09, w + 0.18, 0.09), (0, z + h, w + 0.18, 0.09)):
            k.box(a, 0.13, b, x, -0.085, zz, bottom=True)
        for x in (-w / 2 - 0.045, w / 2 + 0.045):
            k.box(0.09, 0.13, h, x, -0.085, z)
    with k.use("sheet"):
        lay(k, box(-w / 2, z, w / 2, z + h), -0.07, back=True)
    with k.use("post"):
        for x in (-1.5, 1.5):                                       # steel beams: two flanges and a web
            if k.lod == 0:
                k.box(0.16, 0.012, z + h - 0.1, x, -0.012), k.box(0.16, 0.012, z + h - 0.1, x, 0.168), k.box(0.01, 0.17, z + h - 0.1, x, 0.078)
                k.box(0.34, 0.34, 0.02, x, 0.078, 0.10)
            else:
                k.box(0.16, 0.18, z + h - 0.1, x, 0.078)
        for i in range(4 if k.lod == 0 else 2):
            k.box(w - 0.1, 0.05, 0.05, 0, -0.045, z + 0.2 + i * (0.62 if k.lod == 0 else 1.86), bottom=True)
    with k.use("zinc"):
        for x in (-1.5, 1.5):
            k.box(0.55, 0.55, 0.10 + (0.02 if k.lod else 0), x, 0.078)


def billboard(k):
    billboard_with(k, poster_summer)


def poster_with(k, front, rear):
    k.material("case", "#3b3f43", rough=0.45, metal=0.4)
    k.material("glass", "#c9d2d2", rough=0.08, kind="glass")
    inks(k, 0.30)
    w, h, t, z = 1.3, 1.95, 0.20, 0.65
    if k.lod == 2:
        with k.use("case"):
            k.box(w, t, z, bottom=False), k.box(w, t, h, 0, 0, z)
        for yaw, d in ((0, front), (180, rear)):
            with k.at(yaw=yaw):
                poster_on(k, d, w - 0.16, h - 0.2, 0, z + 0.1, -t / 2 - 0.01)
        return
    with k.use("case"):
        k.box(w + 0.02, 0.34, 0.05), k.box(w * 0.62, 0.15, z - 0.05, 0, 0, 0.05)
        body = rnd(w, h, 0.05, 0, z + h / 2, 3 if k.lod == 0 else 1)
        rim(k, body, -t / 2, t / 2)
        hole = box(-w / 2 + 0.075, z + 0.10, w / 2 - 0.075, z + h - 0.075)
        for back in (False, True):
            lay(k, body.difference(hole), t / 2 if back else -t / 2, back=back)
            if k.lod == 0:
                c = np.asarray(shapely.geometry.polygon.orient(hole).exterior.coords)
                s = 1 if back else -1
                for a, b in zip(c[:-1], c[1:]):                      # the edge of the frame in front of the sheet
                    q = [(a[0], s * t / 2, a[1]), (b[0], s * t / 2, b[1]), (b[0], s * (t / 2 - 0.02), b[1]), (a[0], s * (t / 2 - 0.02), a[1])]
                    k.face(q if not back else q[::-1])
    for yaw, d in ((0, front), (180, rear)):
        with k.at(yaw=yaw):
            poster_on(k, d, w - 0.15, h - 0.175, 0, z + 0.10, -t / 2 + 0.02 if k.lod == 0 else -t / 2 - 0.002)


def poster(k):
    poster_with(k, poster_concert, poster_opera)


def totem(k):
    k.material("frame", "#d5d6d2", rough=0.4, vary=0.04)
    k.material("base", "#8e8f8c", rough=0.85, vary=0.12)
    for n, c, l in (("red", "#b3352c", 0.35), ("blue", "#2a5590", 0.35), ("yellow", "#e0b53a", 0.4), ("green", "#3d7a4c", 0.35), ("white", "#e4e4de", 0.45), ("dark", "#2c2f33", 0.05)):
        k.material(n, c, rough=0.4, kind="light", lit=l)
    w, t, h = 1.7, 0.36, 6.0
    panels = [("blue", 4.72, 1.13, "0–24"), ("white", 3.94, 0.70, "ÁRUHÁZ"), ("yellow", 3.16, 0.70, "KÁVÉZÓ"), ("red", 2.38, 0.70, "BÜFÉ"), ("green", 1.60, 0.70, "PARKOLÓ")]
    if k.lod == 2:
        with k.use("frame"):
            k.box(w, t, h)
        for s in (0, 180):
            with k.at(yaw=s):
                for c, z, ph, _ in (panels[0], (panels[1][0], 2.4, 2.2, 0)):
                    with k.use(c):
                        lay(k, box(-w / 2 + 0.05, z, w / 2 - 0.05, z + ph), -t / 2 - 0.01)
        return
    with k.use("base"):
        k.box(w + 0.3, t + 0.3, 0.16)
    with k.use("frame"):
        k.box(w, t, h - 0.16, 0, 0, 0.16)
    for s in (0, 180):
        with k.at(yaw=s):
            for c, z, ph, word in panels:
                ink = "dark" if c in ("white", "yellow") else "white"
                layers = [(c, rnd(w - 0.14, ph, 0.03, 0, z + ph / 2, 2 if k.lod == 0 else 0)), (ink, fit(word, w - 0.4, ph * 0.46, "semi", 0, z + ph * 0.27)[0])]
                picture(k, layers, -t / 2 - 0.004)


def info_board(k):
    k.material("wood", "#6e5138", rough=0.85, pattern="planks", size=(2.0, 0.14), vary=0.14)
    along_posts(k, "wood")
    k.material("roof", "#5a4634", rough=0.9, pattern="planks", size=(1.0, 0.12), vary=0.18)
    colours(k, "white", "black", "green", "zinc")
    k.material("water", "#9dbccb", rough=0.5)
    k.material("park", "#a9b98a", rough=0.5)
    k.material("brown", "#7a4a2a", rough=0.5)
    w, z, h = 1.28, 0.78, 0.95
    if k.lod == 2:
        with k.use("wood"):
            for x in (-0.72, 0.72):
                k.box(0.12, 0.12, 1.75, x) if not k.small(0.12, 0.12, 1.75) else k.face([(x - 0.07, -0.02, 0), (x + 0.07, -0.02, 0), (x + 0.07, -0.02, 1.75), (x - 0.07, -0.02, 1.75)])
            lay(k, box(-0.7, z - 0.05, 0.7, z + h + 0.05), 0.02, back=True)
        with k.use("white"):
            lay(k, box(-0.7, z - 0.05, 0.7, z + h + 0.05), -0.02)
        with k.use("roof"):
            roof(k, 1.75, 0.62, 1.80, 0.24, 0)
        return
    with k.use("wood"):
        for x in (-0.72, 0.72):
            k.box(0.11, 0.11, 1.86, x, 0)
            if k.lod == 0:
                k.beam((x, -0.26, 1.78), (x, 0.26, 1.78), 0.07, 0.07)
        k.box(1.33, 0.035, h + 0.10, 0, 0.0, z - 0.05, bottom=True)
        if k.lod == 0:
            k.box(1.33, 0.06, 0.07, 0, -0.005, z - 0.10, bottom=True), k.box(1.33, 0.06, 0.07, 0, -0.005, z + h + 0.03, bottom=True)
    with k.use("roof"):
        roof(k, 1.80, 0.66, 1.82, 0.24, 0.03)
    sheet = box(-w / 2, z, w / 2, z + h)
    left = box(-w / 2 + 0.05, z + 0.06, 0.06, z + h - 0.16)
    river = LineString([(-0.62, z + 0.75), (-0.40, z + 0.55), (-0.30, z + 0.30), (-0.05, z + 0.05)]).buffer(0.05, quad_segs=1).intersection(left)
    layers = [("white", sheet), ("park", left), ("water", river)]
    if k.lod == 0:
        ways = shapely.union_all([bar(a, b, 0.012) for a, b in (((-0.58, z + 0.2), (0.05, z + 0.62)), ((-0.2, z + 0.06), (-0.1, z + 0.78)), ((-0.5, z + 0.42), (0.05, z + 0.3)))]).intersection(left)
        layers += [("white", ways), ("green", MultiPolygon([*shapely.get_parts(text("INFORMÁCIÓ", 0.066, -0.59, z + h - 0.115, "semi", 0)), box(0.12, z + 0.50, 0.58, z + h - 0.16)])), ("black", print_(0.12, 0.58, z + 0.45, z + 0.06, 0.016, 0.036, 3)),
                   ("brown", disc(0.018, -0.12, z + 0.45, 8))]
    else:
        layers += [("green", box(0.12, z + 0.50, 0.58, z + h - 0.16)), ("black", MultiPolygon([box(0.12, z + 0.09 + i * 0.1, 0.56, z + 0.13 + i * 0.1) for i in range(4)]))]
    picture(k, layers, -0.0195)


def roof(k, w, d, z, h, t):
    """Small gable roof, the ridge along x."""
    for s in (-1, 1):
        a, b = np.array([0, s * d / 2, z]), np.array([0, 0, z + h])
        p = [a + [-w / 2, 0, 0], a + [w / 2, 0, 0], b + [w / 2, 0, 0], b + [-w / 2, 0, 0]]
        k.face(p if s < 0 else p[::-1])
        q = [v - [0, 0, t or 0.006] for v in p]
        k.face(q[::-1] if s < 0 else q)
        if t:
            k.face([q[0], q[1], p[1], p[0]] if s < 0 else [p[0], p[1], q[1], q[0]])
            for i, j in ((3, 0), (1, 2)):
                k.face([q[i], q[j], p[j], p[i]] if s < 0 else [p[i], p[j], q[j], q[i]])


def guidepost(k):
    colours(k, "zinc", "white", "plastic")
    k.material("brown", "#6b3f25", rough=0.5, vary=0.05)
    k.material("back", "#9b9f9f", rough=0.5, metal=0.3)
    with k.use("zinc"):
        tube(k, 3.1, 0.038)
        foot(k, 0.038)
    signs = [(2.90, 18, "Múzeum", "brown"), (2.70, 18, "Centrum", "white"), (2.50, 105, "Piac", "brown"), (2.30, -148, "Metró", "white"), (2.10, -62, "Fürdő", "brown")]
    a, w, h = 0.045, 0.95, 0.165                                    # thin boards that begin at the post
    for z, yaw, word, c in signs if k.lod < 2 else signs[::2]:
        shape = Polygon([(a, -h / 2), (a + w - 0.09, -h / 2), (a + w, 0), (a + w - 0.09, h / 2), (a, h / 2)])
        ink = "white" if c == "brown" else "plastic"
        with k.at(0, 0, z, yaw=yaw):
            for back in (False, True):                              # writing on both sides
                g = shapely.affinity.scale(shape, -1, 1, origin=(0, 0)) if back else shape
                s = -1 if back else 1
                layers = [(c, g)]
                if k.lod == 0:
                    layers.append((ink, shapely.union_all([g.buffer(-0.009, join_style="mitre").difference(g.buffer(-0.015, join_style="mitre")), text(word, 0.078, s * 0.13, -0.039, "semi", 1 if back else 0)])))
                elif k.lod == 1:
                    layers.append((ink, box(min(s * 0.13, s * 0.65), -0.03, max(s * 0.13, s * 0.65), 0.03)))
                with k.at(yaw=180 if back else 0):
                    picture(k, layers, -0.009)
            if k.lod == 0:
                with k.use("back"):
                    rim(k, shape, -0.009, 0.009)
                    k.lathe([(0.046, 0), (0.046, 0.05)], 8, 0, 0, -0.025)


def city_map(w, h, d):
    """The river with the island, parks and streets of a city that looks like this one."""
    frame = box(0, 0, w, h)
    s = (3, 2, 1)[d]
    river = LineString([(0.42 * w, 1.05 * h), (0.40 * w, 0.86 * h), (0.34 * w, 0.66 * h), (0.36 * w, 0.46 * h), (0.46 * w, 0.27 * h), (0.52 * w, -0.05 * h)]).buffer(0.075 * w, quad_segs=s).intersection(frame)
    out = [("cream", frame), ("sky", river)]
    if d == 2:
        return out
    parks = shapely.union_all([box(0.80 * w, 0.72 * h, 0.95 * w, 0.84 * h), disc(0.07 * w, 0.18 * w, 0.40 * h, 8), Polygon([(0.05 * w, 0.75 * h), (0.24 * w, 0.72 * h), (0.2 * w, 0.93 * h), (0.04 * w, 0.95 * h)]), LineString([(0.405 * w, 0.93 * h), (0.38 * w, 0.78 * h)]).buffer(0.022 * w, quad_segs=1)])
    out.append(("green", parks))
    c, ways = (0.40 * w, 0.52 * h), []
    for r in (0.24, 0.42):                                          # boulevards round the inner city
        a = np.linspace(-1.15, 1.15, 8 if d == 0 else 5)
        ways.append(LineString([(c[0] + r * w * math.cos(t), c[1] + r * 1.15 * w * math.sin(t)) for t in a]).buffer(0.010 * w, cap_style="flat", quad_segs=1))
    for a in (-0.75, -0.3, 0.15, 0.55, 0.9):
        ways.append(bar((c[0] + 0.12 * w * math.cos(a), c[1] + 0.12 * w * math.sin(a)), (c[0] + 0.75 * w * math.cos(a), c[1] + 0.75 * w * math.sin(a)), 0.013 * w))
    ways += [bar((0.02 * w, 0.56 * h), (0.62 * w, 0.55 * h), 0.012 * w), bar((0.05 * w, 0.30 * h), (0.60 * w, 0.40 * h), 0.012 * w), bar((0.24 * w, 0.98 * h), (0.27 * w, 0.05 * h), 0.013 * w)]
    out.append(("orange", shapely.union_all(ways).intersection(box(0.02 * w, 0.02 * h, 0.98 * w, 0.98 * h))))
    if d == 0:
        out.append(("red", disc(0.022 * w, 0.62 * w, 0.52 * h, 10)))
    return out


def map_board(k):
    k.material("case", "#4b5054", rough=0.45, metal=0.45)
    k.material("glass", "#c9d2d2", rough=0.08, kind="glass")
    inks(k)
    w, t, h = 1.0, 0.14, 2.2
    if k.lod == 2:
        with k.use("case"):
            k.box(w, 0.16, h)
        for s in (0, 180):
            with k.at(yaw=s):
                poster_on(k, city_map, w - 0.12, 1.2, 0, 0.72, -0.09)
        return
    with k.use("case"):
        k.box(w - 0.1, t + 0.10, 0.03), k.box(w, t, h - 0.03, 0, 0, 0.03)
    for s in (0, 180):
        with k.at(yaw=s):
            poster_on(k, city_map, w - 0.12, 1.22, 0, 0.66, -t / 2 - 0.003)
            head = [("p_navy", box(-w / 2 + 0.06, 1.92, w / 2 - 0.06, 2.12))]
            if k.lod == 0:
                i = shapely.union_all([box(-0.40, 1.955, -0.375, 2.035), disc(0.017, -0.3875, 2.065, 8)])
                head += [("p_paper", shapely.union_all([i, text("VÁROSTÉRKÉP", 0.062, -0.33, 1.99, "semi", 0)])), ("p_paper", print_(-0.44, 0.44, 0.60, 0.42, 0.018, 0.04, 4))]
            picture(k, head, -t / 2 - 0.003)


# ---- flags ----
def flag(k, layers, w, h, seed=0.0, pole=9.0):
    """A cloth of w x h metres in a light wind, seen on both sides; the picture has its lower left corner in 0, 0 at the pole."""
    k.material("pole", "#c6c8c8", rough=0.35, metal=0.3)
    k.material("ball", "#b08a3c", rough=0.35, metal=0.8)
    colours(k, "zinc")
    mast(k, pole)
    n = (18, 9, 2)[k.lod]
    u = np.linspace(0, 1, n + 1)
    swing = 0.22 * w / 2 * np.minimum(1, u * 3) * (0.35 + 0.65 * u)
    y = swing * np.sin(2 * math.pi * (1.35 * u + seed)) + 0.05 * np.sin(2 * math.pi * (3.1 * u + 0.2 + seed)) * u
    x = np.concatenate([[0], np.cumsum(np.sqrt(np.maximum(0.05, 1 - (np.diff(y) / (w / n)) ** 2)) * w / n)]) * 0.94
    z = pole - 0.22 - h - 0.30 * w * u ** 1.6
    A = np.column_stack([x + 0.045, y, z])
    V = np.tile([-0.05, 0.0, 1.0], (n + 1, 1))                      # the same for all, or the strips are twisted and the layers cut each other
    with k.nocollide():
        bent(k, layers, u * w, A, V, two=True, step=0.003)
        if k.lod == 0:
            with k.use("zinc"):
                for q in (0.02, h - 0.02):
                    k.beam((0.0, 0, z[0] + q), (0.06, 0, z[0] + q), 0.012, 0.012)


def mast(k, h):
    if k.lod == 2:
        with k.use("pole"):
            tube(k, h, 0.05)
        return
    with k.use("pole"):
        k.lathe([(0.062, 0.02), (0.062, h * 0.35), (0.04, h)], 10)
    if k.lod == 0:
        with k.use("zinc"):
            k.lathe([(0.17, 0), (0.17, 0.02), (0.075, 0.035), (0.075, 0.12), (0.062, 0.13)], 10)
            k.box(0.03, 0.05, 0.16, 0, -0.075, 1.15, bottom=True)
            k.tube([(0, -0.075, 1.25), (0, -0.05, h - 0.12)], 0.005, 3, caps=False)
    with k.use("ball"):
        k.lathe([(0.0, h - 0.005), (0.055, h + 0.02), (0.075, h + 0.07), (0.05, h + 0.12), (0, h + 0.14)], 8)


def flag_pole(k):
    k.material("pole", "#c6c8c8", rough=0.35, metal=0.3)
    k.material("ball", "#b08a3c", rough=0.35, metal=0.8)
    colours(k, "zinc")
    mast(k, 9.0)


CLOTH = {"f_red": "#a8323a", "f_white": "#e0dfd9", "f_green": "#3b6a4a", "f_blue": "#24458c", "f_yellow": "#e0b72e", "f_dark": "#33302e"}


def cloth(k):
    for n, c in CLOTH.items():
        k.material(n, c, rough=0.9, vary=0.05)


def flag_hungary(k):
    cloth(k)
    w, h = 2.4, 1.3
    flag(k, [("f_green", box(0, 0, w, h / 3)), ("f_white", box(0, h / 3, w, 2 * h / 3)), ("f_red", box(0, 2 * h / 3, w, h))], w, h, 0.05)


def flag_europe(k):
    cloth(k)
    w, h = 2.2, 1.45
    layers = [("f_blue", box(0, 0, w, h))]
    s = star(5, 0.42) if k.lod < 2 else star(3, 0.9).simplify(0.2)
    r = h / 3
    stars = [moved(s, w / 2 + r * math.sin(a), h / 2 + r * math.cos(a), h / 18 * (1.0 if k.lod == 0 else 1.25)) for a in np.arange(12) * math.pi / 6]
    if k.lod < 2:
        layers.append(("f_yellow", MultiPolygon(stars)))
    else:
        layers.append(("f_yellow", MultiPolygon([box(w / 2 + r * a - 0.07, h / 2 + r * b - 0.07, w / 2 + r * a + 0.07, h / 2 + r * b + 0.07) for a, b in ((-1, 0), (1, 0), (0, 1), (0, -1))])))
    flag(k, layers, w, h, 0.35)


def city_arms(d):
    """The arms of the city, simplified: red shield, wavy band, a castle with one tower above and one with three towers below, crown.  About 1 high, middle at 0."""
    x = np.linspace(-0.36, 0.36, 9 if d == 0 else 5)
    shield = Polygon([(-0.36, 0.38), (0.36, 0.38), (0.36, -0.18), (0.26, -0.38), (0, -0.5), (-0.26, -0.38), (-0.36, -0.18)])
    wave = 0.03 * np.sin(x * 17)
    band = Polygon([*zip(x, wave + 0.055), *zip(x[::-1], wave[::-1] - 0.035)])
    crown = shapely.union_all([box(-0.2, 0.42, 0.2, 0.50), Point(0, 0.50).buffer(0.15, quad_segs=2)])
    if d:
        return [("f_red", shield), ("f_white", band), ("f_yellow", shapely.union_all([crown, box(-0.1, 0.12, 0.1, 0.32), box(-0.22, -0.3, 0.22, -0.1)]))]
    up = shapely.union_all([box(-0.17, 0.12, 0.17, 0.23), box(-0.07, 0.2, 0.07, 0.34)]).difference(box(-0.035, 0.12, 0.035, 0.18))
    low = shapely.union_all([box(-0.25, -0.31, 0.25, -0.18), box(-0.25, -0.2, -0.13, -0.09), box(0.13, -0.2, 0.25, -0.09), box(-0.06, -0.2, 0.06, -0.06)]).difference(box(-0.045, -0.31, 0.045, -0.23))
    side = [("f_yellow", shapely.union_all([limb([(-0.62, -0.42), (-0.50, -0.05), (-0.46, 0.26)], [0.12, 0.15, 0.10], 1), limb([(-0.50, 0.08), (-0.38, 0.14)], [0.07, 0.05], 1)])), ("f_dark", shapely.union_all([limb([(0.62, -0.42), (0.50, -0.05), (0.46, 0.26)], [0.12, 0.15, 0.10], 1), limb([(0.50, 0.08), (0.38, 0.14)], [0.07, 0.05], 1)]))]
    return side + [("f_red", shield), ("f_white", band), ("f_blue", band.intersection(affine_down(band, 0.03))), ("f_yellow", shapely.union_all([crown, up, low]))]


def affine_down(g, d):
    return shapely.affinity.scale(g, 1, 0.45, origin=(0, d))


def flag_city(k):
    cloth(k)
    w, h = 2.4, 1.4
    e, n = 0.15, 13 if k.lod == 0 else 8 if k.lod == 1 else 4
    layers = [("f_white", box(0, 0, w, h))]
    red, green = [], []
    for i in range(n):                                              # dogtooth along the upper and the lower edge
        a, b = w * i / n, w * (i + 1) / n
        for z0, s in ((0, 1), (h, -1)):
            (red if s < 0 else green).append(Polygon([(a, z0), (b, z0), ((a + b) / 2, z0 + s * e)]))
    m = 8 if k.lod == 0 else 5 if k.lod == 1 else 2
    for i in range(m):                                              # and along the free end
        a, b = e + (h - 2 * e) * i / m, e + (h - 2 * e) * (i + 1) / m
        (red if i >= m / 2 else green).append(Polygon([(w, a), (w, b), (w - e, (a + b) / 2)]))
    if k.lod == 2:
        red, green = [box(0, h - 0.09, w, h)], [box(0, 0, w, 0.09)]
    layers += [("f_red", MultiPolygon(red)), ("f_green", MultiPolygon(green))]
    layers += [(c, moved(g, w / 2, h / 2, 0.72)) for c, g in city_arms(k.lod)] if k.lod < 2 else [("f_red", box(w / 2 - 0.25, h * 0.27, w / 2 + 0.25, h * 0.73))]
    flag(k, layers, w, h, 0.6)


def flag_advert(k):
    k.material("pole", "#c6c8c8", rough=0.35, metal=0.3)
    k.material("ball", "#8d9192", rough=0.4, metal=0.5)
    colours(k, "zinc")
    k.material("a", "#a8402f", rough=0.9, vary=0.05), k.material("b", "#e0d8c4", rough=0.9, vary=0.05), k.material("c", "#d7a63a", rough=0.9, vary=0.05)
    H, w, h = 6.0, 1.05, 3.4
    mast(k, H)
    n = (8, 4, 2)[k.lod]
    u = np.linspace(0, 1, n + 1)
    A = np.column_stack([0.07 + u * w * 0.985, 0.10 * np.sin(u * 5.0) * u, np.full(n + 1, H - 0.18 - h)])
    V = np.tile([0.0, 0.0, 1.0], (n + 1, 1))
    layers = [("a", box(0, 0, w, h)), ("b", Polygon([(0, 0.25 * h), (w, 0.38 * h), (w, 0.55 * h), (0, 0.42 * h)])), ("c", disc(0.27, w / 2, 0.80 * h, (18, 10, 6)[k.lod]))]
    if k.lod < 2:
        layers.append(("b", fit("AKCIÓ", 0.85, 0.36, "bold", w / 2, 0.10 * h)[0]))
    with k.nocollide():
        bent(k, layers, u * w, A, V, two=True, step=0.003)
        with k.use("pole"):
            if k.lod < 2:
                k.beam((0, 0, H - 0.16), (w + 0.09, 0, H - 0.16), 0.03, 0.03), k.beam((0, 0, H - 0.2 - h), (0.12, 0, H - 0.2 - h), 0.02, 0.02)


# ---- kiosks and stalls ----
def ring_roof(k, n, profile, turn=0.0):
    """Roof over a regular footprint: profile [(distance of the flat side from the middle, height), ...] from the eaves up, flat faces."""
    c = 1 / math.cos(math.pi / n)
    a = np.radians(turn) + (np.arange(n + 1) + 0.5) * 2 * math.pi / n
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        for i in range(n):
            p = [(r0 * c * math.cos(a[i]), r0 * c * math.sin(a[i]), z0), (r0 * c * math.cos(a[i + 1]), r0 * c * math.sin(a[i + 1]), z0), (r1 * c * math.cos(a[i + 1]), r1 * c * math.sin(a[i + 1]), z1), (r1 * c * math.cos(a[i]), r1 * c * math.sin(a[i]), z1)]
            k.face(p if r1 > 1e-6 else p[:3])


def covers(k, w, h, nx, nz, seed, y=0.0):
    """Front pages of newspapers and magazines on a rack: w x h from the lower left corner."""
    r, names = np.random.default_rng(seed), ["paper", "red", "yellow", "sky", "cream", "blue", "pink", "orange", "teal", "wine", "paper", "cream"]
    by = {}
    for i in range(nx):
        for j in range(nz):
            c = names[r.integers(len(names))]
            x, z, cw, ch = w * (i + 0.07) / nx, h * (j + 0.06) / nz, w * 0.86 / nx, h * 0.84 / nz
            by.setdefault(c, []).append(box(x, z, x + cw, z + ch))
            t = "ink" if c in ("paper", "cream", "yellow") else "paper"
            if k.lod == 0:
                by.setdefault("+" + t, []).append(box(x + cw * 0.08, z + ch * 0.76, x + cw * r.uniform(0.6, 0.92), z + ch * 0.92))
                by.setdefault("+" + names[r.integers(len(names))], []).append(box(x + cw * 0.1, z + ch * 0.12, x + cw * r.uniform(0.5, 0.9), z + ch * r.uniform(0.4, 0.66)))
    for c in sorted(by, key=lambda q: q[0] == "+"):
        with k.use("p_" + c.lstrip("+")):
            lay(k, MultiPolygon(by[c]), y - (STEP if c[0] == "+" else 0))


def kiosk_green(k):
    k.material("green", "#23483a", rough=0.5, vary=0.10)
    k.material("dark", "#182e26", rough=0.6, vary=0.08)
    k.material("copper", "#3f5f50", rough=0.55, pattern="seams", size=(0.32, 2.0), vary=0.10)
    k.material("gold", "#b9964a", rough=0.4, metal=0.6)
    k.material("glass", "#2a3134", rough=0.08, kind="window", lit=1.0)
    k.material("inside", "#b8a888", rough=0.8, kind="light", lit=0.35)
    k.material("counter", "#6f5a40", rough=0.6)
    inks(k, 0.16)
    n, r = 6, 1.12
    side = 2 * r * math.tan(math.pi / n)
    eave = [(r, 2.40), (r + 0.06, 2.42), (r + 0.10, 2.50), (r + 0.24, 2.54), (r + 0.26, 2.62)]
    top = [(r + 0.26, 2.62), (0.98, 2.76), (0.70, 2.98), (0.52, 3.24), (0.44, 3.42)]
    if k.lod == 2:
        with k.use("green"):
            ring_roof(k, n, [(r, 0), (r, 2.5)])
        with k.use("copper"):
            ring_roof(k, n, [(r + 0.25, 2.5), (0.5, 3.2), (0, 3.9)])
        return
    with k.use("green"):
        for i, _ in enumerate(k.ring(n, r, -90)):
            if k.lod == 0:
                for s in (-1, 1):                                   # slim corner posts with a foot and a head
                    k.box(0.09, 0.05, 2.40, s * (side / 2 - 0.045), -0.02)
                    k.box(0.12, 0.075, 0.16, s * (side / 2 - 0.05), -0.028), k.box(0.12, 0.07, 0.07, s * (side / 2 - 0.05), -0.028, 2.02)
                k.box(side, 0.06, 0.12, 0, -0.02), k.box(side - 0.18, 0.05, 0.07, 0, -0.015, 0.88)
                for x in (-side / 4 + 0.045, side / 4 - 0.045):     # panels below the windows
                    with k.use("dark"):
                        lay(k, box(x - side / 4 + 0.10, 0.20, x + side / 4 - 0.10, 0.82), -0.004)
                    with k.use("green"):
                        lay(k, box(x - side / 4 + 0.15, 0.25, x + side / 4 - 0.15, 0.77), -0.008)
                if not i:                                           # more magazines below the counter
                    with k.at(-side / 2 + 0.10, 0, 0.18):
                        covers(k, side - 0.20, 0.66, 6, 2, 17, -0.012)
                k.box(side - 0.18, 0.05, 0.06, 0, -0.015, 2.04), k.box(0.045, 0.045, 1.1, 0, -0.012, 0.95) if i else None
            if k.lod:                                               # one sheet; the windows lie on it
                lay(k, box(-side / 2, 0, side / 2, 2.44))
            else:
                lay(k, box(-side / 2, 0, side / 2, 0.90)), lay(k, box(-side / 2, 2.05, side / 2, 2.42))
            word = ("HÍRLAP", "ÚJSÁG", "", "ÚJSÁG", "HÍRLAP", "")[i]
            if word and k.lod == 0:
                with k.use("gold"):
                    lay(k, fit(word, side * 0.7, 0.15, "semi", 0, 2.165)[0], -0.004)
            if i in (0, 1, 5):                                      # racks behind the glass, lit from inside; the front has the hatch
                if i:
                    with k.at(-side / 2 + 0.09, 0, 0.95):
                        with k.use("inside"):
                            lay(k, box(0, 0, side - 0.18, 1.10), -0.004 if k.lod else 0.012)
                        covers(k, side - 0.18, 1.08, 5 if k.lod == 0 else 3, 4 if k.lod == 0 else 2, i, -0.008 if k.lod else 0.010)
                else:
                    with k.use("inside"):
                        lay(k, box(-side / 2 + 0.09, 0.95, side / 2 - 0.09, 2.05), 0.10 if k.lod == 0 else -0.004)
                    with k.at(-side / 2 + 0.09, 0, 1.5):
                        covers(k, side - 0.18, 0.5, 5 if k.lod == 0 else 3, 1, 9, 0.09 if k.lod == 0 else -0.008)
                    if k.lod == 0:
                        with k.use("dark"):                         # edges of the hatch
                            for x, s in ((-side / 2 + 0.09, 1), (side / 2 - 0.09, -1)):
                                q = [(x, 0, 0.95), (x, 0.1, 0.95), (x, 0.1, 2.05), (x, 0, 2.05)]
                                k.face(q if s > 0 else q[::-1])
            else:
                with k.use("glass"):
                    e, y = side / 2 - 0.09, -0.004 if k.lod else 0.0
                    k.mesh([[-e, y, 0.92], [e, y, 0.92], [e, y, 2.06], [-e, y, 2.06]], [[0, 1, 2], [0, 2, 3]], aux=0.2 + 0.1 * i)
        ring_roof(k, n, eave if k.lod == 0 else [eave[0], eave[-1]])
    with k.use("copper"):
        ring_roof(k, n, top if k.lod == 0 else [top[0], top[2], (0.36, 3.54)])
    with k.use("green"):
        if k.lod == 0:
            ring_roof(k, n, [(0.44, 3.42), (0.50, 3.44), (0.50, 3.50), (0.40, 3.52)])
    with k.use("copper"):
        k.lathe([(0.40, 3.50), (0.37, 3.66), (0.27, 3.80), (0.12, 3.89), (0.04, 3.92)], 12)
    with k.use("gold"):
        k.lathe([(0.02, 3.90), (0.02, 4.02), (0.055, 4.06), (0.055, 4.10), (0.015, 4.15), (0.0, 4.34)], 8)
    with k.at(0, -r):
        with k.use("counter"):
            k.box(side - 0.10, 0.30, 0.04, 0, -0.12, 0.93, bottom=True)
        if k.lod == 0:                                              # the pile of today's papers
            with k.use("p_paper"):
                for i, x in enumerate((-0.36, -0.08, 0.22)):
                    k.box(0.24, 0.2, 0.03 + 0.02 * i, x, -0.13, 0.97)


def awning(k, w, z, out, drop, y, stripes, a, b, valance=0.18):
    """Striped cloth roof that falls to the front, with a hanging edge."""
    for i in range(stripes):
        x0, x1 = w * (i / stripes - 0.5), w * ((i + 1) / stripes - 0.5)
        with k.use(a if i % 2 == 0 else b):
            p = [(x0, y - out, z - drop), (x1, y - out, z - drop), (x1, y, z), (x0, y, z)]
            k.face(p), k.face([(a, b, c - 0.006) for a, b, c in p[::-1]])
            if valance and k.lod < 2:
                q = [(x0, y - out, z - drop - valance), (x1, y - out, z - drop - valance), (x1, y - out, z - drop), (x0, y - out, z - drop)]
                k.face(q), k.face([(a, b + 0.006, c) for a, b, c in q[::-1]])


def kiosk_modern(k):
    k.material("wall", "#b9b4a6", rough=0.6, pattern="seams", size=(0.8, 3.0), vary=0.08)
    k.material("trim", "#55595a", rough=0.5, metal=0.2)
    k.material("shutter", "#a5a7a4", rough=0.5, metal=0.2, pattern="paving", size=(6.0, 0.08), line=0.012, vary=0.04)
    k.material("inside", "#c9b48c", rough=0.8, kind="light", lit=0.55)
    k.material("sign", "#e2ddcf", rough=0.4, kind="light", lit=0.45)
    k.material("a", "#93372f", rough=0.9), k.material("b", "#ded7c6", rough=0.9)
    k.material("door", "#77797a", rough=0.5)
    k.material("roofing", "#6f6f6b", rough=0.95, vary=0.15)
    inks(k, 0.2)
    w, d, h = 3.2, 2.4, 2.8
    y = -d / 2
    if k.lod == 2:
        with k.use("wall"):
            k.box(w, d, h)
        with k.use("trim"):
            k.box(w + 0.1, d + 0.1, 0.3, 0, 0, h - 0.25)
        with k.use("inside"):
            lay(k, box(-1.2, 1.0, 0.8, 2.1), y - 0.01)
        awning(k, 2.4, 2.25, 0.9, 0.35, y, 1, "a", "b", 0)
        return
    x0, x1, z0, z1 = -1.35, 0.85, 1.0, 2.12                          # the serving hatch
    with k.use("wall"):
        for length in k.sides([(-w / 2, y), (w / 2, y), (w / 2, d / 2), (-w / 2, d / 2)]):
            if length > 3 and k.M[1, 3] < 0:
                lay(k, box(0, 0.1, w, h - 0.3).difference(box(x0 + w / 2, z0, x1 + w / 2, z1)))
            else:
                k.face([(0, 0, 0.1), (length, 0, 0.1), (length, 0, h - 0.3), (0, 0, h - 0.3)])
    with k.use("trim"):
        k.box(w + 0.04, d + 0.04, 0.12)
        k.sweep([(0, 0), (0.06, 0), (0.06, 0.34), (-0.1, 0.34)], [(-w / 2, y), (w / 2, y), (w / 2, d / 2), (-w / 2, d / 2)], closed=True, z=h - 0.34)
        k.box(x1 - x0 + 0.2, 0.42, 0.04, (x0 + x1) / 2, y - 0.12, z0 - 0.02, bottom=True)
    with k.use("roofing"):
        k.flat(box(-w / 2 + 0.05, y + 0.05, w / 2 - 0.05, d / 2 - 0.05), h - 0.05)
    deep = 0.7 if k.lod == 0 else 0.0
    with k.use("inside"):
        lay(k, box(x0, z0, x1, z1), y + (deep or -0.004))
        if deep:
            for a, b in (((x0, y + deep), (x0, y)), ((x1, y), (x1, y + deep))):
                k.face([(*a, z0), (*b, z0), (*b, z1), (*a, z1)][::-1])
            p = [(x0, y, z1), (x1, y, z1), (x1, y + deep, z1), (x0, y + deep, z1)]
            k.face(p[::-1]), k.face([(a, b, z0) for a, b, _ in p])
    with k.use("shutter"):                                          # the shutter, rolled up over the hatch by a third
        lay(k, box(x0, z1 - 0.22, x1, z1), y - 0.006)
    if k.lod == 0:
        with k.at(x0 + 0.1, 0, z0 + 0.42):
            covers(k, x1 - x0 - 0.2, 0.42, 7, 1, 12, y + deep - 0.01)
        with k.use("trim"):
            for x in (x0 - 0.03, x1 + 0.03):
                k.box(0.06, 0.05, z1 - z0 + 0.1, x, y - 0.02, z0)
            k.box(0.9, 0.5, 0.34, 0.6, 0.4, h - 0.05)                   # cooling unit on the roof
        with k.use("door"):
            with k.at(yaw=180):
                lay(k, box(-0.5, 0.12, 0.4, 2.12), y - 0.006)
        picture(k, [("p_ink", box(0.98, 1.05, 1.50, 1.95)), ("p_paper", print_(1.03, 1.45, 1.80, 1.12, 0.022, 0.062, 7)), ("p_yellow", box(1.03, 1.84, 1.45, 1.90))], y - 0.01)       # the list of prices
    k_word = [("sign", box(-w / 2 + 0.1, h - 0.29, w / 2 - 0.1, h - 0.05)), ("p_wine", text("PAVILON", 0.135, 0, h - 0.238, "semi", gap=0.12))]
    picture(k, k_word if k.lod == 0 else k_word[:1], y - 0.066)
    with k.nocollide():
        awning(k, 2.5, 2.38, 0.95, 0.38, y - 0.01, 9 if k.lod == 0 else 5, "a", "b")
        if k.lod == 0:
            with k.use("trim"):
                for x in (-1.2, 1.2):
                    k.beam((x, y - 0.93, 1.99), (x, y, 1.85), 0.02, 0.02)


def stall(k):
    """Wooden hut of a Christmas market: board roof, striped cloth along the eaves, fir garland with small lamps, shelves with jars and gingerbread."""
    k.material("wood", "#6b4c30", rough=0.85, pattern="planks", size=(2.6, 0.12), vary=0.16)
    k.material("beam", "#4b3524", rough=0.85, vary=0.12)
    k.material("boards", "#5d5248", rough=0.92, pattern="planks", size=(3.4, 0.16), vary=0.2)
    k.material("a", "#7f2f29", rough=0.9), k.material("b", "#cfc6b2", rough=0.9)
    k.material("inside", "#a97a45", rough=0.8, kind="light", lit=0.45)
    k.material("bulb", "#ffe2b0", rough=0.4, kind="light", lit=1.4)
    k.material("fir", "#26392a", rough=0.95, vary=0.2)
    k.material("cake", "#8a5a34", rough=0.7), k.material("honey", "#b0742a", rough=0.25), k.material("lid", "#a39a86", rough=0.5, metal=0.4)
    w, d, z1, ridge, over = 3.0, 2.0, 2.15, 2.95, 0.35
    y, slope = -d / 2, (ridge - z1) / (d / 2)
    eave = z1 - slope * over                                        # height of the roof at its edge
    if k.lod == 2:
        with k.use("wood"):
            k.box(w, d, 2.2)
        with k.use("inside"):
            lay(k, box(-1.35, 1.0, 1.35, 1.8), y - 0.01)
        with k.use("boards"):
            roof(k, w + 0.3, d + 2 * over, eave, ridge - eave, 0)
        return
    with k.use("wood"):
        k.box(w, 0.05, 0.98, 0, y + 0.025), k.box(w, 0.05, z1 - 0.06, 0, d / 2 - 0.025)
        for x in (-w / 2 + 0.025, w / 2 - 0.025):
            k.box(0.05, d, z1 - 0.06, x, 0)
            for s in (-1, 1):                                       # gables, both sides
                p = [(x + s * 0.025, -d / 2, z1 - 0.07), (x + s * 0.025, d / 2, z1 - 0.07), (x + s * 0.025, 0, ridge - 0.07)]
                k.face(p if s > 0 else p[::-1])
    with k.use("boards"):
        roof(k, w + 0.3, d + 2 * over, eave, ridge - eave, 0.05)
    with k.use("inside"):
        lay(k, box(-w / 2 + 0.06, 0.9, w / 2 - 0.06, z1), d / 2 - 0.06)
    with k.use("beam"):
        for x in (-w / 2 + 0.05, w / 2 - 0.05):
            k.box(0.11, 0.11, z1 - 0.07, x, y + 0.06)
        k.box(w + 0.06, 0.45, 0.05, 0, y - 0.10, 0.96, bottom=True)
        if k.lod == 0:
            for z in (1.32, 1.66):                                  # shelves at the back
                k.box(w - 0.12, 0.24, 0.03, 0, d / 2 - 0.18, z)
            for i in range(9):                                      # upright laths in front of the counter
                k.box(0.06, 0.02, 0.88, -1.32 + 0.33 * i, y - 0.01, 0.04)
    n, f = 13 if k.lod == 0 else 5, y - over + 0.03                 # striped cloth that hangs from the eaves
    with k.nocollide():
        for i in range(n):
            x0, x1 = (w + 0.2) * (i / n - 0.5), (w + 0.2) * ((i + 1) / n - 0.5)
            q = [(x0, f, eave - 0.24), (x1, f, eave - 0.24), (x1, f, eave - 0.04), (x0, f, eave - 0.04)]
            if k.lod == 0:
                q[:2] = [(x0, f, eave - 0.18), ((x0 + x1) / 2, f, eave - 0.26), (x1, f, eave - 0.18)]
            with k.use("a" if i % 2 == 0 else "b"):
                k.face(q), k.face([(a, b + 0.006, c) for a, b, c in q[::-1]])
    if k.lod:
        return
    r = np.random.default_rng(3)
    with k.nocollide():
        hang = lambda x: eave - 0.02 - 0.09 * abs(math.sin(x * math.pi / 1.1))
        path = np.linspace(-w / 2 - 0.12, w / 2 + 0.12, 19)
        with k.use("fir"):
            k.tube([(x, f - 0.04, hang(x) + r.uniform(-0.012, 0.012)) for x in path], 0.05, 4)
            for s in (-1, 1):                                       # and up the edges of the gable
                k.tube([(s * (w / 2 + 0.16), t * (d / 2 + over), eave + (1 - abs(t)) * (ridge - eave) - 0.02) for t in np.linspace(-1, 1, 7)], 0.045, 4)
        with k.use("bulb"):
            for x in np.linspace(-w / 2, w / 2, 13):
                k.box(0.028, 0.028, 0.036, x, f - 0.09, hang(x) - 0.03, bottom=True)
        for i in range(12):                                         # jars and boxes on the counter and the shelves
            x = -1.27 + 0.23 * i
            h = r.uniform(0.09, 0.15)
            for z, q in ((1.35, d / 2 - 0.17), (1.69, d / 2 - 0.17)):
                with k.use(("honey", "a", "cake", "b")[r.integers(4)]):
                    k.box(0.10, 0.10, h, x, q, z)
        for i in range(7):
            x = -1.25 + 0.20 * i
            with k.use("honey"):
                k.lathe([(0.05, 1.01), (0.05, 1.12), (0.035, 1.135)], 7, x, y - 0.12)
            with k.use("lid"):
                k.lathe([(0.04, 1.13), (0.04, 1.155), (0, 1.158)], 7, x, y - 0.12)
        with k.use("cake"):                                         # hearts of gingerbread on strings
            heart = shapely.union_all([disc(0.05, -0.036, 0.03, 8), disc(0.05, 0.036, 0.03, 8), Polygon([(-0.08, 0.012), (0, -0.09), (0.08, 0.012)])])
            lay(k, MultiPolygon([moved(heart, x, 1.80 + dz) for x, dz in zip(np.arange(-1.2, 1.3, 0.24), r.uniform(-0.05, 0.03, 11))]), y + 0.10)
            k.box(0.8, 0.34, 0.07, 0.75, y - 0.10, 1.01)
        with k.use("b"):
            lay(k, MultiPolygon([box(0.40 + 0.12 * i, 1.03, 0.47 + 0.12 * i, 1.065) for i in range(6)]), y - 0.274)


KINDS = {n: globals()[n] for n in ("column", "column_lit", "billboard", "poster", "totem", "info_board", "guidepost", "map_board", "flag_hungary", "flag_europe", "flag_city", "flag_advert", "flag_pole", "kiosk_green", "kiosk_modern", "stall")}
INFO = {"kiosk_modern": [[[-1.35, -1.53, 1.02], [0.95, -1.53, 1.02], "ledge"], [[-1.66, -1.26, 2.8], [1.66, -1.26, 2.8], "ledge"], [[1.66, -1.26, 2.8], [1.66, 1.26, 2.8], "ledge"], [[1.66, 1.26, 2.8], [-1.66, 1.26, 2.8], "ledge"], [[-1.66, 1.26, 2.8], [-1.66, -1.26, 2.8], "ledge"]],
        "stall": [[[-1.53, -1.325, 1.01], [1.53, -1.325, 1.01], "ledge"]], "kiosk_green": [[[-0.6, -1.39, 0.97], [0.6, -1.39, 0.97], "ledge"]]}


if __name__ == "__main__":
    run(KINDS, INFO)
