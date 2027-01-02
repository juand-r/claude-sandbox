"""Carved stone with round forms for the well-known houses: heads, shells, garlands, scrolls, ropes, shields.

A carving is a list of soft bodies as k.blobs takes them: (x, y, z, rx, ry, rz[, yaw, pitch, roll]) and rods ("cap", ax, ay, az, bx, by, bz, r0, r1). They stand in the frame of a wall:
x along the wall, -y outside, z up, metres. The functions below give such lists, each about its own middle; put() moves and scales a list, both() adds its mirror image.
carve() joins the bodies of a list to one surface, keeps what stands before the wall and reduces it to a number of triangles.
"""
import hashlib
import json
import math
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
from kit import kit as kit_module  # noqa: E402

FAR_SHARE = 0.16                                                     # triangles of a carving at level 1, as a share of those at level 0


# ---- one surface -------------------------------------------------------------------------------------------------------------------------

def _surface(spec, res, smooth, tris, wall):
    """Corners, faces and normals of the front of a carving; made once and kept in the build folder.
    The normals come from the fine surface before its reduction: so a face keeps its eyes and its mouth in the light with 150 triangles."""
    import fast_simplification
    from scipy.spatial import cKDTree
    key = hashlib.sha1(json.dumps(["carved 3", [[q if isinstance(q, str) else round(float(q), 4) for q in s] for s in spec], res, smooth, tris, wall]).encode()).hexdigest()
    store = common.BUILD / "kit_cache" / f"{key}.npz"
    if store.exists():
        with np.load(store) as d:
            return d["v"], d["f"], d["n"]
    v, f, _ = kit_module._blob_mesh(spec, res, smooth, None)
    f = f[(v[f][:, :, 1] < wall + 0.3 * res).any(1)]                  # nobody sees the part inside the wall
    used, f = np.unique(f, return_inverse=True)
    v, f = v[used], f.reshape(-1, 3)
    c = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    n = np.zeros_like(v)
    for i in range(3):
        np.add.at(n, f[:, i], c)
    n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    if len(f) > tris:
        fine = v
        for hard in (4, 5, 7):                                        # gently first; thin parts need a harder pass to come down to the number
            if len(f) > 1.1 * tris:
                v, f = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_count=int(tris), agg=hard)
        v, f = np.asarray(v, float), np.asarray(f, int)
        n = n[cKDTree(fine).query(v)[1]]
    store.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=store.parent, suffix=".npz", delete=False) as t:
        np.savez(t, v=v, f=f, n=n)
    os.replace(t.name, store)
    return v, f, n


def carve(k, spec, tris=160, mat="trim", x=0.0, z=0.0, y=0.0, f=1.0, res=0.0, smooth=0.25, far=False, wall=0.0):
    """Draws a carving at level 0 (with far=True also at level 1, with fewer triangles). x, z: where its middle stands, f: size, y: plane of the wall, res: cell of the grid, 0: from the size."""
    if k.lod == 2 or k.lod == 1 and not far:
        return
    spec = [tuple(q if isinstance(q, str) else float(q) for q in s) for s in spec]
    ends = np.array([e for s in spec for e in ([s[1:4], s[4:7]] if s[0] == "cap" else [s[:3]])])
    res = res or float(np.clip(np.ptp(ends, axis=0).max() / 110, 0.011, 0.045))
    v, g, n = _surface(spec, res, smooth, tris if k.lod == 0 else max(12, int(tris * FAR_SHARE)), wall)
    with k.at(x, y, z, scale=f), k.use(mat), k.nocollide():
        k.mesh(v, g, n=n)


# ---- lists -------------------------------------------------------------------------------------------------------------------------------

def put(spec, x=0.0, z=0.0, f=1.0, y=0.0, turn=0.0):
    """A list moved, scaled and turned in the plane of the wall (degrees, counter-clockwise seen from the street)."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    p = lambda a, b, d: (x + f * (a * c - d * s), y + f * b, z + f * (a * s + d * c))
    out = []
    for q in spec:
        if q[0] == "cap":
            out.append(("cap", *p(*q[1:4]), *p(*q[4:7]), q[7] * f, q[8] * f))
        else:
            e = list(q[6:]) + [0, 0, 0]
            out.append((*p(*q[:3]), q[3] * f, q[4] * f, q[5] * f, e[0], e[1], e[2] + turn))
    return out


def bend(spec, path, at=0.0):
    """A list whose x runs along a line of the plan, given by points (x, y) from left to right seen from outside; at: metres from its start to the middle of the list."""
    P = np.array(path, float)
    d = np.diff(P, axis=0)
    L = np.hypot(*d.T)
    S = np.r_[0, np.cumsum(L)]

    def place(x, y, z):
        u = min(max(at + x, 0.0), S[-1] - 1e-6)
        i = int(np.searchsorted(S, u, "right")) - 1
        e = d[i] / L[i]
        return (*(P[i] + e * (u - S[i]) + y * np.array([-e[1], e[0]])), z), math.degrees(math.atan2(e[1], e[0]))

    out = []
    for q in spec:
        if q[0] == "cap":
            out.append(("cap", *place(*q[1:4])[0], *place(*q[4:7])[0], *q[7:]))
        else:
            e, (pos, yaw) = list(q[6:]) + [0, 0, 0], place(*q[:3])
            out.append((*pos, *q[3:6], e[0] + yaw, e[1], e[2]))
    return out


def both(spec):
    """A list and its mirror image."""
    return spec + [("cap", -q[1], q[2], q[3], -q[4], q[5], q[6], q[7], q[8]) if q[0] == "cap" else (-q[0], *q[1:6], *([-q[6], q[7], -q[8]] if len(q) > 8 else q[6:])) for q in spec]


def rod(points, r0, r1=None, y=0.0):
    """Rods along points (x, z) or (x, y, z), from thickness r0 to r1."""
    p = [(a[0], y, a[1]) if len(a) == 2 else tuple(a) for a in points]
    r = np.linspace(r0, r0 if r1 is None else r1, len(p))
    return [("cap", *a, *b, r[i], r[i + 1]) for i, (a, b) in enumerate(zip(p[:-1], p[1:]))]


def head(hair=True, beard=False):
    """Face 1 m high that looks out of the wall, its middle at the nose: straight brows over deep eyes, lips, chin, hair in locks. It needs about 150 triangles."""
    s = [(0, 0.0, 0.06, 0.34, 0.3, 0.44), (0, -0.12, -0.2, 0.24, 0.24, 0.26), ("cap", 0, -0.3, 0.16, 0, -0.43, -0.08, 0.055, 0.085)]
    s += both([("cap", 0.06, -0.33, 0.2, 0.27, -0.2, 0.17, 0.06, 0.05), (0.2, -0.23, -0.12, 0.11, 0.1, 0.11)])
    s += [(0, -0.36, -0.25, 0.12, 0.06, 0.035), (0, -0.34, -0.34, 0.1, 0.06, 0.035), (0, -0.29, -0.45, 0.1, 0.1, 0.08)]
    if hair:
        s += both([(0.13, -0.14, 0.5, 0.2, 0.24, 0.15), (0.33, -0.1, 0.38, 0.16, 0.22, 0.17), (0.42, -0.06, 0.12, 0.12, 0.18, 0.18), (0.43, -0.04, -0.14, 0.11, 0.15, 0.16), (0.37, -0.02, -0.38, 0.12, 0.14, 0.16)])
    if beard:
        s += [(0, -0.24, -0.66, 0.16, 0.16, 0.26), *both([(0.17, -0.2, -0.5, 0.11, 0.14, 0.2), ("cap", 0.02, -0.38, -0.2, 0.18, -0.27, -0.34, 0.05, 0.05)])]
    return s


def scroll(r=0.5, turns=1.35, t=0.0, side=1):
    """Volute of radius r which opens upwards and winds inwards; t: thickness of its band, side: -1 winds the other way."""
    t = t or r * 0.2
    a = np.linspace(0, 2 * math.pi * turns, int(9 * turns))
    q = r * (1 - 0.72 * a / a[-1])
    pts = [(side * u * math.cos(w), -0.06 - 0.5 * t * i / len(a), u * math.sin(w)) for i, (u, w) in enumerate(zip(q, a))]
    return rod(pts, t, t * 0.85) + [(0, -0.1, 0, r * 0.22, r * 0.3, r * 0.22)]


def shell(r=0.5, n=7, spread=150.0):
    """Scallop that opens upwards from its point at z = 0."""
    a = np.radians(90 + np.linspace(-spread / 2, spread / 2, n))
    return [("cap", 0, -0.05 * r, 0, r * math.cos(t), -0.34 * r, r * math.sin(t), 0.06 * r, 0.19 * r) for t in a] + both([(0.2 * r, -0.12 * r, 0.02 * r, 0.16 * r, 0.16 * r, 0.12 * r)])


def garland(a, b, sag, r=0.12, n=7, ends=True):
    """Hanging garland of fruit and leaves between two points (x, z), thick in the middle."""
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        q = r * (0.72 + 0.5 * math.sin(math.pi * u)) * (1.0, 0.86)[i % 2]
        out.append((a[0] + (b[0] - a[0]) * u, -q * (0.75, 0.55)[i % 2], a[1] + (b[1] - a[1]) * u - sag * 4 * u * (1 - u), q * 1.15, q, q * 1.1))
    return out + ([(p[0], -r * 0.6, p[1], r * 0.8, r * 0.8, r * 0.8) for p in (a, b)] if ends else [])


def bunch(h=0.6, r=0.12, n=5):
    """Fruit and leaves that hang down from z = 0."""
    return [((0.35 if i % 2 else -0.3) * r * (i > 0), -r * 0.6, -h * (i + 0.4) / n, r * (0.75 + 0.45 * math.sin(math.pi * (i + 0.6) / n)), r * 0.85, h / n * 0.72) for i in range(n)]


def leaves(r=0.5, n=5, spread=200.0, y=-0.05):
    """Fan of pointed leaves from the middle upwards."""
    a = np.radians(90 + np.linspace(-spread / 2, spread / 2, n))
    return [q for t in a for q in (("cap", 0, y, 0, 0.62 * r * math.cos(t), y - 0.28 * r, 0.62 * r * math.sin(t), 0.12 * r, 0.16 * r), ("cap", 0.62 * r * math.cos(t), y - 0.28 * r, 0.62 * r * math.sin(t), r * math.cos(t), y - 0.12 * r, r * math.sin(t), 0.16 * r, 0.04 * r))]


def shield(w=0.8, h=1.1, edge=0.09):
    """Domed oval shield with a thick rim and rolled ends above and below."""
    t = np.linspace(0, 2 * math.pi, 15)
    rim = rod([(w / 2 * math.cos(a), h / 2 * math.sin(a)) for a in t], edge, y=-0.1)
    return [(0, -0.03, 0, w * 0.47, 0.12, h * 0.47), *rim, ("cap", -w * 0.28, -0.14, h * 0.54, w * 0.28, -0.14, h * 0.54, edge * 1.1, edge * 1.1), ("cap", -w * 0.16, -0.14, -h * 0.55, w * 0.16, -0.14, -h * 0.55, edge, edge)]


def rope(points, r=0.05):
    """Rope along points (x, z): rods with a knot at each point, which reads as twisted from the street."""
    return rod(points, r, y=-r) + [(a[0], -r * 1.2, a[1], r * 1.35, r * 1.35, r * 1.35) for a in points]


def tendril(x1, z1, r=0.06, curl=0.22):
    """Branch from the middle to (x1, z1) which ends in a curl, with two leaves."""
    s = 1 if x1 >= 0 else -1
    pts = [(0, 0), (x1 * 0.35, z1 * 0.1 + curl * 0.5), (x1 * 0.7, z1 * 0.55 + curl * 0.35), (x1, z1)]
    return rod(pts, r * 1.3, r, y=-r) + put(scroll(curl, 1.0, r * 0.9, -s), x1 - s * curl * 0.9, z1) + [("cap", x1 * 0.4, -r, z1 * 0.15 + curl * 0.5, x1 * 0.5, -r * 1.5, z1 * 0.15 - curl * 0.7, r * 1.3, r * 0.5), ("cap", x1 * 0.6, -r, z1 * 0.5 + curl * 0.3, x1 * 0.5, -r * 1.5, z1 * 0.5 + curl * 1.3, r * 1.3, r * 0.5)]


def child(seated=True):
    """Naked child with a large head, 1 m high when it stands, looking towards -y."""
    b = [(0, 0.0, 0.5, 0.16, 0.14, 0.26), (0, -0.02, 0.88, 0.13, 0.14, 0.15), (0, 0.03, 0.97, 0.13, 0.12, 0.09)]
    for q in (-1, 1):
        if seated:
            b += [("cap", q * 0.09, -0.03, 0.3, q * 0.13, -0.36, 0.36, 0.1, 0.085), ("cap", q * 0.13, -0.36, 0.36, q * 0.12, -0.4, 0.05, 0.08, 0.05), (q * 0.12, -0.46, 0.03, 0.05, 0.1, 0.04)]
        else:
            b += [("cap", q * 0.08, 0, 0.35, q * 0.1, -0.04, 0.03, 0.1, 0.06)]
    return b


def person(h=1.7, pose="stand", turn=0.0, seed=0):
    """Figure of a relief, h metres high, feet at z = 0. pose: stand, reach (an arm stretched out), up (an arm lifted), kneel. turn: -1 to 1, where it looks."""
    lean = (0.03, -0.04, 0.0, 0.05)[seed % 4] * h
    low = {"kneel": 0.3}.get(pose, 0.0) * h
    top = h - low if pose == "kneel" else h
    b = [(lean, -0.12, top - 0.085 * h, 0.07 * h, 0.08 * h, 0.085 * h), (lean + turn * 0.06 * h, -0.15, top - 0.09 * h, 0.03 * h, 0.05 * h, 0.03 * h)]
    b += [("cap", lean, -0.1, top - 0.24 * h, lean * 0.5, -0.08, top - 0.46 * h, 0.105 * h, 0.085 * h)]
    if pose == "kneel":
        b += [("cap", 0, -0.08, top - 0.46 * h, turn * 0.16 * h, -0.12, 0.1 * h, 0.1 * h, 0.09 * h), ("cap", turn * 0.16 * h, -0.12, 0.08 * h, -turn * 0.18 * h, -0.08, 0.07 * h, 0.08 * h, 0.06 * h)]
    else:
        b += [("cap", lean * 0.5, -0.08, top - 0.46 * h, -0.045 * h, -0.07, 0.06 * h, 0.1 * h, 0.085 * h), ("cap", lean * 0.5, -0.06, top - 0.5 * h, 0.07 * h, -0.07, 0.06 * h, 0.09 * h, 0.085 * h)]
    hand = {"reach": (0.3 * turn or 0.3, 0.72), "up": (0.16 * turn or 0.16, 1.02)}.get(pose, (0.1, 0.6))
    q = 1 if hand[0] > 0 else -1
    b += rod([(lean + q * 0.1 * h, -0.13, top - 0.2 * h), (lean + (q * 0.12 + hand[0] * 0.5) * h * 0.9, -0.17, top - (1.0 - (0.66 + hand[1]) / 2) * h), (lean + hand[0] * h, -0.16, top - (1.0 - hand[1]) * h)], 0.045 * h, 0.03 * h)
    b += rod([(lean - q * 0.11 * h, -0.12, top - 0.2 * h), (lean - q * 0.15 * h, -0.15, top - 0.36 * h), (lean - q * 0.02 * h, -0.2, top - 0.43 * h)], 0.045 * h, 0.035 * h)
    return b


def ionic(w=1.0, r=0.24):
    """Head of a flat pillar with two volutes, eggs between them and a garland below; w: width of the pillar, 0.85 m high."""
    return both(put(scroll(r, 1.5, r * 0.3, -1), w / 2 - 0.06, 0.55)) + [("cap", -w / 2, -0.06, 0.55 + r * 0.95, w / 2, -0.06, 0.55 + r * 0.95, 0.07, 0.07)] + [(x * w, -0.08, 0.6, 0.085 * w, 0.1, 0.11) for x in (-0.16, 0.0, 0.16)] + garland((-w * 0.4, 0.36), (w * 0.4, 0.36), 0.2, 0.085, 5, False)


def leaf_head():
    """Head of a column with the radius 1 and its axis at (0, 0): eight thick leaves and four volutes, 2.1 high; for carve(..., wall=99)."""
    out = []
    for i in range(8):
        a = math.radians(45 * i)
        u, v = math.sin(a), -math.cos(a)
        at = lambda r: (r * u, r * v)
        out += [("cap", *at(0.9), 0.05, *at(1.02), 0.75, 0.3, 0.28), (*at(1.18), 1.02, 0.26, 0.26, 0.2)] if i % 2 == 0 else [("cap", *at(0.92), 0.6, *at(1.1), 1.35, 0.26, 0.22), ("cap", *at(1.1), 1.35, *at(1.5), 1.95, 0.22, 0.2), (*at(1.52), 1.9, 0.3, 0.3, 0.26)]
    return out


def rose(r=0.2, n=6):
    """Flower with n round petals."""
    return [(0.62 * r * math.cos(t), -0.25 * r, 0.62 * r * math.sin(t), 0.36 * r, 0.3 * r, 0.36 * r) for t in np.arange(n) * 2 * math.pi / n] + [(0, -0.4 * r, 0, 0.3 * r, 0.3 * r, 0.3 * r)]


def saint(hold="book", hat="", beard=True, staff=1):
    """Standing figure in a long robe and a cloak with folds, 1 m high, looking towards -y; for carve(..., wall=9).
    hold: book, child or bless; hat: crown, mitre or veil; staff: side (1 or -1) of the hand that reaches out for a staff, 0 = none."""
    q = staff or 1
    b = [("cap", 0.01, 0, 0.05, 0, 0, 0.5, 0.155, 0.11), ("cap", 0, 0, 0.48, 0, 0, 0.72, 0.105, 0.11), ("cap", -0.1, 0, 0.77, 0.1, 0, 0.77, 0.055, 0.055), ("cap", 0, 0, 0.78, 0, -0.01, 0.86, 0.045, 0.04)]
    b += [("cap", x * 1.3, -0.15 + 2.2 * x * x, 0.02, x * 0.55, -0.105, 0.5, 0.032, 0.018) for x in (-0.115, -0.055, 0.01, 0.068, 0.12)]
    b += [("cap", -q * 0.14, -0.06, 0.34, q * 0.1, -0.13, 0.54, 0.03, 0.04), ("cap", -q * 0.13, -0.07, 0.27, q * 0.09, -0.14, 0.44, 0.025, 0.03)]
    b += both([("cap", 0.12, 0.05, 0.76, 0.17, 0.06, 0.07, 0.05, 0.075)])
    b += put(head(hat != "veil", beard), 0, 0.905, 0.145, -0.01)
    b += rod([(q * 0.14, 0, 0.765), (q * 0.235, -0.05, 0.62), (q * 0.275, -0.12, 0.73)], 0.05, 0.03) if staff else rod([(0.14, 0, 0.765), (0.2, -0.06, 0.58), (0.05, -0.17, 0.55)], 0.05, 0.035)
    b += rod([(-q * 0.14, 0, 0.765), (-q * 0.2, -0.07, 0.6), (-q * 0.05, -0.18, 0.69 if hold == "bless" else 0.61)], 0.05, 0.03)
    if hold == "book":
        b += [(-q * 0.06, -0.19, 0.67, 0.055, 0.03, 0.075)]
    if hold == "child":
        b += put(child(), -q * 0.1, 0.58, 0.34, -0.12)
    if hat == "crown":
        b += [(0, 0, 0.985, 0.06, 0.06, 0.03)] + [("cap", x, y, 0.985, x * 1.25, y * 1.25, 1.03, 0.014, 0.01) for x, y in ((-0.05, -0.02), (-0.027, -0.05), (0.0, -0.06), (0.027, -0.05), (0.05, -0.02))]
    if hat == "mitre":
        b += [("cap", 0, 0, 0.965, 0, 0, 1.075, 0.07, 0.02)]
    if hat == "veil":
        b += [(0, 0.03, 0.935, 0.08, 0.075, 0.085)] + both([("cap", 0.065, 0.01, 0.92, 0.1, 0.02, 0.73, 0.035, 0.05)])
    return b


def horse(L=1.9, rider=True):
    """Walking horse of a relief seen from the side, looking towards -x, feet at z = 0; its rider lifts a hand."""
    f = L / 1.9
    b = [("cap", -0.42, -0.14, 0.98, 0.42, -0.12, 1.0, 0.25, 0.24), ("cap", -0.52, -0.15, 1.05, -0.78, -0.15, 1.5, 0.17, 0.11), ("cap", -0.78, -0.15, 1.52, -1.02, -0.16, 1.26, 0.1, 0.06), ("cap", 0.62, -0.1, 1.05, 0.78, -0.1, 0.55, 0.08, 0.05)]
    for x0, z0, pts in ((-0.48, 0.85, ((-0.66, 0.62), (-0.52, 0.34), (-0.56, 0.05))), (-0.38, 0.85, ((-0.38, 0.45), (-0.36, 0.05))), (0.45, 0.9, ((0.42, 0.48), (0.55, 0.3), (0.46, 0.05))), (0.52, 0.9, ((0.64, 0.5), (0.72, 0.28), (0.7, 0.05)))):
        b += rod([(x0, z0), *pts], 0.1, 0.05, y=-0.13)
    if rider:
        b += [("cap", -0.05, -0.16, 1.25, -0.08, -0.16, 1.68, 0.12, 0.14), (-0.1, -0.18, 1.95, 0.1, 0.11, 0.13), ("cap", 0.0, -0.26, 1.2, -0.12, -0.28, 0.72, 0.1, 0.07), *rod([(-0.2, 1.72), (-0.42, 1.6), (-0.5, 1.85)], 0.06, 0.05, y=-0.2), ("cap", 0.05, -0.12, 1.7, 0.4, -0.1, 1.2, 0.1, 0.14)]
    return put(b, 0, 0, f)
