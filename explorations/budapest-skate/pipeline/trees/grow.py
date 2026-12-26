"""Grows the wood of a tree: trunk and main limbs by the habit of the species, everything finer by competition for free space.

The second step is "space colonization" (Runions, Lane, Prusinkiewicz 2007): points are strewn in the crown, in clumps, because a real
crown consists of separate masses of leaves with gaps between them; every point pulls the nearest branch towards itself and dies when a
branch has reached it.  Radii follow the rule of Leonardo: the cross-sections of the branches add up to that of their stem.

Model space: y up, the foot of the trunk at the origin, metres.
"""
from dataclasses import dataclass, field

import numpy as np

UP = np.array([0.0, 1.0, 0.0])


@dataclass
class Habit:
    height: float                                                  # metres
    radius: float                                                  # of the crown
    base: float                                                    # height of the lowest leaves, share of the height
    shape: tuple = (0.55, 0.45)                                    # crown outline t^a (1 - t)^b over the height of the crown
    trunk: float = 0.0135                                          # radius of the trunk at breast height, share of the height
    leader: float = 0.45                                           # how far up the crown the trunk can be followed, 0..1
    limbs: int = 5                                                 # main limbs
    limb_from: float = 0.8                                         # lowest limb, share of the height of the crown base
    limb_angle: float = 0.75                                       # from the vertical, radians, lowest limbs
    limb_angle_top: float = 0.45
    limb_length: float = 0.72                                      # share of the way to the outline
    limb_bend: float = 0.35                                        # turning up (+) or down (-) along the limb, radians
    forks: int = 2                                                 # a limb divides into this many
    lumps: int = 34                                                # masses of leaves
    lump_size: float = 0.26                                        # their radius, share of the crown radius
    hollow: float = 0.45                                           # inner part of the crown without points, share of the radius
    rounds: tuple = ((500, 0.075), (1800, 0.045), (5200, 0.030))   # points and length of a new piece (share of the crown radius)
    narrow: float = 0.9                                            # how much side branches prefer a small angle with their stem
    inertia: float = 0.55                                          # branches like to go on straight
    tropism: float = 0.05                                          # up (+), down (-)
    wobble: float = 0.10
    tip: float = 0.0050                                            # radius of the finest wood that has geometry, metres
    lean: float = 0.03
    rough: float = 0.14                                            # irregular outline
    masses: int = 0                                                # leaves stand in this many big masses at the ends of the boughs, with room between them; 0: they fill the outline evenly (conifers, clipped crowns)
    mass_size: float = 0.40                                        # radius of a mass, share of the crown radius
    uneven: float = 0.0                                            # how much the boughs differ in length and stand in unequal steps around the trunk, 0..1
    stems: int = 1


@dataclass
class Wood:
    pos: np.ndarray
    parent: np.ndarray
    radius: np.ndarray = None
    child: list = field(default_factory=list)


def outline(h, t):
    """Radius of the crown (share of its largest radius) at the relative height t in the crown."""
    a, b = h.shape
    t = np.clip(t, 0, 1)
    peak = a / (a + b)
    return (t / peak) ** a * ((1 - t) / (1 - peak)) ** b if a > 0 else ((1 - t)) ** b


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Crown:
    """The space the tree may fill: outline by height with an irregular rim."""

    def __init__(self, h, rnd):
        self.h, self.y0, self.y1 = h, h.base * h.height, h.height
        self.k = rnd.normal(size=(6, 3)) * np.array([1.6, 1.0, 1.6])
        self.p = rnd.uniform(0, 6.28, 6)

    def limit(self, d_xz, y):
        """Largest distance from the axis in a horizontal direction at a height."""
        t = (y - self.y0) / (self.y1 - self.y0)
        q = np.column_stack([d_xz[:, 0], t * 2.5, d_xz[:, 1]])
        n = np.sin(q @ self.k.T + self.p).mean(1) * 2.2
        return outline(self.h, t) * self.h.radius * (1 + self.h.rough * n)

    def inside(self, p, axis):
        d = p[:, [0, 2]] - axis(p[:, 1])
        r = np.hypot(d[:, 0], d[:, 1])
        lim = self.limit(d / np.maximum(r, 1e-6)[:, None], p[:, 1])
        return np.where((p[:, 1] > self.y0) & (p[:, 1] < self.y1), r / np.maximum(lim, 1e-6), 9.0)


def _limb(rnd, start, angle, turn, length, bend, wobble, step):
    """Points of a limb: angle from the vertical, azimuth, bending towards the vertical along its length."""
    n = max(3, int(round(length / step)))
    p, out, a, t = np.array(start, float), [], angle, turn
    for i in range(n):
        a -= bend / n * (0.4 + 1.2 * i / n)
        a += rnd.normal(0, wobble) * 0.55
        t += rnd.normal(0, wobble) * 0.55
        p = p + step * np.array([np.sin(a) * np.cos(t), np.cos(a), np.sin(a) * np.sin(t)])
        out.append(p)
    return out, a, t


LONGEST = 0.85                                                     # a limb goes this share of the way to the outline at most: its leaves reach further
LOW = 0.10                                                         # boughs hang this far below the crown base, share of the height of the crown


def _lumps_even(h, rnd, crown, axis):
    """Middles of the clumps of leaves near the rim of the crown, spread evenly: a closed crown."""
    lumps = []
    for _ in range(4000):
        if len(lumps) >= h.lumps:
            break
        y = rnd.uniform(crown.y0, crown.y1)
        b = rnd.uniform(0, 6.28)
        u = np.array([[np.cos(b), np.sin(b)]])
        lim = crown.limit(u, np.array([y]))[0]
        r = lim * rnd.uniform(0.62, 0.93)
        if rnd.random() * h.radius > lim + 0.15 * h.radius:
            continue
        c = axis(np.array([y]))[0] + u[0] * r
        c = np.array([c[0], y, c[1]])
        gap = 1.25 * h.lump_size * h.radius
        if all(np.linalg.norm(c - q) > gap for q in lumps) or rnd.random() < 0.02:
            lumps.append(c)
    return np.array(lumps)


def _lumps_in_masses(h, rnd, crown, axis, ends, tops):
    """Clumps joined into big masses, around the ends of the boughs and of the trunk and at places on the rim: far enough from each other that one sees the sky and the wood between them."""
    size = h.mass_size * h.radius
    y = rnd.uniform(crown.y0 + 0.3 * size, crown.y1 - 0.6 * size, 60)
    b = rnd.uniform(0, 6.28, 60)
    u = np.column_stack([np.cos(b), np.sin(b)])
    rim = axis(y) + u * (crown.limit(u, y) * rnd.uniform(0.55, 0.85, 60))[:, None]
    places = np.concatenate([ends, np.column_stack([rim[:, 0], y, rim[:, 1]])])
    liked = np.where(np.arange(len(places)) < len(ends), 1.35, 1.0)                      # where a bough ends there are leaves
    spots = [t - UP * 0.35 * size for t in tops]
    while len(spots) < h.masses:                                   # the next one stands where the most room is
        d = np.min([np.linalg.norm((places - q) * (1, 1.15, 1), axis=1) for q in spots], axis=0)
        spots.append(places[int(np.argmax(d * liked * rnd.uniform(0.75, 1.25, len(places))))])
    lumps, each = [], max(2, round(h.lumps / len(spots)))
    for c in spots:
        s = size * rnd.uniform(0.65, 1.30)
        c = np.array([c[0], min(c[1], crown.y1 - 0.85 * s), c[2]])
        mine = [c]
        for _ in range(200):
            if len(mine) >= each:
                break
            q = c + _unit(rnd.normal(size=3)) * s * rnd.uniform(0.45, 0.85) * np.array([1.15, 0.75, 1.15])
            if all(np.linalg.norm(q - p) > 0.9 * h.lump_size * h.radius for p in mine) or rnd.random() < 0.05:
                mine.append(q)
        lumps += mine
    return np.array(lumps)


def grow(h, seed):
    rnd = np.random.default_rng(seed)
    crown = Crown(h, rnd)
    step = h.rounds[0][1] * h.radius
    pos, parent = [np.zeros(3)], [-1]

    def chain(points, start):
        k = start
        for p in points:
            pos.append(p)
            parent.append(k)
            k = len(pos) - 1
        return k

    # trunk, with a slight lean and an S curve; several stems for shrubs
    tops = []
    a0 = rnd.uniform(0, 6.28)
    lean = rnd.normal(0, h.lean, 2)
    s_amp, s_ph = rnd.normal(0, 0.012, 2) * h.height, rnd.uniform(0, 6.28, 2)
    y_top = h.height * (h.base + (1 - h.base) * h.leader)

    def axis(y):
        q = np.maximum(np.asarray(y)[..., None], 0) / h.height
        return lean * h.height * q ** 1.3 + s_amp * (np.sin(q * 5 + s_ph) - np.sin(s_ph)) * np.minimum(q * 3, 1)

    trunk_id = []
    for s in range(h.stems):
        n = max(3, int(np.ceil(y_top / step)))
        ys = np.linspace(0, y_top, n + 1)[1:]
        off = np.zeros(2)
        if h.stems > 1:
            b = 2 * np.pi * s / h.stems + a0
            off = np.array([np.cos(b), np.sin(b)])
        xz = axis(ys) + off * (ys[:, None] / h.height) ** 0.8 * h.radius * (0.55 if h.stems > 1 else 0)
        first = len(pos)
        chain(np.column_stack([xz[:, 0], ys, xz[:, 1]]), 0)
        trunk_id.append(list(range(first, len(pos))))
    # main limbs
    golden = 2.399963
    ends = []                                                      # tips of the limbs: here the masses of leaves stand
    heavy = rnd.uniform(0, 6.28)                                   # the side that got more light
    for i in range(h.limbs):
        ids = trunk_id[i % h.stems]
        f = i / max(h.limbs - 1, 1)
        y_lo, y_hi = h.limb_from * h.base * h.height, y_top
        y = y_lo + (y_hi - y_lo) * f ** (0.9 if h.leader > 0.7 else 1.3)
        k = ids[int(np.argmin([abs(pos[j][1] - y) for j in ids]))]
        ang = h.limb_angle + (h.limb_angle_top - h.limb_angle) * f + rnd.normal(0, 0.08)
        turn = a0 + golden * i + rnd.normal(0, 0.25 + 0.25 * h.uneven)
        # how far the outline is in this direction
        d = np.array([np.sin(ang - h.limb_bend * 0.5) * np.cos(turn), np.cos(ang - h.limb_bend * 0.5), np.sin(ang - h.limb_bend * 0.5) * np.sin(turn)])
        far = np.linspace(0.05, 2.2, 60)[:, None] * h.radius
        ins = crown.inside(pos[k] + d * far, axis)
        reach = far[ins < 1.0].max() if (ins < 1.0).any() else h.radius * 0.5
        share = rnd.uniform(0.85 - 0.30 * h.uneven, 1.12 + 0.13 * h.uneven) * (1 + 0.18 * h.uneven * np.cos(turn - heavy))
        length = max(reach * min(h.limb_length * share, LONGEST), step * 3)
        pts, a, t = _limb(rnd, pos[k], ang, turn, length * (0.55 if h.forks > 1 else 1), h.limb_bend * 0.6, h.wobble, step)
        end = chain(pts, k)
        if h.forks > 1:
            for q in range(h.forks):
                e = (q - (h.forks - 1) / 2) * rnd.uniform(0.75, 1.05)
                lift = rnd.normal(0, 0.18)
                more, _, _ = _limb(rnd, pos[end], a + lift + 0.10, t + e, length * 0.45 * rnd.uniform(0.8, 1.15), h.limb_bend * 0.5, h.wobble, step)
                ends.append(pos[chain(more, end)])
        else:
            ends.append(pos[end])
    pos, parent = np.array(pos), np.array(parent)
    lumps = _lumps_in_masses(h, rnd, crown, axis, np.array(ends), pos[[t[-1] for t in trunk_id]]) if h.masses else _lumps_even(h, rnd, crown, axis)
    size = h.lump_size * h.radius * rnd.uniform(0.75, 1.25, len(lumps))
    even = 0.0 if h.masses else 0.14                               # points strewn anywhere in the crown: they would fill the room between the masses
    for count, piece in h.rounds:
        pts, m = [], count
        while sum(map(len, pts)) < count:
            i = rnd.integers(len(lumps), size=m)
            q = rnd.normal(size=(m, 3))
            q = lumps[i] + _unit(q) * (rnd.random(m) ** (1 / 2.2) * size[i])[:, None] * np.array([1.12, 0.80, 1.12])
            e = np.column_stack([rnd.uniform(-1.15, 1.15, m) * h.radius, rnd.uniform(crown.y0, crown.y1, m), rnd.uniform(-1.15, 1.15, m) * h.radius])
            e[:, [0, 2]] += axis(e[:, 1])
            q = np.where((rnd.random(m) >= even)[:, None], q, e)
            s = crown.inside(q, axis)
            if h.masses:
                keep = (q[:, 1] < crown.y1) & (q[:, 1] > crown.y0 - LOW * (crown.y1 - crown.y0))
            else:
                keep = (s < 1.02) & ((s > h.hollow) | (rnd.random(m) < 0.25) | (q[:, 1] > crown.y1 - 0.25 * h.radius))
            pts.append(q[keep])
        pos, parent = _colonize(h, rnd, pos, parent, np.concatenate(pts)[:count], piece * h.radius)
    w = Wood(pos, parent)
    _thin(w, h)
    _radii(w, h)
    _relax(w)
    return w, crown, axis


def _colonize(h, rnd, pos, parent, pts, step):
    kill, reach = 1.6 * step, 12.0 * step
    n = len(pos)
    cap = n + 40000
    P, Q, D = np.zeros((cap, 3)), np.full(cap, -1), np.zeros((cap, 3))
    P[:n], Q[:n] = pos, parent
    D[1:n] = _unit(P[1:n] - P[Q[1:n]])
    D[0] = UP
    near, dist, true = np.zeros(len(pts), int), np.full(len(pts), 1e9), np.full(len(pts), 1e9)
    alive = np.ones(len(pts), bool)
    fresh = (0, n)
    dead_end = np.zeros(cap, np.int16)
    for _ in range(420):
        a, b = fresh
        idx = np.nonzero(alive)[0]
        if len(idx) == 0 or a == b:
            break
        for s in range(a, b, 256):                                 # nearest wood for each point, only against new pieces
            e = min(b, s + 256)
            v = pts[idx, None] - P[None, s:e]
            d = np.sqrt((v * v).sum(2))
            cos = (v * D[None, s:e]).sum(2) / np.maximum(d, 1e-9)
            far = d * (1 + h.narrow * (1 - cos))                   # wood that already points this way is preferred
            j = far.argmin(1)
            m = far[np.arange(len(idx)), j]
            true[idx] = np.minimum(true[idx], d.min(1))
            better = m < dist[idx]
            near[idx[better]], dist[idx[better]] = s + j[better], m[better]
        alive[idx] = true[idx] > kill
        idx = np.nonzero(alive & (dist < reach))[0]
        if len(idx) == 0:
            reach *= 1.3
            idx = np.nonzero(alive & (dist < reach))[0]
            if len(idx) == 0:
                break
        pull = np.zeros((b, 3))
        np.add.at(pull, near[idx], _unit(pts[idx] - P[near[idx]]))
        tips = np.unique(near[idx])
        tips = tips[dead_end[tips] < 3]
        if len(tips) == 0:
            break
        d = _unit(pull[tips])
        d = _unit(d * (1 - h.inertia) + D[tips] * h.inertia + UP * h.tropism + rnd.normal(0, h.wobble, (len(tips), 3)))
        new = P[tips] + d * step
        # a piece that lies on another child of the same wood would only double it
        m = len(tips)
        P[b:b + m], Q[b:b + m], D[b:b + m] = new, tips, d
        dead_end[tips] += 1
        fresh = (b, b + m)
        n = b + m
        if n > cap - 4000:
            break
    return P[:n].copy(), Q[:n].copy()


def _children(w):
    n = len(w.pos)
    count = np.bincount(w.parent[1:], minlength=n)
    return count


def _thin(w, h):
    """Take away wood that ends after one short piece beside a longer branch."""
    for _ in range(2):
        n = len(w.pos)
        count = _children(w)
        length = np.zeros(n, int)                                  # pieces from here to the farthest tip
        for i in range(n - 1, 0, -1):
            length[w.parent[i]] = max(length[w.parent[i]], length[i] + 1)
        drop = np.zeros(n, bool)
        for i in range(1, n):
            if drop[w.parent[i]]:
                drop[i] = True
            elif count[i] == 0 and count[w.parent[i]] > 1 and length[w.parent[i]] > 1:
                drop[i] = True
        keep = np.nonzero(~drop)[0]
        back = np.full(n, -1)
        back[keep] = np.arange(len(keep))
        w.pos, w.parent = w.pos[keep], np.where(w.parent[keep] >= 0, back[w.parent[keep]], -1)


def _radii(w, h):
    n = len(w.pos)
    tips = _children(w) == 0
    want = h.trunk * h.height                                      # at breast height
    lo, hi = 1.5, 5.0
    for _ in range(40):                                            # the exponent that gives the trunk its true radius
        e = 0.5 * (lo + hi)
        s = np.where(tips, h.tip ** e, 0.0)
        for i in range(n - 1, 0, -1):
            s[w.parent[i]] += s[i]
        r = s ** (1 / e)
        if r[1] > want:
            lo = e
        else:
            hi = e
    # along a branch without side branches the wood still gets a little thinner
    w.radius = np.maximum(r, h.tip)
    w.exponent = e


def _relax(w, rounds=3):
    """Smooth the zigzag that the points leave behind, but not the tips and the foot."""
    n = len(w.pos)
    count = _children(w)
    main = np.full(n, -1)                                          # the thickest child goes on as the same branch
    for i in range(1, n):
        p = w.parent[i]
        if main[p] < 0 or w.radius[i] > w.radius[main[p]]:
            main[p] = i
    w.main = main
    for _ in range(rounds):
        i = np.nonzero((main >= 0) & (w.parent >= 0))[0]
        mid = 0.5 * (w.pos[w.parent[i]] + w.pos[main[i]])
        q = w.pos.copy()
        q[i] = 0.5 * w.pos[i] + 0.5 * mid
        w.pos = q


def chains(w):
    """Branches as lists of nodes, from the joint with their stem to the tip, thickest first."""
    n = len(w.pos)
    starts = [0] + [i for i in range(1, n) if w.main[w.parent[i]] != i]
    out = []
    for s in starts:
        c = [s] if s == 0 else [w.parent[s], s]
        k = s
        while w.main[k] >= 0:
            k = w.main[k]
            c.append(k)
        out.append(c)
    out.sort(key=lambda c: -w.radius[c[1] if len(c) > 1 else c[0]])
    return out
