"""Stage 2: what stands on the roofs and hangs on the back walls (chimney stacks, walkways of the sweep, roof windows, dormers, aerials, vents, lift houses, railings, air conditioners), for world/props.js.

Array "pa" in the format of "pp" (pack_props.py): 8 words of 16 bits for each copy; "attic" in the header: [first, count] for each of the 16 tiles.  Kinds: the ones called roof_ in
prop_kinds.py, models in props/attic.py.  Nobody has mapped these things: which house has how many of them is a guess from its style, age, roof and size (WANTS), and the places come from the
real surfaces of the roofs (BUILD/roofs.pkl).  All chance hangs on the id of the building, so two runs give the same.

    python pack_attic.py [k/n]          after pack_props.py's inputs: buildings.pkl, walls.pkl, roofs.pkl, terrain.npz, pack/sky

Always run it together with pack_buildings.py: both take the height of a house from the terrain and from the foundations in web/data/landmarks/*.json, and when one of these has changed
between the two runs, chimneys hang in the air.  tests/attic_test.py finds that.
"""
import collections
import math
import sys
import zlib

import numpy as np
import shapely

import facade_table
import packlib as P
import prop_kinds as K
from pack_buildings import ground_level, replaced

SLOPE, FLAT = 0, 2                                                 # kinds of faces in roofs.pkl
YARD, FIRE, OPEN = 1, 2, 3                                         # kinds of walls in walls.pkl
GALLERIES = 2                                                      # bit of the field "flags" of a house: galleries in the courtyard

# half the length, half the depth, how far the roof may lie below the origin at the corners (the part of the model below the roof), all in metres
SIZE = {"roof_stack_2": (0.55, 0.33, 0.75), "roof_stack_4": (0.93, 0.34, 0.75), "roof_stack_6": (1.35, 0.36, 0.75), "roof_brick_4": (0.93, 0.38, 0.75), "roof_brick_6": (1.5, 0.38, 0.75), "roof_cross": (1.25, 0.32, 1.6),
        "roof_tall_1": (0.35, 0.33, 0.75), "roof_tall_2": (0.63, 0.35, 0.75), "roof_tall_4": (1.03, 0.37, 0.75), "roof_flues": (1.1, 0.37, 0.75), "roof_tower": (0.9, 0.36, 0.75), "roof_rail": (1.5, 0.1, 0.05), "roof_baroque": (0.5, 0.4, 0.75),
        "roof_chimney": (0.36, 0.30, 0.75), "roof_flue": (0.15, 0.15, 0.3), "roof_vent": (0.1, 0.1, 0.15), "roof_window": (0.6, 0.85, 0.0), "roof_hatch": (0.45, 0.5, 0.0), "roof_ladder": (0.25, 1.5, 0.0), "roof_aerial": (0.1, 0.1, 0.3),
        "roof_dish": (0.2, 0.2, 0.3), "roof_vent_block": (0.92, 0.6, 0.15), "roof_fan": (0.45, 0.45, 0.1), "roof_lift_house": (1.7, 2.4, 0.25), "roof_chiller": (1.3, 0.6, 0.1), "roof_antennas": (0.9, 0.9, 0.1), "roof_walkway": (1.5, 0.3, 0.3)}

HEIGHT = {"roof_stack_2": 1.75, "roof_stack_4": 1.95, "roof_stack_6": 1.85, "roof_brick_4": 2.05, "roof_brick_6": 1.5, "roof_chimney": 1.35, "roof_tall_1": 3.2, "roof_tall_2": 3.05, "roof_tall_4": 2.9, "roof_flues": 3.4, "roof_tower": 7.3, "roof_baroque": 1.95}
CLEAR = 0.65                                                       # metres that a flue ends above the ridge of its slope at least (the rule asks for 0.8 to 1; the pipes on the slab do the rest)

# Square metres of the outline for one thing of each sort; 0 = none.  stack: chimneys; walk: share of the houses with a walkway; loft: share with roof windows; dormer: share with dormers;
# lift: a lift house for so many square metres, from five storeys on; rail: share of the flat roofs with a railing along the edge; mast: share of the flat roofs from six storeys on with masts of telephone networks
WANTS = {
    "eclectic": dict(stack=72, vent=110, flue=380, aerial=420, dish=330, walk=0.62, loft=0.24, dormer=0.12, hatch=350, lift=900, ac=0.045),
    "secession": dict(stack=78, vent=110, flue=380, aerial=420, dish=330, walk=0.62, loft=0.22, dormer=0.14, hatch=350, lift=900, ac=0.040),
    "baroque": dict(stack=80, vent=150, flue=500, aerial=600, dish=500, walk=0.35, loft=0.28, dormer=0.22, hatch=300, lift=0, ac=0.012),
    "palace": dict(stack=130, vent=200, flue=700, aerial=1500, dish=1200, walk=0.5, loft=0.08, dormer=0.15, hatch=400, lift=0, ac=0.008),
    "modern30": dict(stack=92, vent=110, flue=350, aerial=380, dish=300, walk=0.5, loft=0.15, dormer=0.04, hatch=300, lift=500, rail=0.45, mast=0.07, ac=0.050),
    "socreal": dict(stack=105, vent=120, flue=400, aerial=400, dish=320, walk=0.5, loft=0.12, dormer=0.05, hatch=300, lift=500, rail=0.35, mast=0.10, ac=0.050),
    "slab60": dict(stack=0, block=150, vent=130, flue=500, aerial=450, dish=260, walk=0.0, loft=0.10, dormer=0.0, hatch=400, lift=420, fan=450, rail=0.25, mast=0.08, ac=0.045),
    "panel": dict(stack=0, block=110, vent=140, aerial=500, dish=300, walk=0.0, loft=0.0, dormer=0.0, hatch=500, lift=330, fan=400, mast=0.16, ac=0.050),
    "new_res": dict(stack=0, flue=130, vent=110, dish=500, walk=0.0, loft=0.55, dormer=0.12, lift=520, fan=260, chiller=600, rail=0.45, mast=0.05, ac=0.035),
    "new_office": dict(stack=0, flue=700, vent=250, fan=230, chiller=190, lift=900, rail=0.35, walk=0.0, loft=0.1, dormer=0.0, mast=0.12, ac=0.0),
    "box": dict(stack=0, vent=350, fan=330, chiller=650, lift=0, walk=0.0, loft=0.0, dormer=0.0, ac=0.004),
    "industrial_shed": dict(stack=0, vent=600, fan=420, flue=1500, walk=0.0, loft=0.0, dormer=0.0, ac=0.004),
    "industrial_brick": dict(stack=330, vent=350, fan=600, flue=700, walk=0.1, loft=0.0, dormer=0.0, hatch=500, ac=0.006),
    "villa": dict(stack=130, vent=130, flue=600, aerial=500, dish=280, walk=0.06, loft=0.38, dormer=0.12, hatch=400, ac=0.012),
    "house": dict(stack=115, vent=150, flue=900, aerial=420, dish=230, walk=0.03, loft=0.27, dormer=0.03, hatch=500, ac=0.008),
}
SMALL = {"villa", "house"}                                         # family houses: chimneys of their own kind
# kinds of the stacks and how often each stands on a house whose stacks were once rendered, and on one with raw bricks; only those come into question that are high enough and find room
RENDERED = {"roof_stack_2": 3, "roof_stack_4": 4, "roof_brick_4": 1.5, "roof_stack_6": 1, "roof_flues": 0.45, "roof_tall_1": 0.8, "roof_tall_2": 1.6, "roof_tall_4": 0.8}
BRICK = {"roof_stack_2": 0.7, "roof_brick_4": 4, "roof_stack_6": 2, "roof_brick_6": 2, "roof_flues": 0.6, "roof_tall_1": 1, "roof_tall_2": 0.4, "roof_tall_4": 1.6}
BAROQUE = {"roof_baroque": 5, "roof_stack_2": 2, "roof_brick_4": 1.5, "roof_tall_1": 1, "roof_tall_2": 2}
WITH_RENDER = {"roof_stack_2", "roof_stack_4", "roof_tall_2"}
OLD = {"eclectic", "secession", "baroque", "modern30", "socreal"}
RENDER_TINTS, BRICK_TINTS = ("none", "none", "stack_light", "stack_warm", "stack_grey", "stack_dark"), ("none", "none", "stack_red", "stack_grey", "stack_yellow", "stack_dark")
WALL_TINTS = ("none", "stack_light", "stack_light", "stack_warm", "stack_grey")
LEAST = 30.0                                                       # m2, smaller outlines are garages and sheds
SKY = 250                                                          # share of the sky that a roof sees, of 255
TURNS = 512                                                        # directions that are told apart: round numbers pack better
RAIL = 3.0                                                         # m, length of a piece of the railing
WALK = 3.0                                                         # m, length of a piece of the walkway


class Roof:
    """The faces of one roof that look up, for questions about heights and slopes.  Heights above the ground of the building."""

    def __init__(self, m, poly):
        v, f = m["v"].astype(float), m["f"].astype(int)
        self.origin = v[:, :2].mean(0)                              # numbers near zero keep the planes exact
        v = v - [*self.origin, 0]
        p = v[f]
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        ln = np.linalg.norm(n, axis=1)
        up = (ln > 1e-4) & (n[:, 2] > 0.05 * ln) & np.isin(m["kind"], (SLOPE, FLAT))
        self.p, self.kind, n = p[up], m["kind"][up], n[up]
        self.grad = -n[:, :2] / n[:, 2:]                           # height = grad . (x, y) + c;  points uphill
        self.c = self.p[:, 0, 2] - (self.p[:, 0, :2] * self.grad).sum(1)
        self.area = n[:, 2] / 2                                     # seen from above
        a, b, c = self.p[:, 0, :2], self.p[:, 1, :2], self.p[:, 2, :2]
        d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        self.a, self.m = a, np.stack([np.stack([c[:, 1] - a[:, 1], a[:, 0] - c[:, 0]], 1), np.stack([a[:, 1] - b[:, 1], b[:, 0] - a[:, 0]], 1)], 1) / d[:, None, None]
        self.rim = shapely.boundary(shapely.affinity.translate(poly, *-self.origin))

    def at(self, q):
        """q [n, 2] -> height, number of the face; NaN and -1 beside the roof"""
        r = q[:, None] - self.a[None]
        s, t = (r * self.m[None, :, 0]).sum(2), (r * self.m[None, :, 1]).sum(2)
        inside = (s > -1e-6) & (t > -1e-6) & (s + t < 1 + 1e-6)
        h = np.where(inside, (q[:, None] * self.grad[None]).sum(2) + self.c[None], -np.inf)
        k = h.argmax(1)
        h = h[np.arange(len(q)), k]
        return np.where(np.isfinite(h), h, np.nan), np.where(np.isfinite(h), k, -1)

    def above(self, q):
        """How far the roof rises uphill from this place, metres."""
        h, k = self.at(q[None])
        g = self.grad[k[0]]
        n = np.linalg.norm(g)
        if k[0] < 0 or n < 0.05:
            return 0.0
        up, _ = self.at(q + np.arange(0.5, 9.1, 0.5)[:, None] * g / n)
        return max(float(np.nanmax(np.append(up, h))) - float(h[0]), 0.0)

    def edge(self, q):
        """Metres from the outline."""
        return shapely.distance(shapely.points(q), self.rim)

    def ridges(self):
        """Level lines from which the roof falls away to both sides: [(a, b, height at a, height at b)], those in one line joined."""
        slope = np.flatnonzero(self.kind == SLOPE)
        if not len(slope):
            return []
        p = self.p[slope]
        key = np.round(p * 50).astype(np.int64)
        _, ids = np.unique(key.reshape(-1, 3), axis=0, return_inverse=True)
        ids = ids.reshape(-1, 3)
        seen = collections.defaultdict(list)
        for t in range(len(slope)):
            for i in range(3):
                a, b = ids[t, i], ids[t, (i + 1) % 3]
                seen[min(a, b), max(a, b)].append((t, i))
        low, high = p[:, :, 2].min(), p[:, :, 2].max()
        out = []
        for faces in seen.values():
            if len(faces) != 2:
                continue
            (t, i), (u, j) = faces
            a, b = p[t, i], p[t, (i + 1) % 3]
            d = b - a
            length = math.hypot(d[0], d[1])
            if length < 0.3 or abs(d[2]) > 0.13 * length or (a[2] + b[2]) / 2 < low + 0.5 * (high - low):
                continue
            left = np.array([-d[1], d[0]]) / length                # the face t lies to the left of a -> b, u to the right
            if self.grad[slope[t]] @ left < -0.12 and self.grad[slope[u]] @ -left < -0.12:
                out.append((a, b))
        joined = True
        while joined and len(out) > 1:                             # join what goes straight on
            joined = False
            for i in range(len(out)):
                for j in range(i + 1, len(out)):
                    for x, y in ((out[i], out[j]), (out[i], out[j][::-1]), (out[i][::-1], out[j]), (out[i][::-1], out[j][::-1])):
                        if np.abs(x[1] - y[0]).max() < 0.03:
                            u, w = x[1][:2] - x[0][:2], y[1][:2] - y[0][:2]
                            if u @ w > 0.995 * np.linalg.norm(u) * np.linalg.norm(w):
                                out[i] = (x[0], y[1])
                                del out[j]
                                joined = True
                                break
                    if joined:
                        break
                if joined:
                    break
        return sorted(out, key=lambda r: -np.linalg.norm(r[1] - r[0]))

    def facets(self, least=12.0):
        """Large even slopes: [(faces, way down as a unit vector, tangent of the slope, lowest and highest place on it measured upwards, the same along it)]"""
        s = np.flatnonzero((self.kind == SLOPE) & (np.linalg.norm(self.grad, axis=1) > 0.2))
        if not len(s):
            return []
        key = np.round(np.column_stack([self.grad[s] * 25, self.c[s] * 2])).astype(int)
        _, g = np.unique(key, axis=0, return_inverse=True)
        g, out = g.reshape(-1), []
        for k in range(g.max() + 1):
            t = s[g == k]
            if self.area[t].sum() < least:
                continue
            w = np.average(self.grad[t], axis=0, weights=self.area[t])
            tan = np.linalg.norm(w)
            down = -w / tan
            along = np.array([-down[1], down[0]])
            q = self.p[t][:, :, :2].reshape(-1, 2)
            out.append((t, down, tan, (q @ -down).min(), (q @ -down).max(), (q @ along).min(), (q @ along).max(), self.area[t].sum()))
        return sorted(out, key=lambda f: -f[-1])


class Placer:
    """Puts things on one roof, with room between them."""

    def __init__(self, roof, rng, base, out):
        self.roof, self.rng, self.base, self.out, self.taken, self.first = roof, rng, base, out, [], len(out)

    def free(self, q, r):
        return all((q[0] - x) ** 2 + (q[1] - y) ** 2 > (r + s) ** 2 for x, y, s in self.taken)

    def put(self, kind, q, front, tint="none", scale=1.0, tilt=None, room=None, margin=0.25, force=False):
        """q: place; front: direction in which the front looks; tilt: tangent of the slope in which the thing lies.  -> True if it fits: the whole foot on the roof, no step under it, no neighbour."""
        a, b, below = SIZE[kind]
        a, b = a * scale, b * scale
        front = np.asarray(front, float) / np.linalg.norm(front)
        side = np.array([-front[1], front[0]])
        room = max(a, b) + 0.15 if room is None else room
        if not force and not self.free(q, room):
            return False
        corners = q + np.array([[0, 0], [-a, -b], [a, -b], [a, b], [-a, b], [0, b], [0, -b]]) @ np.stack([side, front * (1.0 if tilt is None else 1 / math.hypot(1, tilt))])
        h, k = self.roof.at(corners)
        if np.isnan(h).any() or self.roof.edge(q[None])[0] < margin + min(a, b):
            return False
        if tilt is None:
            if (h[0] - h[1:]).max() > below * scale or (h[1:] - h[0]).max() > 0.8:
                return False
        elif np.abs(h - (h[0] - (corners - q) @ front * tilt)).max() > 0.03:
            return False
        self.add(kind, q, h[0], front, tint, scale, 0.0 if tilt is None else math.degrees(math.atan(tilt)))
        self.taken.append((q[0], q[1], room))
        return True

    def add(self, kind, q, h, front, tint="none", scale=1.0, tilt=0.0, sky=SKY):
        e, n = q + self.roof.origin
        self.out.append((e, n, self.base + h, K.NUMBER[kind], math.degrees(math.atan2(front[0], front[1])), tilt, K.TINT[tint], scale, sky))

    def many(self, want):
        """Whole number for a mean."""
        return int(want + self.rng.random())


def house(b, m, base, rng, out, walls, taller):
    """walls: of this house, from walls.pkl; taller: metres that a house next door is taller"""
    style = b["style"]
    w = WANTS.get(style)
    if w is None or b["roof"] in ("dome", "onion", "saw") or b["poly"].area < LEAST or b["min_h"] > 0:
        return
    roof = Roof(m, b["poly"])
    if not len(roof.p):
        return
    area, put = roof.area.sum(), Placer(roof, rng, base, out)
    pitched = roof.area[roof.kind == SLOPE].sum() > 0.5 * area
    pick = lambda a: a[rng.integers(len(a))]
    tint = {"render": pick(RENDER_TINTS), "brick": pick(BRICK_TINTS), "tin": pick(("none", "none", "stack_grey", "stack_red"))}
    if pitched:
        on_slopes(b, w, area, roof, put, rng, tint, pick)
    else:
        on_flat(b, w, area, roof, put, rng, tint, pick, walls)
    if b["style"] in OLD and taller > 4.0 and rng.random() < 0.4:  # the flues have to reach above the house next door: some stacks get a tower of steel tubes
        number = {K.NUMBER[k] for k in ("roof_stack_4", "roof_brick_4", "roof_brick_6", "roof_stack_6", "roof_flues", "roof_tall_4")}
        stacks = [i for i in range(put.first, len(out)) if out[i][3] in number]
        for i in rng.permutation(len(stacks))[:rng.integers(1, 5)]:
            r = out[stacks[i]]
            out[stacks[i]] = (*r[:3], K.NUMBER["roof_tower"], *r[4:6], K.TINT[tint["brick"]], min(max((taller + 1.5) / HEIGHT["roof_tower"], 0.75), 1.15), r[8])


def stack_kind(style, rng, length, brick, need=0.0):
    """-> kind of a stack that has `length` metres of room and has to be `need` metres high, and its scale; None if there is none"""
    if style in SMALL:
        kind = "roof_chimney" if need < HEIGHT["roof_chimney"] * 1.2 else "roof_tall_1"
        return (kind, max(need / HEIGHT[kind], rng.uniform(0.85, 1.0) if kind == "roof_chimney" else 0.75)) if need < HEIGHT[kind] * 1.12 else None
    fits = [(k, n) for k, n in (BRICK if brick else BAROQUE if style == "baroque" else RENDERED).items() if 2 * SIZE[k][0] < length and need < HEIGHT[k] * 1.15 and (need > 1.2 or not k.startswith("roof_tall") or n < 1)]
    if not fits:
        return None
    n = np.array([n for _, n in fits], float)
    kind = fits[rng.choice(len(fits), p=n / n.sum())][0]
    return kind, max(rng.uniform(0.94, 1.1), need / HEIGHT[kind])


def tint_of(kind, tint):
    return tint["render"] if kind in WITH_RENDER else tint["brick"]


def on_slopes(b, w, area, roof, put, rng, tint, pick):
    style, ridges, facets = b["style"], roof.ridges(), roof.facets()
    unit = lambda a, c: (c - a)[:2] / max(np.linalg.norm((c - a)[:2]), 1e-9)
    want = put.many(area / w["stack"]) if w["stack"] else 0
    if style in SMALL:
        want = min(max(want, 1 if rng.random() < 0.93 else 0), 4)
    brick = rng.random() < 0.55                                    # raw brick or render, the same for a whole house
    made, spots = 0, []
    # dormers and rows of roof windows first: they need the most room and the straightest lines
    if facets and rng.random() < w["dormer"]:
        dormers(roof, facets, put, rng, tint)
    ends = []                                                      # where a ridge runs against a fire wall or a gable
    for a, c in ridges:
        u = unit(a, c)
        for q, way in ((a[:2], u), (c[:2], -u)):
            if roof.edge(q[None])[0] < 0.3:
                ends.append((q, way))
    rng.shuffle(ends)
    old = style not in SMALL
    for q, way in ends:
        if made >= want or not old:
            break
        across = np.array([-way[1], way[0]])
        for off in ((0.0,) if rng.random() < 0.55 else (rng.uniform(1.6, 2.6), -rng.uniform(1.6, 2.6))):
            if made < want and rng.random() < 0.8 and put.put("roof_cross", q + way * 0.5 + across * off, way, tint["brick"], rng.uniform(0.9, 1.08), margin=0.0, room=1.0):
                made += 1
    walk = rng.random() < w["walk"]
    total = sum(np.linalg.norm((c - a)[:2]) for a, c in ridges)
    for a, c in ridges:
        length, u = np.linalg.norm((c - a)[:2]), unit(a, c)
        side = np.array([-u[1], u[0]]) * (1 if rng.random() < 0.5 else -1)                                       # the walkway runs on this side, the stacks stand a little to the other
        n = min(put.many((want - made) * min(1.0, length / max(total, 1e-6)) * 0.85), int(length / 3.4) + 1)
        for i in range(n):
            t = (i + 0.5 + rng.uniform(-0.28, 0.28)) / n * length
            slip = -rng.uniform(0.28, 0.42) if walk else rng.uniform(-1.3, 1.3) if style in SMALL else rng.uniform(-0.9, 0.9)
            q = a[:2] + u * t + side * slip
            found = stack_kind(style, rng, min(length / n - 0.6, 2 * min(t, length - t) + 1.2), brick, roof.above(q) + CLEAR)
            if found and put.put(found[0], q, side if rng.random() < 0.5 else -side, tint_of(found[0], tint), found[1]):
                made += 1
                spots.append((q, side))
        if walk and length > 6.5:
            k = int((length - 1.8) / WALK)
            start = (length - k * WALK) / 2
            for i in range(k):
                q = a[:2] + u * (start + (i + 0.5) * WALK) + side * 0.52
                h, _ = roof.at(np.stack([q, q - u * 1.4, q + u * 1.4, q + side * 0.25]))
                if np.isnan(h).any() or np.ptp(h[:3]) > 0.25 or not put.free(q + side * 0.2, 0.3):
                    continue
                put.add("roof_walkway", q, h[:3].mean(), side)
                put.taken += [(*(q + u * x), 0.5) for x in (-1.0, 0.0, 1.0)]
            for down, kind in ((2.2, "roof_ladder"), (rng.uniform(1.4, 2.6), "roof_hatch")):                      # one way down from it, and a hatch
                q = a[:2] + u * rng.uniform(0.15, 0.85) * length + side * 0.52
                g = roof.grad[roof.at(q[None])[1][0]]
                if np.linalg.norm(g) > 0.2:
                    put.put(kind, q + side * down, -g, tilt=np.linalg.norm(g), room=0.4)
    # what is left stands on the slopes: rows in the walls between the flats
    if facets and rng.random() < w["loft"]:
        windows(facets, put, rng, 3 if b["use"] in ("apartments", "hotel", "office") else 2)
    down = lambda q: -roof.grad[max(roof.at(q[None])[1][0], 0)]
    for _ in range(6 * max(want - made, 0)):
        if made >= want:
            break
        q = somewhere(roof, rng, high=0.4)
        g = down(q)
        if np.linalg.norm(g) < 0.05:
            g = np.array([0.0, 1.0])
        found = stack_kind(style, rng, 2.4, brick, roof.above(q) + CLEAR)
        if found and put.put(found[0], q, g if rng.random() < 0.7 else [-g[1], g[0]], tint_of(found[0], tint), found[1], margin=0.6):
            made += 1
            spots.append((q, g / np.linalg.norm(g)))
    if facets:
        weights = np.array([f[-1] for f in facets])
        for _ in range(put.many(area / w["hatch"]) if w.get("hatch") else 0):
            f = facets[rng.choice(len(facets), p=weights / weights.sum())]
            put.put("roof_hatch", on_facet(f, rng, 0.35, 0.85), f[1], tilt=f[2])
    small(b, w, area, put, rng, spots, lambda: somewhere(roof, rng, high=0.1))


def small(b, w, area, put, rng, spots, somewhere_):
    """Pipes, aerials and dishes.  Aerials and half of the dishes stand beside a stack."""
    for kind, key, tries in (("roof_flue", "flue", 3), ("roof_vent", "vent", 2), ("roof_aerial", "aerial", 4), ("roof_dish", "dish", 3)):
        for _ in range(put.many(area / w[key]) if w.get(key) else 0):
            for _ in range(tries):
                near = kind in ("roof_aerial", "roof_dish") and spots and rng.random() < (0.9 if kind == "roof_aerial" else 0.5)
                if near:
                    q, side = spots[rng.integers(len(spots))]
                    q = q + side * rng.choice((-1, 1)) * (0.55 if kind == "roof_aerial" else 0.95) + np.array([-side[1], side[0]]) * rng.uniform(-0.6, 0.6)
                else:
                    q = somewhere_()
                front = (0.0, -1.0) if kind == "roof_dish" else (math.sin(a := rng.choice((0.35, 0.5, 2.6, 5.9)) + rng.normal(0, 0.12)), math.cos(a)) if kind == "roof_aerial" else rng.normal(size=2)
                if put.put(kind, q, front, scale=rng.uniform(0.85, 1.15) * (1.4 if kind == "roof_dish" and rng.random() < 0.2 else 1.0), room=0.12, margin=0.5 if kind != "roof_dish" else 0.3, force=near):
                    break


def somewhere(roof, rng, high=0.0):
    """Random place on the roof, above this share of its height."""
    z = roof.p[:, :, 2]
    lo, hi = z.min(), z.max()
    ok = roof.area * (z.max(1) >= lo + high * (hi - lo))
    for _ in range(6):
        t = rng.choice(len(ok), p=ok / ok.sum())
        r = np.sort(rng.random(2))
        q = roof.p[t].T @ np.array([r[0], r[1] - r[0], 1 - r[1]])
        if q[2] >= lo + high * (hi - lo):
            break
    return q[:2]


def on_facet(f, rng, lo, hi):
    """Random place on a slope, between two shares of its height."""
    _, down, _, u0, u1, a0, a1, _ = f
    return -down * (u0 + (u1 - u0) * rng.uniform(lo, hi)) + np.array([-down[1], down[0]]) * rng.uniform(a0, a1)


def row(f, share, step, rng):
    """Places side by side on a slope, all at one height."""
    _, down, _, u0, u1, a0, a1, _ = f
    n = int((a1 - a0) / step)
    along = np.array([-down[1], down[0]])
    return [-down * (u0 + (u1 - u0) * share) + along * ((a0 + a1) / 2 + (i - (n - 1) / 2) * step) for i in range(n)]


def windows(facets, put, rng, most):
    for f in facets[:rng.integers(1, most + 1)]:
        if not 0.2 < f[2] < 1.9 or (f[4] - f[3]) * math.hypot(1, f[2]) < 2.6:
            continue
        step, share, gap = rng.choice((1.35, 2.4, 2.8, 3.4)), rng.uniform(0.32, 0.55), rng.uniform(0.0, 0.35)
        for q in row(f, share, step, rng):
            if rng.random() > gap:
                put.put("roof_window", q, f[1], tilt=f[2], room=0.55)


def dormers(roof, facets, put, rng, tint):
    """A row of dormers on one or two slopes: the body must end below the roof behind."""
    for f in facets[:rng.integers(1, 3)]:
        tan = f[2]
        if tan < 0.52 or (f[4] - f[3]) < 2.4:
            continue
        step, scale = rng.choice((2.9, 3.4, 4.2, 5.0)), rng.uniform(0.85, 1.0)
        for q in row(f, rng.uniform(0.18, 0.32), step, rng):
            side = np.array([-f[1][1], f[1][0]])
            back = min(3.3 * scale, 2.05 * scale / tan + 0.3)      # from here on the ridge of the dormer lies under the roof
            test = np.stack([q, q + side * 0.85, q - side * 0.85, *(q - f[1] * back + side * x for x in (-0.8, 0, 0.8)), q - f[1] * 3.4 * scale])
            h, _ = roof.at(test)
            if np.isnan(h).any() or np.ptp(h[:3]) > 0.05 or h[3:].min() < h[0] + 1.95 * scale or not put.free(q - f[1], 1.1):
                continue
            put.add("roof_dormer", q, h[0], f[1], tint["tin"], scale)
            put.taken += [(*(q - f[1] * x), 1.05) for x in (0.2, 1.4)]


def railing(walls, roof, put, rng, tint):
    """Pieces of railing inside the parapet, along all sides where one could fall."""
    for e0, n0, e1, n1, z0, z1, kind in walls:
        a, d = np.array([e0, n0]) - roof.origin, np.array([e1 - e0, n1 - n0])
        length = np.linalg.norm(d)
        k = int((length - 0.5) / RAIL)
        if kind == FIRE or k < 1:
            continue
        u = d / length
        front = np.array([u[1], -u[0]])
        for i in range(k):
            q = a + u * ((length - k * RAIL) / 2 + (i + 0.5) * RAIL) - front * 0.42
            h, f = roof.at(np.stack([q, q - u * 1.4, q + u * 1.4]))
            if not np.isnan(h).any() and np.ptp(h) < 0.05 and (roof.kind[f] == FLAT).all() and put.free(q, 0.2):
                put.add("roof_rail", q, h[0], front, tint)


def on_flat(b, w, area, roof, put, rng, tint, pick, walls):
    style, levels = b["style"], b["levels"] or 1
    c = np.asarray(b["poly"].exterior.coords)
    d = np.diff(c, axis=0)
    u = d[np.hypot(d[:, 0], d[:, 1]).argmax()]                     # everything stands square to the longest side
    u = u / np.linalg.norm(u)
    v = np.array([-u[1], u[0]])
    q = c - roof.origin
    lo, hi = np.array([(q @ u).min(), (q @ v).min()]), np.array([(q @ u).max(), (q @ v).max()])
    turned = lambda: pick((u, -u, v, -v))
    brick, spots = rng.random() < 0.5, []

    def grid(kind, n, margin, front, tints, tries=5, scale=(0.95, 1.05)):
        for _ in range(n):
            for _ in range(tries):
                x = lo + (hi - lo) * rng.random(2)
                if put.put(kind, u * x[0] + v * x[1], front(), pick(tints), rng.uniform(*scale), margin=margin):
                    spots.append((u * x[0] + v * x[1], u))
                    break

    def line(kind, n, front, tints, scale=(0.97, 1.03), off=0.0):
        """Side by side along the middle of the roof."""
        for i in range(n):
            x = lo[0] + (hi[0] - lo[0]) * (i + 0.5) / n
            put.put(kind, u * x + v * ((lo[1] + hi[1]) / 2 + off), front, pick(tints), rng.uniform(*scale), margin=0.8)

    wall = pick(WALL_TINTS)
    if w.get("lift") and levels >= 5 and area > 130:
        n = max(1, put.many(area / w["lift"]))
        line("roof_lift_house", n, pick((u, -u)) if hi[1] - lo[1] < 9 else pick((v, -v)), (wall,), off=rng.uniform(-0.12, 0.12) * (hi[1] - lo[1]))
    if w.get("mast") and rng.random() < w["mast"] and levels >= 6:
        grid("roof_antennas", int(rng.integers(1, 4)), 0.5, lambda: rng.normal(size=2), ("none",), 8)
    if w.get("chiller") and levels >= 2:
        grid("roof_chiller", put.many(area / w["chiller"]), 1.5, lambda f=pick((u, v)): f, ("none",), 6)
    if w.get("block"):
        n = put.many(area / w["block"])
        line("roof_vent_block", n, v if rng.random() < 0.7 else u, (wall, "none"), off=rng.uniform(-0.25, 0.25) * (hi[1] - lo[1]))
    if w["stack"]:                                                 # in rows over the walls between the rooms, all but a few turned the same way
        n, rows = max(put.many(area / w["stack"]), 1 if style in SMALL else 0), [[0.5], [0.32, 0.68], [0.22, 0.5, 0.78]][min(2, int((hi[1] - lo[1]) / 9))]
        for _ in range(n):
            kind, scale = stack_kind(style, rng, 2.4 if area < 200 else 3.2, brick, 2.2 if rng.random() < 0.3 and style not in SMALL else 0.0)
            for _ in range(8):
                q = u * rng.uniform(lo[0] + 1, hi[0] - 1) + v * (lo[1] + (hi[1] - lo[1]) * (pick(rows)) + rng.normal(0, 0.12))
                if put.put(kind, q, v if rng.random() < 0.85 else u, tint_of(kind, tint), scale, margin=0.7):
                    spots.append((q, v))
                    break
    if w.get("fan"):
        grid("roof_fan", put.many(area / w["fan"]), 1.0, turned, ("none",))
    if rng.random() < w.get("rail", 0) and levels >= 2:
        railing(walls, roof, put, rng, pick(("none", "none", "stack_light", "stack_dark")))
    small(b, w, area, put, rng, spots, lambda: u * rng.uniform(lo[0], hi[0]) + v * rng.uniform(lo[1], hi[1]))


def on_walls(b, walls, base, row_, rng, out, sky):
    """Air conditioners below and between the windows of the back walls (web/src/world/facade/layout.js: axes) and on fire walls."""
    share = WANTS.get(b["style"], {}).get("ac", 0)
    if not share or b["min_h"] > 0:
        return
    F = lambda name: int(row_[facade_table.FIELDS[name][0]]) / facade_table.SCALE.get(name, 1)
    bay, pier0, floor, ground, levels, flags = F("bay"), F("pier"), F("floorH"), F("groundH"), int(F("levels")), int(F("flags"))
    for e0, n0, e1, n1, z0, z1, kind in walls:
        length = math.hypot(e1 - e0, n1 - n0)
        if kind not in (YARD, FIRE, OPEN) or length < 2.4 or kind == YARD and flags & GALLERIES or z1 - z0 < 5:
            continue
        u = np.array([e1 - e0, n1 - n0]) / length
        if kind == FIRE or not bay:
            spots = [rng.uniform(1.0, length - 1.0) for _ in range(rng.binomial(max(1, int(length / 5)) * max(levels - 1, 0), share * 0.5))]
            places = [(x, rng.integers(1, max(levels, 2))) for x in spots]
        else:
            pier = min(pier0, 0.15 * length)
            n = round((length - 2 * pier) / bay)
            if n < 2:
                continue
            k = rng.binomial((n - 1) * max(levels - 1, 0), share)
            places = [(pier + rng.integers(1, n) * (length - 2 * pier) / n, rng.integers(1, levels)) for _ in range(k)]
        for x, j in {(round(float(x), 2), int(j)) for x, j in places}:
            z = ground + (j - 1) * floor + rng.uniform(0.08, 0.24)      # below the sills, where also a row of windows without a wall between them leaves room
            if z0 + 0.3 < z < z1 - 1.2:
                front = np.array([u[1], -u[0]])
                q = np.array([e0, n0]) + u * x
                s = sky(*(q + front * 2))
                out.append((*q, base + z, K.NUMBER["roof_ac"], math.degrees(math.atan2(front[0], front[1])), 0.0, 0, 1.0, s + (SKY - s) * 0.4 * min(z / max(z1, 1), 1)))


def records(rows, x, y):
    """-> array of the copies, sorted by tile and kind; first and number of each tile"""
    if not rows:
        return np.zeros((0, 8), np.uint16), [[0, 0]] * 16
    e, n, h, kind, d, tilt, tint, scale, sky = np.array(rows, float).T
    tile = P.tile_of(e, n, x, y)
    pp = np.column_stack([P.to_i16(P.qx(e, x), "attic").view(np.uint16), P.to_i16(P.qz(n, y), "attic").view(np.uint16), P.to_u16(P.qy(h), "attic"), kind.astype(int), np.round(((180 - d) % 360) / 360 * TURNS).astype(int) % TURNS * (65536 // TURNS),
                          np.clip(np.round(tilt * 2), 0, 127).astype(int), tint.astype(int) | np.round(sky).astype(int) << 8, np.clip(np.round(scale * 32) * 4, 4, 252).astype(int)]).astype(np.uint16)
    order = np.lexsort((pp[:, 0], kind, tile))
    return pp[order], P.ranges(tile[order]).tolist()


def main():
    todo = P.regions()
    if len(sys.argv) > 1:
        k, n = map(int, sys.argv[1].split("/"))
        todo = todo[k::n]
    out_dir, terrain, gone = P.part_dir("attic"), P.Terrain(), replaced()
    buildings = [b for b in P.load("buildings.pkl") if b["zone"] == "core" and b["id"] not in gone and b["id"].split("/")[0] not in gone]
    walls, roofs = P.load("walls.pkl"), P.load("roofs.pkl")
    box = np.array([b["poly"].bounds for b in buildings]) / P.REGION
    tree, eaves = shapely.STRtree([b["poly"] for b in buildings]), np.array([b["eave"] for b in buildings])
    count = np.zeros(len(K.NAMES), int)
    for x, y in todo:
        bs = [buildings[i] for i in np.flatnonzero((box[:, 0] < x + 1) & (box[:, 2] > x) & (box[:, 1] < y + 1) & (box[:, 3] > y))]          # each thing goes to the region in which it lies
        base = np.array([ground_level(b, walls.get(b["id"], []), terrain) for b in bs])
        table = facade_table.table(bs, base, terrain).reshape(len(bs), -1) if bs else []
        with np.load(P.PACK / "sky" / f"r_{x}_{y}.npz") as f:
            grid = f["sky"].reshape(256, 256)
        sky = lambda e, n: float(grid[min(max(int(((y + 1) * P.REGION - n) / 4), 0), 255), min(max(int((e - x * P.REGION) / 4), 0), 255)])
        rows = []
        for b, h, t in zip(bs, base, table):
            beside = tree.query(b["poly"], predicate="dwithin", distance=2.0) if b["style"] in OLD else []
            rng = np.random.default_rng(zlib.crc32(b["id"].encode()))
            if b["id"] in roofs:
                house(b, roofs[b["id"]], h, rng, rows, walls.get(b["id"], []), max(eaves[beside], default=0.0) - b["eave"] - b["roof_h"])
            on_walls(b, walls.get(b["id"], []), h, t, rng, rows, sky)
        pa, tiles = records([r for r in rows if x <= r[0] / P.REGION < x + 1 and y <= r[1] / P.REGION < y + 1], x, y)
        np.savez(out_dir / f"r_{x}_{y}.npz", pa=pa, tiles=np.array(tiles, np.int32))
        count += np.bincount(pa[:, 3], minlength=len(count))
        print(f"attic {x},{y}: {len(pa)} on {len(bs)} houses", flush=True)
    print(f"attic: {count.sum()} copies in {len(todo)} regions: " + ", ".join(f"{K.NAMES[i]} {count[i]}" for i in np.flatnonzero(count)))


if __name__ == "__main__":
    main()
