"""The pixels of every roof in the aerial photograph of 2016.  python roofs_look.py [part/parts [core]]   (after roofs_lean.py; about 25 minutes in one piece; blocks that are done are kept; core: only what one can skate through)

For each square of 1024 m the picture is read once, and for each house in it:

1  place()    where its roof stands.  First guess: outline + eave * lean (roofs_lean.py).  Then the outline is moved by up to REACH m and stays where it lies on edges of the picture and has neither
              leaves nor deep shadow inside.  Neighbours are heard first: outlines in the map are often off by the same few metres for a whole street.  To go far away from the first guess costs, but not more and
              more (a t-distribution), so a house that is plainly 6 m beside its outline is found.
2  visible()  which pixels show it.  All houses are drawn as blocks from low to high, each from its foot to its eave along the lean: what stays visible of a roof is the roof itself, without the walls and roofs of
              taller neighbours in front of it.  The pixels at the rim are left out.
3  sample()   up to PLAIN + ODD pixels of it, a small picture of it in its own axes, and how rough it is.

Writes BUILD/roofs_cache/look/<i>_<j>.npz:
  house [n]            number of the house in buildings.pkl
  at [n, 2], fit [n]   m, from the outline to the edge of the roof (east, north); how well the outline fits there, in standard deviations
  count [n, 4]         visible pixels, pixels of the whole outline, pixels with leaves, pixels in deep shadow
  rough [n]            mean difference of a pixel from its surroundings, grey values
  first [n + 1], rgb [k, 3], odd [k], gable [k, 2], hip [k, 2]      the pixels: colour; does it show leaves or deep shadow; slope that a gabled or a hipped roof would have there: normal (east, north) * 127
  small [n, SMALL, 3]  mean colour in cells of the longer by the shorter axis of the house, 0 where nothing is visible
  road [r, 5]          number of the photograph, middle colour and number of the pixels of open carriageways of asphalt: the light and the tint differ from photograph to photograph
"""
import sys
import time

import cv2
import numpy as np
import scipy.ndimage as nd
import shapely
from scipy.spatial import cKDTree

import buildings_roof
import buildings_roofs
import buildings_shape
import ortho
import pack_ground
import packlib as P
import roofs_lean as L

OUT = L.CACHE / "look"
PIXEL, BLOCK, MARGIN = ortho.FINE, L.BLOCK, 80.0
REACH = 8.0                    # m, the farthest that a roof is looked for from the first guess
LEAVES, SHADOW = (0.07, 0.14), (55.0, 35.0)      # (2 g - r - b) / (r + g + b) of leaves; brightness of deep shadow: from the first to the second the doubt grows from 0 to 1
AWAY = 8.0                     # standard deviations of fit that an outline full of leaves or shadow is worse than one without
INSIDE = 400                   # points at most in an outline to look for leaves
NEAR_CELL, NEAR_BLUR = 64.0, 0.9                 # m, cells whose houses are heard together; cells
NEAR_WIDE, NEAR_GAIN = 2.0, 2.5                  # m, usual fault of the outlines of a street; standard deviations by which another place must fit a street better than the first guess
FAULT = 0.8                    # m, usual fault of a single outline against its street
DOUBT = (0.18, 0.7)            # share of the height and m by which the height in buildings.pkl is usually wrong
KERB, WHITE_LINE = 2.0, 215    # m, asphalt that is not looked at along the kerbs; brightest channel of asphalt, above it are lines and cars
PLAIN, ODD = 160, 40           # pixels of a roof that are kept: ordinary ones, ones with leaves or in deep shadow
SMALL = (10, 8)
PLAIN_FILL, PLAIN_CONTACT = 0.9, 0.05            # share of its box that the outline of a simple house fills, share of its outline that touches others
STEEP = 0.5                    # dice for buildings_roof.height_of: the usual pitch of the style


def doubts(rgb):
    """How surely each pixel shows leaves, deep shadow [2, h, w], 0 to 1."""
    a = cv2.GaussianBlur(rgb, (0, 0), 0.7).astype(np.float32)
    total = a.sum(2) + 1
    ramp = lambda v, ends: np.clip((v - ends[0]) / (ends[1] - ends[0]), 0, 1)
    return np.stack([ramp((3 * a[:, :, 1] - total) / total, LEAVES), ramp(a @ np.float32([0.30, 0.55, 0.15]), SHADOW)])


def points_inside(polys):
    """[k, 2] places in the outlines and the number of the first one of each."""
    out, count = [], []
    for p in polys:
        step = max(2 * PIXEL, (p.area / INSIDE) ** 0.5)
        e0, n0, e1, n1 = p.bounds
        x, y = (g.ravel() for g in np.meshgrid(np.arange(e0 + step / 2, e1, step), np.arange(n0 + step / 2, n1, step)))
        m = shapely.contains_xy(p, x, y)
        q = np.column_stack([x[m], y[m]]) if m.any() else np.array([p.representative_point().coords[0]])
        out.append(q)
        count.append(len(q))
    return np.concatenate(out), np.r_[0, np.cumsum(count)].astype(np.int64)


def place(rgb, bad, polys, centre, guess, wide, left, top):
    """Where the roofs stand [n, 2], the common fault of their streets [n, 2], and how well they fit.  guess [n, 2]: first guess, wide [n, 2]: m by which the height may move it."""
    n, r = len(polys), round(REACH / PIXEL)
    side = 2 * r + 1
    gx, gy = L.slopes(rgb)
    reach, at = np.full(n, r, np.int32), np.arange(n, dtype=np.int64) * side * side
    pointer = lambda a: a.ctypes.data_as(L.ctypes.c_void_p)
    pixels = lambda q, first: np.column_stack([(q[:, 0] - left) / PIXEL - 0.5, (top - q[:, 1]) / PIXEL - 0.5]) + np.repeat(guess * (1, -1) / PIXEL, np.diff(first), axis=0)
    q, first = L.outline_points(polys)
    line = np.ascontiguousarray(np.column_stack([pixels(q, first), q[:, 2], -q[:, 3]]), np.float32)
    edge = np.empty(n * side * side, np.uint8)
    cpp = L.library()
    cpp.outlines_on_edges(pointer(gx), pointer(gy), gx.shape[1], gx.shape[0], n, pointer(first), pointer(line), pointer(reach), pointer(at), pointer(edge))
    weight = np.sqrt(np.diff(first))
    q, first = points_inside(polys)
    inner = np.ascontiguousarray(pixels(q, first), np.float32)
    inside = np.empty(n * side * side, np.float32)
    bad = np.ascontiguousarray(bad, np.float32)
    cpp.means_inside(pointer(bad), bad.shape[1], bad.shape[0], n, pointer(first), pointer(inner), pointer(reach), pointer(at), pointer(inside))
    fit = nd.gaussian_filter(edge.reshape(n, side, side).astype(np.float32), (0, 1, 1))
    fit = (fit - fit.mean((1, 2), keepdims=True)) / (fit.std((1, 2), keepdims=True) + 1e-3) - AWAY * inside.reshape(n, side, side)

    d = (np.arange(side) - r) * PIXEL
    de, dn = d[None, :], -d[:, None]
    size = int(max(rgb.shape[:2]) * PIXEL / NEAR_CELL) + 1
    cell = np.clip(np.floor(np.abs(centre - (left, top)) / NEAR_CELL).astype(int), 0, size - 1)
    street, w2 = np.zeros((size, size, side, side), np.float32), np.zeros((size, size))
    np.add.at(street, (cell[:, 1], cell[:, 0]), fit * weight[:, None, None])
    np.add.at(w2, (cell[:, 1], cell[:, 0]), weight ** 2)
    blur = lambda v: nd.gaussian_filter1d(nd.gaussian_filter1d(v, NEAR_BLUR, axis=0, mode="constant"), NEAR_BLUR, axis=1, mode="constant")
    street = blur(street) / np.sqrt(blur(w2) + 1e-6)[:, :, None, None] - 0.5 * (de ** 2 + dn ** 2) / NEAR_WIDE ** 2
    best = street.reshape(size, size, -1).argmax(2)
    gain = street.reshape(size, size, -1).max(2) - street[:, :, r, r]
    common = np.stack([d[best % side], -d[best // side]], -1) * (gain > NEAR_GAIN)[:, :, None]
    common = common[cell[:, 1], cell[:, 0]]

    e, m = de - common[:, 0, None, None], dn - common[:, 1, None, None]
    steep = np.hypot(*wide.T)
    along = wide / np.maximum(steep, 1e-6)[:, None]
    a, b = (e * along[:, 0, None, None] + m * along[:, 1, None, None]) / np.hypot(FAULT, steep)[:, None, None], (m * along[:, 0, None, None] - e * along[:, 1, None, None]) / FAULT
    score = fit - 1.5 * np.log1p((a * a + b * b) / 2)
    k = score.reshape(n, -1).argmax(1)
    return guess + np.column_stack([d[k % side], -d[k // side]]), common, score.reshape(n, -1)[np.arange(n), k]


def visible(shape, rings, foot, head, eave, low, left, top):
    """Number + 1 of the house whose roof each pixel shows, 0 for ground and walls."""
    own = np.zeros(shape, np.int32)
    steps = []
    for k in range(len(rings)):
        m = max(1, int(np.ceil(np.abs(head[k] - foot[k]).max() / PIXEL))) if not low[k] else 1
        steps += [(low[k] + (eave[k] - low[k]) * i / m, k, i / m) for i in range(m)] + [(eave[k], k, 1.0)]
    for _, k, t in sorted(steps):
        t0 = low[k] / eave[k]
        d = foot[k] + (head[k] - foot[k]) * (t0 + (1 - t0) * t)
        cv2.fillPoly(own, [np.round((((r + d - (left, top)) / (PIXEL, -PIXEL)) - 0.5) * 16).astype(np.int32) for r in rings[k]], k + 1 if t == 1.0 else 0, cv2.LINE_8, 4)
    return own


class Faces:
    """The slope at each pixel of a roof, if it were gabled or hipped: normals (east, north) * 127."""

    def __init__(self, buildings, shape):
        self.b, self.s = buildings, shape
        self.near = buildings_roofs.neighbours([{**b, "zone": "core"} for b in buildings])
        self.radius = np.maximum(shape["inradius"], 0.3)
        self.plain = (shape["fill"] > PLAIN_FILL) & (shape["contact"] < PLAIN_CONTACT)        # a box that stands alone: no mesh needed
        self.sine = np.sin(np.radians([buildings_roof.PITCH[b["style"]] for b in buildings]))

    def box(self, k, form, u, v):
        """u, v: m from the middle of the house along its longer and its shorter axis."""
        angle, s = np.radians(self.s["angle"][k]), self.sine[k] * 127
        end = (form == "hipped") & (self.s["length"][k] / 2 - np.abs(u) < self.s["width"][k] / 2 - np.abs(v))
        a, b = np.where(end, np.sign(u), 0) * s, np.where(end, 0, np.sign(v)) * s
        return np.round(np.column_stack([a * np.cos(angle) - b * np.sin(angle), a * np.sin(angle) + b * np.cos(angle)])).astype(np.int8)

    def mesh(self, k, form, head, lean, x, y, left, top):
        b = self.b[k]
        b = {**b, "roof": form, "min_h": 0.0, "roof_h": buildings_roof.height_of({}, {}, form, b["style"], k, self.s, STEEP)}
        mesh = buildings_roofs.roof(b, float(self.radius[k]), self.near.get(k, np.empty((0, 5))))
        up = (mesh["kind"] == buildings_roofs.SLOPE) | (mesh["kind"] == buildings_roofs.FLAT)
        t = mesh["v"][mesh["f"][up].astype(int)].astype(float)
        normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-9)[:, None]
        x0, y0 = x.min(), y.min()
        high = t[:, :, 2] - b["eave"]
        px = np.stack([(t[:, :, 0] + head[0] + high * lean[0] - left) / PIXEL - 0.5 - x0, (top - t[:, :, 1] - head[1] - high * lean[1]) / PIXEL - 0.5 - y0], -1)
        face = np.zeros((y.max() - y0 + 1, x.max() - x0 + 1), np.int32)
        for i, q in enumerate(np.round(px * 16).astype(np.int32)):
            cv2.fillConvexPoly(face, q, i + 1, cv2.LINE_8, 4)
        return np.round(np.vstack([[0, 0, 1], normal])[face[y - y0, x - x0], :2] * 127).astype(np.int8)


def look(i, j, H):
    """Everything about the houses with their middle in one block.  H: arrays of all houses."""
    left, top = i * BLOCK - MARGIN, (j + 1) * BLOCK + MARGIN
    size = BLOCK + 2 * MARGIN
    rgb = ortho.crop(left, top - size, left + size, top, PIXEL, L.YEAR)
    k = H["tree"].query(shapely.box(left, top - size, left + size, top))
    k = np.sort(k[(H["photo"][k] >= 0)])
    polys, eave, lean = H["poly"][k], H["eave"][k], H["lean"][k]
    leaves, shadow = doubts(rgb)
    bad = np.maximum(leaves, shadow)
    head, foot, fit = place(rgb, bad, polys, H["centre"][k], eave[:, None] * lean, (DOUBT[0] * eave + DOUBT[1])[:, None] * lean, left, top)
    rings = [[np.asarray(r.coords)[:, :2] for r in (p.exterior, *p.interiors)] for p in polys]
    own = visible(rgb.shape[:2], rings, foot, head, eave, H["low"][k], left, top)
    f = own.astype(np.float32)
    rim = {s: cv2.erode(f, np.ones((s, s), np.uint8)) != cv2.dilate(f, np.ones((s, s), np.uint8)) for s in (3, 5)}
    grey = rgb.astype(np.float32) @ np.float32([0.30, 0.55, 0.15])
    rough = np.abs(grey - cv2.GaussianBlur(grey, (0, 0), 1.2))
    odd = bad > 0.5
    mine = (np.floor(H["centre"][k] / BLOCK) == (i, j)).all(1)
    pixels = {}
    for s, border in rim.items():
        y, x = np.nonzero((own > 0) & ~border)
        o = own[y, x]
        order = np.argsort(o, kind="stable")
        y, x, o = y[order], x[order], o[order]
        pixels[s] = y, x, np.searchsorted(o, np.arange(len(k) + 2))
    dice = np.random.default_rng([abs(i), abs(j), i > 0, j > 0])
    out = {name: [] for name in ("house", "at", "fit", "count", "rough", "size", "rgb", "odd", "gable", "hip", "small")}
    for q in np.flatnonzero(mine):
        n, p = k[q], polys[q]
        y, x, first = pixels[5 if p.area > 60 else 3]
        y, x = y[first[q + 1]:first[q + 2]], x[first[q + 1]:first[q + 2]]
        o = odd[y, x]
        out["house"].append(n)
        out["at"].append(head[q])
        out["fit"].append(fit[q])
        out["count"].append((len(y), p.area / PIXEL ** 2, (leaves[y, x] > 0.5).sum(), (shadow[y, x] > 0.5).sum()))
        out["rough"].append(rough[y, x].mean() if len(y) else 0)
        chosen = np.concatenate([dice.permutation(np.flatnonzero(o == what))[:most] for what, most in ((False, PLAIN), (True, ODD))])
        out["size"].append(len(chosen))
        small = np.zeros((*SMALL, 3))
        if len(chosen):
            angle = np.radians(H["angle"][n])
            e, m = left + (x + 0.5) * PIXEL - head[q, 0] - H["centre"][n, 0], top - (y + 0.5) * PIXEL - head[q, 1] - H["centre"][n, 1]
            u, v = e * np.cos(angle) + m * np.sin(angle), m * np.cos(angle) - e * np.sin(angle)
            c = np.clip(((u / max(H["length"][n], 1) + 0.5) * SMALL[0]).astype(int), 0, SMALL[0] - 1) * SMALL[1] + np.clip(((v / max(H["width"][n], 1) + 0.5) * SMALL[1]).astype(int), 0, SMALL[1] - 1)
            number = np.bincount(c, minlength=SMALL[0] * SMALL[1])
            small = np.stack([np.bincount(c, rgb[y, x, w], SMALL[0] * SMALL[1]) for w in range(3)], -1) / np.maximum(number, 1)[:, None]
            y, x = y[chosen], x[chosen]
            out["rgb"].append(rgb[y, x])
            out["odd"].append(o[chosen])
            for name, form in (("gable", "gabled"), ("hip", "hipped")):
                faces = H["faces"]
                out[name].append(faces.box(n, form, u[chosen], v[chosen]) if faces.plain[n] else faces.mesh(n, form, head[q], lean[q], x, y, left, top))
        out["small"].append(np.round(small).astype(np.uint8).reshape(*SMALL, 3))
    many = lambda name, width, kind: np.concatenate(out[name]) if out[name] else np.zeros((0, *width), kind)
    return dict(road=roads(i, j, rgb, own, bad, H, k, left, top), house=np.array(out["house"], np.int32), at=np.array(out["at"], np.float32).reshape(-1, 2), fit=np.array(out["fit"], np.float32), count=np.array(out["count"], np.float32).reshape(-1, 4),
                rough=np.array(out["rough"], np.float32), first=np.r_[0, np.cumsum(out["size"])].astype(np.int64), rgb=many("rgb", (3,), np.uint8), odd=many("odd", (), bool), gable=many("gable", (2,), np.int8),
                hip=many("hip", (2,), np.int8), small=np.array(out["small"], np.uint8).reshape(-1, *SMALL, 3))


def roads(i, j, rgb, own, bad, H, near, left, top):
    """Middle colour of the asphalt of carriageways for each photograph.  Only the regions that one can skate in have a ground; the others give none."""
    if not (P.BUILD / "ground_cache" / "part" / f"{i}_{j}.pkl").exists():
        return np.zeros((0, 5), np.float32)
    part = pack_ground.load_part(i, j)
    mask = np.zeros(rgb.shape[:2], np.uint8)
    for g, (surface, _) in zip(part["poly"].get("road", []), part["attr"].get("road", [])):
        for q in shapely.get_parts(shapely.buffer(g, -KERB)) if surface == "asphalt" else ():
            if q.geom_type == "Polygon" and not q.is_empty:
                cv2.fillPoly(mask, [np.round((np.asarray(r.coords)[:, :2] - (left, top)) / (PIXEL, -PIXEL) - 0.5).astype(np.int32) for r in (q.exterior, *q.interiors)], 1)
    y, x = np.nonzero((mask > 0) & (own == 0) & (bad < 0.1) & (rgb.max(2) < WHITE_LINE))
    if not len(y):
        return np.zeros((0, 5), np.float32)
    photo = H["photo"][near][cKDTree(H["centre"][near]).query(np.column_stack([left + (x + 0.5) * PIXEL, top - (y + 0.5) * PIXEL]))[1]]
    return np.array([(p, *np.median(rgb[y, x][photo == p], axis=0), (photo == p).sum()) for p in np.unique(photo)], np.float32)


def houses():
    b, z, s = P.load("buildings.pkl"), np.load(L.OUT), buildings_shape.load()
    if len(z["photo"]) != len(b):
        raise SystemExit("lean.npz was made for another buildings.pkl; run roofs_lean.py again")
    poly = np.array([x["poly"] for x in b], object)
    centre = shapely.centroid(poly)
    return dict(poly=poly, eave=np.array([x["eave"] for x in b]), low=np.array([x["min_h"] for x in b]), core=np.array([x["zone"] == "core" for x in b]), centre=np.column_stack([shapely.get_x(centre), shapely.get_y(centre)]), photo=z["photo"], lean=z["lean"],
                tree=shapely.STRtree(poly), angle=s["angle"], length=s["length"], width=s["width"], faces=Faces(b, s))


def main():
    t = time.time()
    H = houses()
    OUT.mkdir(parents=True, exist_ok=True)
    where = [tuple(x) for x in np.floor(H["centre"] / BLOCK).astype(int).tolist()]
    core = {w for w, inside in zip(where, H["core"]) if inside}
    blocks = sorted({w for w, seen in zip(where, H["photo"] >= 0) if seen}, key=lambda w: (w not in core, w))      # what one can skate through first
    part, parts = map(int, sys.argv[1].split("/")) if len(sys.argv) > 1 else (0, 1)
    if sys.argv[2:] == ["core"]:
        blocks = [w for w in blocks if w in core]
    print(f"{len(blocks)} blocks, ready after {time.time() - t:.0f} s", flush=True)
    for i, j in blocks[part::parts]:
        path = OUT / f"{i}_{j}.npz"
        if not path.exists():
            t1 = time.time()
            r = look(i, j, H)
            np.savez_compressed(path, **r)
            print(f"{i},{j}: {len(r['house'])} houses, {time.time() - t1:.1f} s", flush=True)
    print(f"{time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
