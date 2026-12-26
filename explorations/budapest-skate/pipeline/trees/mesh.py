"""Wood -> what the game stores of a tree: paths for tubes of bark and cards that carry twigs, for two levels of detail.

A card is a square with a cell of a twig picture on it: it starts at a point of the wood (middle of its lower edge) and runs along the
twig.  For every card the light inside the crown is computed once from the density of all cards: how much of the sky it sees (ao) and
from where most light comes (the normal used for shading).
"""
from dataclasses import dataclass

import numpy as np

import grow as G
import twigs as T

LEVELS = 2


@dataclass
class Cards:
    base: np.ndarray                                               # [n, 3] start point
    along: np.ndarray                                              # direction of the twig
    face: np.ndarray                                               # normal of the card
    size: np.ndarray                                               # side in metres
    cell: np.ndarray                                               # 0..2 near twigs, 3 far
    node: np.ndarray                                               # node of the wood it sits on
    normal: np.ndarray = None
    ao: np.ndarray = None

    def centre(self):
        return self.base + self.along * (self.size * 0.55)[:, None]

    def take(self, i):
        return Cards(*[None if v is None else v[i] for v in (self.base, self.along, self.face, self.size, self.cell, self.node, self.normal, self.ao)])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def reach(w):
    """Length of the wood from the trunk to each node, and the main limb it belongs to."""
    n = len(w.pos)
    d, limb, trunk = np.zeros(n), np.zeros(n, int), np.zeros(n, bool)
    trunk[0] = True
    for i in range(1, n):
        p = w.parent[i]
        trunk[i] = trunk[p] and w.main[p] == i
        d[i] = 0 if trunk[i] else d[p] + np.linalg.norm(w.pos[i] - w.pos[p])
        limb[i] = 0 if trunk[i] else (i if trunk[p] else limb[p])
    return d, limb, trunk


def twig_cards(w, crown, rnd, kind, want, size, droop=0.12, thin=0.012, side=0.5):
    """Cards at every tip, and more along thin wood until the wanted number is reached."""
    n = len(w.pos)
    count = np.bincount(w.parent[1:], minlength=n)
    axis = np.zeros((n, 3))
    axis[1:] = unit(w.pos[1:] - w.pos[w.parent[1:]])
    centre = np.array([0, (crown.y0 + crown.y1) / 2, 0])
    tips = np.nonzero(count == 0)[0]
    base, along, node = [w.pos[tips] - axis[tips] * size * 0.25], [axis[tips]], [tips]
    more = max(0, want - len(tips))
    if more:
        ok = np.nonzero((w.radius < thin) & (count > 0) & (w.parent >= 0) & (w.pos[:, 1] > crown.y0 * 0.92))[0]
        pick = rnd.choice(ok, more, replace=len(ok) < more)
        r = unit(np.cross(axis[pick], rnd.normal(size=(more, 3))))
        out = unit((w.pos[pick] - centre) * (1, 0.6, 1))
        d = unit(axis[pick] * 0.75 + r * side + out * 0.35)
        base.append(w.pos[pick])
        along.append(d)
        node.append(pick)
    base, along, node = np.concatenate(base), np.concatenate(along), np.concatenate(node)
    if len(base) > want:
        keep = np.sort(rnd.permutation(len(base))[:want])
        base, along, node = base[keep], along[keep], node[keep]
    m = len(base)
    along = unit(along + rnd.normal(0, 0.16, (m, 3)) - G.UP * droop)
    out = unit((base - centre) * (1, 0.8, 1) + rnd.normal(0, 0.25, (m, 3)))
    face = out + G.UP * 0.55 + rnd.normal(0, 0.55, (m, 3))         # leaves turn to the light: up and outwards
    face = unit(face - along * (face * along).sum(1, keepdims=True))
    s = size * rnd.uniform(0.82, 1.18, m)
    return Cards(base, along, face, s, rnd.integers(0, 3, m), node)


def hanging_cards(w, crown, rnd, want, size, low, spread=0.05):
    """Weeping willow: strands of cards hang from the outer wood, one below the other."""
    n = len(w.pos)
    r = np.hypot(w.pos[:, 0], w.pos[:, 2])
    ok = np.nonzero((w.radius < 0.02) & (w.pos[:, 1] > crown.y0) & (r > 0.25 * crown.h.radius))[0]
    base, along, node = [], [], []
    while sum(map(len, base)) < want:
        i = rnd.choice(ok)
        p, k = w.pos[i] + rnd.normal(0, 0.1, 3), rnd.integers(1, 6)
        d = unit(np.array([w.pos[i, 0], 0, w.pos[i, 2]]) * spread + rnd.normal(0, 0.06, 3) - G.UP)
        q = []
        for j in range(k):
            if p[1] - size < low * rnd.uniform(0.7, 2.0):
                break
            q.append(p.copy())
            p = p + d * size * 0.80
        if q:
            base.append(np.array(q))
            along.append(np.repeat(d[None], len(q), 0))
            node.append(np.full(len(q), i))
    base, along, node = np.concatenate(base)[:want], np.concatenate(along)[:want], np.concatenate(node)[:want]
    m = len(base)
    face = rnd.normal(size=(m, 3)) * (1, 0.15, 1) + unit(base * (1, 0, 1)) * 0.8
    face = unit(face - along * (face * along).sum(1, keepdims=True))
    return Cards(base, along, face, size * rnd.uniform(0.9, 1.15, m), rnd.integers(0, 3, m), node)


# ---- light inside the crown ----
def _sphere(n):
    i = np.arange(n) + 0.5
    y = 1 - 2 * i / n
    a = np.pi * (1 + 5 ** 0.5) * i
    r = np.sqrt(1 - y * y)
    return np.column_stack([r * np.cos(a), y, r * np.sin(a)])


class Light:
    """Density of leaves on a grid; rays from any point tell how much light arrives and from where."""

    def __init__(self, cards, opacity=0.42, cells=30):
        c = cards.centre()
        lo, hi = c.min(0) - 0.6, c.max(0) + 0.6
        self.cell = (hi - lo).max() / cells
        self.lo, self.n = lo, np.ceil((hi - lo) / self.cell).astype(int) + 1
        grid = np.zeros(self.n)
        area = cards.size ** 2 * opacity
        # every card is spread over a few points, so that large cards fill several cells
        b = np.cross(cards.along, cards.face)
        for u in (-0.3, 0, 0.3):
            for v in (0.25, 0.55, 0.85):
                i = ((cards.base + cards.along * (cards.size * v)[:, None] + b * (cards.size * u)[:, None] - lo) / self.cell).astype(int)
                i = np.clip(i, 0, self.n - 1)
                np.add.at(grid, tuple(i.T), area / 9)
        self.grid = grid / self.cell ** 3 * 0.5                    # leaves at random angles hide half their area

    def at(self, p, own=0.8, rays=48):
        """Share of the sky's light (0..1) and mean direction of the light, at points p."""
        d = _sphere(rays)
        weight = np.clip(0.62 + 0.38 * d[:, 1], 0.12, None)        # sky above, a brighter street below than nothing
        weight /= weight.sum()
        step = self.cell * 0.9
        out, direction = np.zeros(len(p)), np.zeros((len(p), 3))
        far = np.linalg.norm(self.n * self.cell)
        for k in range(rays):
            depth = np.zeros(len(p))
            for s in np.arange(own, far, step):
                i = np.floor((p + d[k] * s - self.lo) / self.cell).astype(int)
                ok = ((i >= 0) & (i < self.n)).all(1)
                if not ok.any():
                    break
                depth[ok] += self.grid[tuple(i[ok].T)] * step
            t = np.exp(-depth) * weight[k]
            out += t
            direction += t[:, None] * d[k]
        return out, direction


def shade(cards, w, crown):
    light = Light(cards)
    s = float(cards.size.mean())
    ao, d = light.at(cards.centre(), own=0.35 * s)
    out = unit((cards.centre() - np.array([0, crown.y0 + 0.35 * (crown.y1 - crown.y0), 0])) * (1, 1, 1))
    cards.normal = unit(unit(d) * 0.75 + out * 0.35 + cards.face * np.sign((cards.face * d).sum(1, keepdims=True)) * 0.25)
    cards.ao = ao
    return light


# ---- the light level ----
def far_cards(cards, w, rnd, most, spread=1.0, hanging=False):
    """Joins the cards of small branches into one larger card each."""
    n = len(w.pos)
    load = np.bincount(cards.node, minlength=n)
    for i in range(n - 1, 0, -1):
        load[w.parent[i]] += load[i]
    root = np.full(n, -1)                                          # the branch piece a node belongs to
    for i in range(1, n):
        p = w.parent[i]
        root[i] = root[p] if root[p] >= 0 else (i if load[i] <= most else -1)
    own = np.where(root[cards.node] >= 0, root[cards.node], cards.node)
    ids, inv = np.unique(own, return_inverse=True)
    m = len(ids)
    k = np.bincount(inv, minlength=m)
    mean = lambda v: np.column_stack([np.bincount(inv, v[:, i], m) for i in range(3)]) / k[:, None]
    centre = mean(cards.centre())
    base = w.pos[ids]
    if hanging:
        along = unit(mean(cards.along))
        top = np.full(m, -1e9)
        np.maximum.at(top, inv, cards.base[:, 1])
        low = np.full(m, 1e9)
        np.minimum.at(low, inv, cards.base[:, 1] - cards.size)
        size = np.clip(top - low, 0.8, None) * spread              # a card is as wide as it is long, a strand is not
        base = np.column_stack([centre[:, 0], (top + low + size) / 2, centre[:, 2]])
    else:
        d = centre - base
        along = unit(d + mean(cards.along) * 0.35 * cards.size.mean())
        tip = ((cards.base + cards.along * cards.size[:, None] - base[inv]) * along[inv]).sum(1)
        size = np.zeros(m)
        np.maximum.at(size, inv, tip)
        c = np.cross(cards.along, cards.face)
        wide = np.linalg.norm((cards.centre() - base[inv]) - along[inv] * ((cards.centre() - base[inv]) * along[inv]).sum(1)[:, None], axis=1) * 2 + cards.size * 0.8
        wmax = np.zeros(m)
        np.maximum.at(wmax, inv, wide)
        size = np.maximum(size, 0.75 * wmax) * 1.04 * spread
    face = unit(mean(cards.normal) * 0.9 + rnd.normal(0, 0.45, (m, 3)))
    face = unit(face - along * (face * along).sum(1, keepdims=True))
    out = Cards(base, along, face, size, np.full(m, 3), ids, unit(mean(cards.normal)), np.bincount(inv, cards.ao, m) / k)
    return out, k


# ---- tubes ----
LOOSE = 0.6                                                        # light mesh: farthest that wood may end before a card, as a share of the mean size of its cards; a card covers this gap with its own twigs
LOOSE_HIDDEN = 2.0
LIGHT_BEND = (0.0055, 0.020)                                       # light mesh: bends of thick and of thin branches that are left out, as shares of the height of the tree
LIGHT_THICK = 0.0045                                               # radius of a thick branch, as a share of the height


def simplify(p, r, tol):
    """Douglas-Peucker on a path with radii: keeps bends larger than tol [one per point] and changes of the radius."""
    keep = np.zeros(len(p), bool)
    keep[[0, -1]] = True
    todo = [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        q, d = p[a + 1:b] - p[a], p[b] - p[a]
        l2 = max(d @ d, 1e-12)
        t = np.clip(q @ d / l2, 0, 1)
        e = np.linalg.norm(q - t[:, None] * d, axis=1) + 0.5 * np.abs(r[a + 1:b] - (r[a] + (r[b] - r[a]) * t))
        e /= tol[a + 1:b]
        i = int(e.argmax())
        if e[i] > 1:
            i += a + 1
            keep[i] = True
            todo += [(a, i), (i, b)]
    return np.nonzero(keep)[0]


def sides_for(r, level, height):
    q = r / height
    if level == 0:
        return 12 if q > 0.010 else 8 if q > 0.0050 else 6 if q > 0.0026 else 4 if q > 0.0012 else 3
    return 5 if q > 0.010 else 4 if q > 0.0065 else 3


def to_cards(w, cards):
    """Metres along the wood from each node to the farthest card that it carries; -1 where it carries none."""
    out = np.full(len(w.pos), -1.0)
    out[cards.node] = 0
    step = np.linalg.norm(w.pos - w.pos[np.maximum(w.parent, 0)], axis=1)
    for i in range(len(w.pos) - 1, 0, -1):
        if out[i] >= 0:
            out[w.parent[i]] = max(out[w.parent[i]], out[i] + step[i])
    return out


def light_tubes(w, height, cards, hidden=False):
    """The wood of the light mesh: every bough goes on until its last card is near.  (A smallest radius instead left the twigs of large trees up to 11 m beyond the end of their bough.)
    Triangles are saved on the bends: a thin branch may be straighter than a thick one.  hidden: needles cover the wood all year, so that it may end earlier."""
    fine, coarse = LIGHT_BEND[0] * height, LIGHT_BEND[1] * height
    return tubes(w, 1, height, 0, np.clip(fine * LIGHT_THICK * height / np.maximum(w.radius, 1e-6), fine, coarse), to_cards(w, cards) > (LOOSE_HIDDEN if hidden else LOOSE) * cards.size.mean())


def tubes(w, level, height, r_min, tol, needed=None):
    """List of (node indices, number of sides) for all branches thicker than r_min.  tol: bends smaller than this are left out, metres [one for each node]."""
    tol = np.broadcast_to(tol, len(w.pos))
    out = []
    for c in G.chains(w):
        c = np.array(c)
        r = w.radius[c].copy()
        if len(c) < 2:
            continue
        if c[0] != 0:
            r[0] = r[1]                                            # a branch starts with its own thickness, inside its stem
        ok = r >= r_min
        if needed is not None:
            ok &= needed[c]
        last = len(ok) if ok.all() else int(np.argmin(ok))
        if last < 2:
            continue
        c, r = c[:last], r[:last]
        k = simplify(w.pos[c], r, tol[c])
        out.append((c[k], r[k], sides_for(r[0], level, height)))
    return out


def triangles(paths):
    return sum(2 * s * (len(c) - 1) for c, _, s in paths)


# ---- a clipped hedge: a box full of cards, no wood ----
def hedge(rnd, length, height, width, size, count):
    p, f = [], []
    area = np.array([length * height, length * height, length * width, height * width, height * width])
    side = rnd.choice(5, count, p=area / area.sum())
    u, v = rnd.random(count), rnd.random(count)
    pos, face = np.zeros((count, 3)), np.zeros((count, 3))
    for k, (n, a, b, c) in enumerate((((0, 0, 1), length, height, width / 2), ((0, 0, -1), length, height, width / 2), ((0, 1, 0), length, width, height),
                                      ((1, 0, 0), height, width, length / 2), ((-1, 0, 0), height, width, length / 2))):
        m = side == k
        n = np.array(n, float)
        face[m] = n
        if k < 2:
            pos[m] = np.column_stack([(u[m] - 0.5) * a, v[m] * b, np.full(m.sum(), n[2] * c)])
        elif k == 2:
            pos[m] = np.column_stack([(u[m] - 0.5) * a, np.full(m.sum(), c), (v[m] - 0.5) * b])
        else:
            pos[m] = np.column_stack([np.full(m.sum(), n[0] * c), u[m] * a, (v[m] - 0.5) * b])
    face = unit(face + rnd.normal(0, 0.38, (count, 3)))
    along = unit(np.cross(face, rnd.normal(size=(count, 3))) + G.UP * 0.5)
    along = unit(along - face * (along * face).sum(1, keepdims=True))
    s = size * rnd.uniform(0.85, 1.15, count)
    base = pos - along * (s * 0.55)[:, None] - face * 0.10
    base[:, 1] = np.maximum(base[:, 1], 0.0)
    c = Cards(base, along, face, s, rnd.integers(0, 3, count), np.zeros(count, int))
    c.normal = unit(face)
    c.ao = np.clip(0.35 + 0.65 * (pos[:, 1] / height) ** 0.7, 0, 1) * rnd.uniform(0.75, 1.0, count)
    return c
