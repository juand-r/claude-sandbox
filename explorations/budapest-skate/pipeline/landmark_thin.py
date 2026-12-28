"""Thin parts of the bridges, seen from afar: chains, cables, hangers, handrails, flanges.  The wheel of the Eye and the rope of the chairlift are made of such parts too.

What is thinner than a pixel falls between the points at which the picture is taken: from 400 m on the chains of the Chain Bridge were a row of dots, and its deck was gone.  So the corners of such parts carry
how thick the part is and to which side they move when it has to be thicker, and the vertex shader (web/src/world/models.js) gives every part at least the width of a pixel, but never more than
a certain width that grows with its thickness (THIN there): a handrail does not become a beam.  Lamps are marked too; drawn larger they give the same light in all.

A marked corner has MARK in its material, the direction in which it moves in place of the normal (the pixel shader takes the normal of the face there), and in place of u and v the thickness of the part in
millimetres and how far it moves for each metre by which one side moves, times 1000 (1 in the middle of a face, 1.41 at the edge of a square bar).
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

MODELS = ("arpad_bridge", "chain_bridge", "elisabeth_bridge", "k_bridge", "liberty_bridge", "margaret_bridge", "northern_railway_bridge", "petofi_bridge", "rakoczi_bridge", "southern_railway_bridge",
          "budapest_eye_wheel", "chairlift")
MARK = 64                                                          # models have at most 64 materials
LEVELS = (1, 2)                                                    # level 0 ends at 120 to 220 m, where a pixel is 20 cm wide
THICK = 2.0                                                        # metres: what is thicker is never thinner than a pixel where one can see a bridge
SOLID, LAMP = 0, 3                                                 # kinds of materials (kit.py): glass panes have no thickness
LATTICE, STONE = 12, (1, 2, 9)                                      # patterns: sheets with holes have no thickness, and stone is never thin (towers, piers, cornices)
FURTHEST = 1.8                                                     # a sharp edge would move further than this for each metre
SAME = 0.9999                                                      # cosine: faces with this between their normals are one


def parts(p, f):
    """Welded corners and connected parts, whatever their materials. -> number of the welded corner of each corner, part of each triangle"""
    _, w = np.unique(p, axis=0, return_inverse=True)
    w = w.reshape(-1)
    a = w[f]
    n, c = connected_components(coo_matrix((np.ones(2 * len(a)), (a[:, :2].ravel(), a[:, 1:].ravel())), shape=(w.max() + 1,) * 2), directed=False)
    return w, c[a[:, 0]]


def depths(t, normal):
    """For the triangles [m, 3, 3] of one part: metres from the middle of each into the part until its other side; infinite for open sheets"""
    o, d = t.mean(1), -normal
    a, e, g = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    h = np.cross(d[:, None], g[None])
    det = (e[None] * h).sum(2)
    with np.errstate(divide="ignore", invalid="ignore"):           # parallel faces: no hit
        s = o[:, None] - a[None]
        u = (s * h).sum(2) / det
        q = np.cross(s, e[None])
        v = (d[:, None] * q).sum(2) / det
        far = (g[None] * q).sum(2) / det
        hit = (np.abs(det) > 1e-9) & (u > -1e-4) & (v > -1e-4) & (u + v < 1.0002) & (far > 1e-3)
    return np.where(hit, far, np.inf).min(1)


def moves(normals):
    """Direction in which the corner between these faces moves when each of them moves by 1 along its normal: [k, 3] -> [3]"""
    own = []
    for n in normals:
        if all(n @ x < SAME for x in own):
            own.append(n)
    g = np.linalg.lstsq(np.array(own), np.ones(len(own)), rcond=None)[0]
    far = np.linalg.norm(g)
    return g * min(1.0, FURTHEST / far) if far > 1e-6 else own[0]


def octahedral(n):
    """Unit vectors -> two signed bytes, as kit.py writes normals"""
    n = n / np.abs(n).sum(1, keepdims=True)
    x, z = n[:, 0], n[:, 2]
    low = n[:, 1] < 0
    x, z = np.where(low, (1 - np.abs(z)) * np.where(x >= 0, 1, -1), x), np.where(low, (1 - np.abs(x)) * np.where(z >= 0, 1, -1), z)
    return np.round(np.column_stack([x, z]) * 127).astype(np.int8)


def marked(v, i, unit, palette):
    """Corners [n, 8] and triangles of one level -> the corners with their marks, number of them, and the share of the surface that is marked"""
    v, f = v.reshape(-1, 8).copy(), i.reshape(-1, 3).astype(int)
    byte = v[:, 6:].copy().view(np.uint8).reshape(-1, 4)
    material = byte[:, 0].astype(int)
    solid = np.array([p["pattern"] not in (LATTICE, *STONE) and p["kind"] in (SOLID, LAMP) for p in palette])
    f = f[solid[material[f[:, 0]]]]
    if not len(f):
        return v, 0
    p = v[:, :3].astype(float) * unit
    w, part = parts(v[:, :3], f)
    t = p[f]
    normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    area = np.linalg.norm(normal, axis=1)
    f, part, t, normal = f[area > 1e-9], part[area > 1e-9], t[area > 1e-9], normal[area > 1e-9] / area[area > 1e-9][:, None]
    order = np.argsort(part, kind="stable")
    f, part, t, normal = f[order], part[order], t[order], normal[order]
    deep = np.concatenate([depths(t[a:b], normal[a:b]) for a, b in zip(*(lambda c: (c, np.r_[c[1:], len(part)]))(np.flatnonzero(np.r_[True, part[1:] != part[:-1]])))])
    thick = np.full(w.max() + 1, np.inf)
    np.minimum.at(thick, w[f].ravel(), np.repeat(deep, 3))
    on = np.isin(np.arange(len(v)), f) & (thick[w] < THICK)
    of = [[] for _ in range(len(thick))]
    for k, corners in enumerate(w[f]):
        for c in corners:
            of[c].append(k)
    go = {c: moves(normal[of[c]]) for c in np.unique(w[on])}
    g = np.array([go[c] for c in w[on]]).reshape(-1, 3)
    far = np.linalg.norm(g, axis=1)
    byte[on, 0] += MARK
    v[:, 6:] = byte.reshape(-1).view(v.dtype).reshape(-1, 2)
    v[on, 3] = octahedral(g / far[:, None]).reshape(-1).view(np.int16)
    v[on, 4], v[on, 5] = np.round(thick[w[on]] * 1000), np.round(far * 1000)
    return v, int(on.sum())
