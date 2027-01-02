"""Stage 2: the lanes of all streets, the traffic lights and the boats, for web/src/world/traffic.js.  Writes web/data/traffic.bin (one file for the city).

    python pack_traffic.py            reads ground_cache/roads.pkl, ground_cache/part, objects.pkl, terrain, pack/decks.pkl, pack/landing_stages.pkl
    python pack_traffic.py ships      only the pontoons, gangways and ships at the quays, after landing_stages.py

A street is cut into blocks at its junctions (ground_net.py).  Each block is one line in the middle of its carriageway, with the offsets of its lanes; the browser makes
the lanes and the curves across the junctions from that.  Arrays, in the order of the blocks (main streets first):

    bn  u16 [n, 2]    numbers of the junctions at the start and the end
    bk  u8  [n, 10]   corners | class (0 living street .. 7 motorway) | speed, km/h | lanes along the line | lanes against it | flags | lane width, 5 cm | metres / 5 kept free at the start | at the end | width of the street, 20 cm
    bo  i16 [n, 2]    offset of the right-hand lane to the left of the line, cm: along the line, against it (there it is the lane at the left kerb)
    bp  i16 [m, 4]    corners: east, north (units of the header, relative to its origin), altitude (cm), slope across (promille, up to the left)
    sg  u16 [k, 4]    stop lines with a light: block * 2 + (1 = against the line) in two words, metres * 10 from the start of the block, junction * 2 + phase
    tl  u16 [k, 3]    lanes with arrows: block, 1 = against the line, 3 bits for each lane from the right: 1 left, 2 straight on, 4 right
    zb  u16 [k, 2]    zebra crossings without lights: block, metres * 10
    li  u16 [k, 4]    all lights that stand in the streets: east, north (LIGHT_UNIT, relative to the origin of the header), compass direction it looks to * 65536 / 360, junction * 16 + kind * 2 + phase
    rt  u16 [k]       long ways through main streets: block * 2 + (1 = against the line); meta.routes holds where each begins
    bw  i16 [k, 3]    ways of the boats: east, north, water level; meta.ways: name -> [first, count]
"""
import collections
import json
import sys
import zlib

import numpy as np
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import bank_walls
import common
import container
import decks
import ground_osm
import ground_roads
import landing_stages
import lanes_apart
import packlib as P
import surface
from ground_marks import Frame, lanes_of, psv_lanes, turn_sets
from ground_net import node_key, number
from ground_roads import highway_class
import transit_room
from traffic_ways import Ways

OUT = common.DATA / "traffic.bin"
RANK = {"living_street": 0, "service": 0, "residential": 1, "unclassified": 2, "tertiary": 3, "secondary": 4, "primary": 5, "trunk": 6, "motorway": 7, "busway": 0}
SPEED = {0: 20, 1: 30, 2: 40, 3: 50, 4: 50, 5: 50, 6: 70, 7: 90}
MAIN = 3                                                           # from this class on a street belongs to the long ways of the far traffic
CLOSED = {"no", "private", "permit", "agricultural", "forestry", "psv", "delivery"}
NARROW, ROUNDABOUT, DECK, LIGHTS_START, LIGHTS_END, YIELD_FORWARD, YIELD_BACK = 1, 2, 4, 8, 16, 32, 64
UNIT, ORIGIN = 0.4, (2500.0, 2300.0)
LIGHT_UNIT, LIGHT_ORIGIN = 0.38, (-9000.0, -8500.0)              # 16 bits reach 24.9 km from the origin; the lights stand up to 23.3 km east of it
FLAT, STEEP = 0.15, 3.0                                            # metres by which a simplified line may be off; the height counts so many times
BESIDE = 2.6                                                       # the same for lanes of two streets that run together
PASS = 2.35                                                        # metres between the middles of two lanes on which cars meet
CAR = 1.9                                                          # width of a moving car with its mirrors nearly folded
MEET = 2.0                                                         # the same for lanes of two streets, where only few cars are wider than 1.85 m
LIP = 0.03                                                         # metres by which a gangway lies above the deck of its pontoon
ACROSS, KINK = 2.5, 0.1                                             # metres beside the middle of a lane where its slope across is read; difference between the slopes of both sides from which one of them is no road


def compass(d):
    return np.degrees(np.arctan2(d[..., 0], d[..., 1])) % 360


def simplify(q, tol):
    """Douglas-Peucker in as many dimensions as q has. -> indices"""
    keep, todo = {0, len(q) - 1}, [(0, len(q) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = q[b] - q[a]
        t = np.clip(((q[a + 1:b] - q[a]) @ d) / max(d @ d, 1e-9), 0, 1)
        r = np.linalg.norm(q[a + 1:b] - q[a] - t[:, None] * d, axis=1)
        k = int(np.argmax(r))
        if r[k] > tol:
            keep.add(a + 1 + k)
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return np.array(sorted(keep))


def wanted(b, core):
    t = b["tags"]
    if b["kind"] != "street" or t["highway"] == "busway" or b["length"] < 1.0:
        return False
    for key in ("motorcar", "motor_vehicle", "vehicle", "access"):
        if key in t:
            if t[key] in CLOSED:
                return False
            break
    return bool(shapely.contains_xy(core, *b["p"][len(b["p"]) // 2]))


ONE_CAR = 1.1                                                      # half of the width that one car needs between parked ones
STILL_MET = 0.6                                                    # metres by which a lane may still lie in the way of a tram or bus that comes towards it; with more the cars that park on its side have to go


class Parked:
    """Room that the parked cars leave between them."""

    def __init__(self, cars, sizes):
        self.e, self.n, self.dir = cars["e"], cars["n"], np.radians(cars["dir"])
        self.length, self.width = sizes[cars["kind"]].T
        self.tree = cKDTree(np.column_stack([self.e, self.n]))
        self.closed = 0                                            # blocks in which they leave less than 2 m

    def room(self, f, line, without=(False, False)):
        """-> lowest and highest offset (to the left of the middle) between the parked cars of a block.  Where they leave less than 2 m, room for one car where the fewest of them stand in its way.
        without: the cars that park on the right, on the left do not count.  pack_props.py leaves out those that stand in a lane (lane_places.py)."""
        lo, hi = -(float(np.median(f.kL + f.kR)) / 2) + 0.15, float(np.median(f.kL + f.kR)) / 2 - 0.15
        near = np.unique(np.concatenate([np.array(k, int) for k in self.tree.query_ball_point(f.p[::2], 11.0)] or [np.zeros(0, int)])).astype(int)
        if not len(near):
            return lo, hi
        pts = shapely.points(self.e[near], self.n[near])
        s = shapely.line_locate_point(line, pts)
        i = np.clip(np.searchsorted(f.s, s), 1, len(f.s) - 1)
        w = ((s - f.s[i - 1]) / np.maximum(f.s[i] - f.s[i - 1], 1e-6))[:, None]
        nrm = f.n[i - 1] * (1 - w) + f.n[i] * w
        c = f.p[i - 1] * (1 - w) + f.p[i] * w
        u = ((np.column_stack([self.e[near], self.n[near]]) - c) * nrm).sum(1) - f.middle(s)
        along = np.column_stack([np.sin(self.dir[near]), np.cos(self.dir[near])])
        half = np.abs((along * nrm).sum(1)) * self.length[near] / 2 + np.sqrt(np.maximum(0, 1 - (along * nrm).sum(1) ** 2)) * self.width[near] / 2
        ok = (s > 0.5) & (s < f.length - 0.5) & (np.abs(u) < hi + 4)
        ok &= np.where(u > 0, not without[1], not without[0])
        left, right, kerbs = ok & (u > 0), ok & (u <= 0), (lo, hi)
        if left.any():
            hi = min(hi, float((u - half)[left].min()) - 0.1)
        if right.any():
            lo = max(lo, float((u + half)[right].max()) + 0.1)
        if hi - lo < 2.0:
            self.closed += 1
            ways = np.arange(min(kerbs[0] + ONE_CAR, 0), max(kerbs[1] - ONE_CAR, 0) + 0.01, 0.25)
            stand = (np.abs(ways[:, None] - u[ok]) < half[ok] + CAR / 2).sum(1)
            c = float(min(zip(stand, np.abs(ways), ways))[2])
            return c - ONE_CAR, c + ONE_CAR
        return lo, hi


def lanes(b, f, room, oncoming=(np.inf, -np.inf)):
    """-> (offset of the right lane forward, back, lane width, number forward, number back, narrow, lanes with arrows forward, back); offsets from the middle, to the left
    oncoming: the lanes along the line must stay below the first offset and those against it above the second one, or they lie in the way of trams and buses (traffic_ways.py)"""
    t = b["tags"]
    strips, _, _ = lanes_of(b, f)
    fwd = [((l + r) / 2, l - r) for what, l, r in strips if what == "forward"][::-1]                  # from the right-hand kerb
    back = [((l + r) / 2, l - r) for what, l, r in strips if what == "back"]                         # from the left-hand kerb, which is on the right of those drivers
    turns = [turn_sets(t, 1, len(fwd)), turn_sets(t, -1, len(back))]
    turns = [x[::-1] if x else None for x in turns]
    bus = set(psv_lanes(t, len(fwd)))
    keep = [i for i in range(len(fwd)) if len(fwd) - 1 - i not in bus] or [0]
    if turns[0]:
        turns[0] = [turns[0][i] for i in keep]
    fwd = [fwd[i] for i in keep] if fwd else []
    lo, hi = room
    middle = np.mean([c for c, _ in fwd + back]) if fwd or back else 0.0
    for left, right in [(l, r) for what, l, r in strips if what == "cycle"]:                          # cars stay out of cycle lanes where that leaves room for one
        if (left + right) / 2 < middle and hi - left > CAR + 0.4:
            lo = max(lo, left)
        elif (left + right) / 2 > middle and right - lo > CAR + 0.4:
            hi = min(hi, right)
    narrow = False
    if len(fwd) == 1 and len(back) == 1 and RANK[highway_class(t)] < MAIN or len(fwd) + len(back) == 2 and hi - lo < 4.6 and fwd and back:
        w = hi - lo
        if w >= 4.4:                                               # two cars can pass each other
            c = min(max(w / 4, 1.15), 1.7)
            fwd, back = [((lo + hi) / 2 - c, 2 * c)], [((lo + hi) / 2 + c, 2 * c)]
        else:
            narrow = True
            fwd, back = [((lo + hi) / 2, 2.4)], [((lo + hi) / 2, 2.4)]
    elif len(fwd) + len(back) == 1:
        c, w = (fwd or back)[0]
        c = (lo + hi) / 2 if hi - lo < 5.5 else min(max(c, lo + CAR / 2 + 0.2), hi - CAR / 2 - 0.2)
        fwd, back = ([(c, w)], []) if fwd else ([], [(c, w)])
    else:                                                          # only the outer lanes can be too near to parked cars
        if fwd and fwd[0][0] < lo + CAR / 2 + 0.2:
            c = lo + CAR / 2 + 0.2
            fwd = fwd[1:] if len(fwd) > 1 and fwd[1][0] - c < 2.2 else [(c, fwd[0][1])] + fwd[1:]
            turns[0] = turns[0] if turns[0] and len(turns[0]) == len(fwd) else None
        if back and back[0][0] > hi - CAR / 2 - 0.2:
            c = hi - CAR / 2 - 0.2
            back = back[1:] if len(back) > 1 and c - back[1][0] < 2.2 else [(c, back[0][1])] + back[1:]
            turns[1] = turns[1] if turns[1] and len(turns[1]) == len(back) else None
        if fwd and back:                                           # parked cars on one side: both directions move over, so that they still pass each other
            for _ in range(2):
                miss = max(0.0, PASS - (back[-1][0] - fwd[-1][0]))
                right, left = min(miss, max(0.0, fwd[0][0] - (lo + CAR / 2 + 0.1))), min(miss, max(0.0, hi - CAR / 2 - 0.1 - back[0][0]))
                share = miss / max(right + left, miss, 1e-9)
                fwd, back = [(c - right * share, w) for c, w in fwd], [(c + left * share, w) for c, w in back]
    aside = [0.0, 0.0]
    while len(fwd) > 1 and fwd[-1][0] - oncoming[0] > fwd[0][0] - lo - CAR / 2 + 0.5:               # a lane that would stay in the way by more than half a metre is given up
        fwd, turns[0] = fwd[:-1], None
    while len(back) > 1 and oncoming[1] - back[-1][0] > hi - CAR / 2 - back[0][0] + 0.5:
        back, turns[1] = back[:-1], None
    if fwd and fwd[-1][0] > oncoming[0]:
        aside[0] = -min(fwd[-1][0] - oncoming[0], max(0.0, fwd[0][0] - (lo + CAR / 2 + 0.1)))
    if back and back[-1][0] < oncoming[1]:
        aside[1] = min(oncoming[1] - back[-1][0], max(0.0, hi - CAR / 2 - 0.1 - back[0][0]))
    fwd, back = [(c + aside[0], w) for c, w in fwd], [(c + aside[1], w) for c, w in back]
    fwd, turns[0] = even(fwd, turns[0])
    back, turns[1] = even(back, turns[1])
    step = [abs(x[1][0] - x[0][0]) for x in (fwd, back) if len(x) > 1]
    return (fwd[0][0] if fwd else 0.0), (back[0][0] if back else 0.0), float(np.mean(step)) if step else (fwd or back)[0][1], len(fwd), len(back), narrow, turns, hi - lo


def still_met(laid, oncoming):
    """laid: as lanes() returns it -> metres by which the lanes along the line, and those against it, still lie in the way of trams and buses that come towards them"""
    of, ob, wide, nf, nb = laid[:5]
    return max(0.0, of + wide * (nf - 1) - oncoming[0]) if nf else 0.0, max(0.0, oncoming[1] - ob + wide * (nb - 1)) if nb else 0.0


def even(own, turns):
    """The browser puts the lanes of one direction side by side at even steps.  Where a bus lane lies between them (mostly with a lane for right turns beyond it), only the larger group stays."""
    if len(own) < 2:
        return own, turns
    d = np.abs(np.diff([c for c, _ in own]))
    groups = np.split(np.arange(len(own)), np.flatnonzero(d > 1.35 * np.median([w for _, w in own])) + 1)
    k = max(groups, key=len)
    return [own[i] for i in k], [turns[i] for i in k] if turns and len(turns) == len(own) else None if len(k) < len(own) else turns


def one_direction(blocks):
    """In two-way streets where the parked cars leave room for one car only, all cars of the game drive in the same direction: nobody has to give way, and nobody can be stuck.
    The direction is the same along a street of one name and changes from street to street.  Where a bus runs in one direction only, the cars go the same way."""
    streets = collections.defaultdict(list)
    for b in blocks:
        if b["narrow"] and b["nf"] and b["nb"]:
            streets[b["tags"].get("name", b["id"])].append(b)
    for name, own in streets.items():
        d = np.array([b["mid"][-1] - b["mid"][0] for b in own])
        axis = np.linalg.svd(d, full_matrices=False)[2][0]
        axis = axis * (1 if axis[0] + 0.01 * axis[1] > 0 else -1) * (1 if zlib.crc32(name.encode()) & 1 else -1)
        buses = sum((b["length"] if v @ axis > 0 else -b["length"]) * (np.isfinite(b["met"][1]) * 1 - np.isfinite(b["met"][0]) * 1) for b, v in zip(own, d))         # metres of buses along the axis less those against it
        axis = -axis if buses < 0 else axis
        for b, v in zip(own, d):
            b["both"] = b["nf"], b["nb"]
            b["nf"], b["nb"] = (b["nf"], 0) if v @ axis > 0 else (0, b["nb"])


def open_traps(blocks, ends):
    """Rings of one-way streets that cars can enter but not leave would fill up until nothing moves.  A street that one_direction() has turned is
    turned round if that opens the ring; where no such street is at hand, the lanes that lead into the ring are closed."""
    n = max(max(e) for e in ends) + 1
    turned = closed = 0
    for _ in range(12):
        ways = np.array([(a, b, i, 0) for i, (a, b) in enumerate(ends) if blocks[i]["nf"]] + [(b, a, i, 1) for i, (a, b) in enumerate(ends) if blocks[i]["nb"]])
        ways = ways[ways[:, 0] != ways[:, 1]]
        _, of = connected_components(coo_matrix((np.ones(len(ways)), (ways[:, 0], ways[:, 1])), (n, n)), directed=True, connection="strong")
        away = of[ways[:, 0]] != of[ways[:, 1]]
        size = np.bincount(of)
        ring = (size > 1) & (np.bincount(of[ways[away, 0]], minlength=len(size)) == 0) & (size < size.max())
        both = {(a, b) for a, b in ways[:, :2].tolist()}
        ends_here = np.bincount(ways[:, 0], minlength=n) == 1                                         # somebody who can only go back where he came from turns round there
        turn = np.zeros(len(size), bool)
        for a, b in ways[ends_here[ways[:, 0]], :2].tolist():
            turn[of[a]] |= (b, a) in both
        ring &= ~turn
        into = ways[away & ring[of[ways[:, 1]]]]
        if not len(into):
            return turned, closed
        done = set()
        for a, b, i, back in sorted(into.tolist(), key=lambda w: "both" not in blocks[w[2]]):
            r = of[b]
            if "both" in blocks[i] and r not in done:
                blocks[i]["nf"], blocks[i]["nb"] = (blocks[i]["both"][0], 0) if back else (0, blocks[i]["both"][1])
                turned += 1
                done.add(r)
            elif r not in done:
                blocks[i]["nb" if back else "nf"] = 0
                closed += 1
    raise ValueError("rings without a way out remain")


def beside(a, end_a, b, end_b, far=34.0):
    """Two carriageways that leave a junction side by side, or come together there: metres from it until cars on both have room."""
    def lanes_from(x, end):
        s = np.arange(0.0, min(far, 0.45 * x["length"]), 1.0)
        f, at = x["frame"], s if end == 0 else x["length"] - s
        own = [x["of"] + k * x["wide"] for k in range(x["nf"])] + [x["ob"] - k * x["wide"] for k in range(x["nb"])]
        return np.array([f.xy(at, f.middle(at) + o) for o in own])
    p, q = lanes_from(a, end_a), lanes_from(b, end_b)
    n = min(p.shape[1], q.shape[1]) if len(p) and len(q) else 0
    if not n:
        return 0.0
    d = np.array([min(np.hypot(*(u[k] - v[max(0, k - 4):k + 5]).T).min() for u in p for v in q) for k in range(n)])
    near = np.flatnonzero(d < BESIDE)
    return float(near[-1] + 1) if len(near) else 0.0


def oneway_back(t):
    return t.get("oneway") == "-1"


def crossfall(z, l, r):
    """Slope across a lane, up to the left, from the heights in its middle and ACROSS metres to the left and right of it.  Where a wall or a bank stands on one side the two halves differ, and the more level one counts: cars leant against every quay wall"""
    left, right = (l - z) / ACROSS, (z - r) / ACROSS
    return np.where(np.abs(left - right) > KINK, np.where(np.abs(left) < np.abs(right), left, right), (left + right) / 2)


def room_at_junctions(blocks, arms):
    """Metres kept free at the start and the end of each block, so that the lanes end before the crossing street. -> [n, 2]"""
    gap = np.zeros((len(blocks), 2))
    for node, a in arms.items():
        for i, end, di in a:
            g = 1.5
            for j, _, dj in a:
                if (i, end) != (j, _) and di @ dj > -0.9:
                    sin = max(abs(di[0] * dj[1] - di[1] * dj[0]), 0.45)
                    g = max(g, blocks[j]["w"] / 2 / sin + 1.0 if len(a) > 2 else 4.0)
                elif (i, end) != (j, _) and len(a) == 2:
                    x, y = blocks[i], blocks[j]
                    if abs(x["nf"] + x["nb"] - y["nf"] - y["nb"]) or abs(x["of"] - y["of"]) + abs(x["ob"] - y["ob"]) > 0.6:
                        g = max(g, 6.0)
            g = min(g, 16.0)
            for j, other, dj in a:
                if (i, end) != (j, other) and di @ dj > 0.7:
                    g = max(g, beside(blocks[i], end, blocks[j], other))
            gap[i, end] = min(g, 0.45 * blocks[i]["length"])
    return gap


def heights(blocks, lines):
    """Altitude and slope across for all corners."""
    s = surface.shared()
    terrain, by_way = s["terrain"], collections.defaultdict(list)
    for d in s["decks"]:
        for w in d["way"]:
            by_way[str(w["id"])].append(d)
    out, missing = [], 0
    first = np.cumsum([0] + [len(l) for l in lines])
    xy = np.vstack(lines)
    n = np.vstack([b["nrm"] for b in blocks])
    z, l, r = bank_walls.heights(terrain, *np.vstack([xy, xy + n * ACROSS, xy - n * ACROSS]).T).reshape(3, -1)
    slope = crossfall(z, l, r)
    for i, b in enumerate(blocks):
        a, e = first[i], first[i + 1]
        zz, cross = z[a:e].copy(), slope[a:e].copy()
        if b["storey"] == "deck":
            ds = by_way.get(b["id"], [])
            on = np.zeros(e - a, bool)
            for d in ds:
                m = shapely.dwithin(d["outline"], shapely.points(xy[a:e]), 2.0) & ~on
                if m.any():
                    zz[m], cross[m], on[m] = decks.height(d["lines"], *xy[a:e][m].T), 0.0, True
            missing += not on.any()
        out.append((zz, np.clip(cross, -0.12, 0.12)))
    print(f"{missing} blocks on bridges without a deck keep the height of the ground")
    return out


def match(blocks, tree, lines, block_of, e, n, face, reach=26.0, side=0.6):
    """For things behind the right-hand kerb that look at the arriving traffic: -> list of (block, against, metres from the start) or None."""
    travel = np.column_stack([-np.sin(np.radians(face)), -np.cos(np.radians(face))])
    out = []
    for p, u in zip(np.column_stack([e, n]), travel):
        best, score = None, 9.0
        for i in tree.query(shapely.Point(p), predicate="dwithin", distance=reach):
            b = blocks[i]
            s = float(shapely.line_locate_point(lines[i], shapely.Point(p)))
            f = b["frame"]
            q, q1 = f.xy(s, 0.0), f.xy(min(s + 1.0, f.length), 0.0)
            nrm = np.array([np.interp(s, f.s, f.n[:, 0]), np.interp(s, f.s, f.n[:, 1])])
            t = np.array([nrm[1], -nrm[0]])
            lat, past = float((p - q) @ nrm), abs(float((p - q) @ t))
            for against, there in ((0, b["nf"]), (1, b["nb"])):
                if not there:
                    continue
                c = float(t @ u) * (-1 if against else 1)
                if c < 0.75:
                    continue
                right = -lat if not against else lat               # metres to the right of the line for this driver
                kerb = float(np.interp(s, f.s, f.kL if against else f.kR))
                x = abs(right - kerb - side) + past * 1.5 + (1 - c) * 12
                if right > 0 and x < score:
                    best, score = (int(i), against, s), x
        out.append(best)
    return out


def stop_lines():
    """Middles of all painted stop lines."""
    out = []
    for rx, rn in common.regions():
        out += [np.asarray(m["poly"]).mean(0) for m in surface.load_part(rx, rn)["marking"] if m["kind"] == "stop"]
    return np.array(out)


def chains(blocks, ends):
    """Long ways: every direction of every main block belongs to one of them."""
    main = [i for i, b in enumerate(blocks) if b["rank"] >= MAIN]
    leaving, arriving = collections.defaultdict(list), collections.defaultdict(list)
    for i in main:
        b = blocks[i]
        d0, d1 = b["d0"], b["d1"]                                  # directions along the line at its start and its end
        if b["nf"]:
            leaving[ends[i][0]].append((i * 2, d0))
            arriving[ends[i][1]].append((i * 2, d1))
        if b["nb"]:
            leaving[ends[i][1]].append((i * 2 + 1, -d1))
            arriving[ends[i][0]].append((i * 2 + 1, -d0))
    follow, has = {}, set()
    for node, come in arriving.items():
        pairs = []
        for a, da in come:
            for g, dg in leaving[node]:
                if a >> 1 != g >> 1 and da @ dg > 0.35:
                    x, y = blocks[a >> 1], blocks[g >> 1]
                    pairs.append((float(da @ dg) + 0.5 * (x["tags"].get("name") == y["tags"].get("name")) + 0.2 * (x["rank"] == y["rank"]), a, g))
        for _, a, g in sorted(pairs, key=lambda q: -q[0]):
            if a not in follow and g not in has:
                follow[a] = g
                has.add(g)
    out, used = [], set()
    every = [x for i in main for x, there in ((i * 2, blocks[i]["nf"]), (i * 2 + 1, blocks[i]["nb"])) if there]
    for x in [x for x in every if x not in has] + every:           # those without a predecessor first, what is left are rings
        way = []
        while x is not None and x not in used:
            used.add(x)
            way.append(x)
            x = follow.get(x)
        if way and sum(blocks[q >> 1]["length"] for q in way) > 120:
            out.append(way)
    return out


# ---------------------------------------------------------------- the river

def river(terrain):
    """Ways of the boats and what lies at the quays."""
    osm = ground_osm.load("line", "area")
    water = shapely.union_all([g for i, g, _ in osm["area"] if i in ("r6712324", "r70396", "r30036")]).buffer(0.01)
    parts = shapely.get_parts(shapely.line_merge(shapely.union_all([g for _, g, t in osm["line"] if t.get("waterway") == "river" and t.get("name") == "Duna"])))
    c = shapely.get_coordinates(max(parts, key=lambda g: g.length))
    c = c if c[0, 1] > c[-1, 1] else c[::-1]                       # from north to south, as it flows
    line = shapely.linestrings(c)
    at = np.arange(0, line.length, 25.0)
    p = shapely.get_coordinates(shapely.line_interpolate_point(line, at))
    for _ in range(3):                                             # into the middle between the banks, then smoothed
        d = np.gradient(p, axis=0)
        nrm = np.column_stack([-d[:, 1], d[:, 0]]) / np.hypot(*d.T)[:, None]                      # to the left of the flow: the Pest side
        ray = [[_reach(water, q, s * v) for q, v in zip(p, nrm)] for s in (1, -1)]
        left, right = np.array(ray)
        p = p + nrm * ((left - right) / 2)[:, None]
        k = np.hanning(15) / np.hanning(15).sum()
        p = np.column_stack([np.convolve(np.pad(v, 7, mode="edge"), k, "valid") for v in p.T])
    half = np.convolve(np.pad((left + right) / 2, 7, mode="edge"), k, "valid")
    d = np.gradient(p, axis=0)
    nrm = np.column_stack([-d[:, 1], d[:, 0]]) / np.hypot(*d.T)[:, None]
    feet = bridge_feet(terrain)

    def aside(offset, room):                                       # metres to the left of the middle, away from the feet of the bridges
        o = np.array(offset, float)
        for _ in range(40):
            q = p + nrm * o[:, None]
            near = feet.query_ball_point(q, room)
            push = np.zeros(len(o))
            for i, k in enumerate(near):
                if k:
                    push[i] = -np.sign(np.mean((feet.data[k] - q[i]) @ nrm[i])) * 3.0
            if not push.any():
                return o
            k = np.hanning(19)
            o += np.clip(np.convolve(np.pad(push, 9), k, "valid"), -3, 3)
        raise ValueError("a boat cannot get through under a bridge")

    lane = np.clip(half * 0.22, 8, 38)
    down, up = p + nrm * aside(-lane, 19.0)[:, None], (p + nrm * aside(lane, 19.0)[:, None])[::-1]                    # they keep to the right: downstream along Buda, upstream along Pest
    # the round of the sightseeing boats: below Margaret Bridge, above Petofi Bridge
    m = (p[:, 1] < 1600) & (p[:, 1] > -1900)
    wide = np.clip(half * 0.44, 20, 74)
    a, b = (p + nrm * aside(-wide, 15.0)[:, None])[m], (p + nrm * aside(wide, 15.0)[:, None])[m][::-1]
    ring = np.vstack([a, _turn(a, b), b, _turn(b, a), a[:1]])
    ways = {"down": down, "up": up, "round": ring}
    out = {}
    for name, w in ways.items():
        w = w[simplify(w, 0.8)]
        z = terrain.water_level(*w.T)
        ok = np.isfinite(z)
        z = np.interp(np.arange(len(w)), np.flatnonzero(ok), z[ok])
        out[name] = np.column_stack([w, z])
        print(f"boats, {name}: {shapely.linestrings(w).length / 1000:.1f} km, water at {z.min():.1f} to {z.max():.1f} m")
    return out, moored(water)


def bridge_feet(terrain):
    """What stands in the river below the bridges: corners of the bridge models near the surface of the water."""
    out = []
    for file in sorted((common.DATA / "landmarks").glob("*_bridge.json")):
        x = json.loads(file.read_text())
        meta, a = container.read(file.with_suffix(".bin"))
        w, i, place = a["v1"].reshape(-1, 8)[:, :3] * meta["unit"], a["i1"].reshape(-1, 3), x["place"]
        c, s = np.cos(np.radians(place["yaw"])), np.sin(np.radians(place["yaw"]))
        q = np.column_stack([w[:, 0] * c + w[:, 2] * s + place["x"], w[:, 1] + place["y"], -w[:, 0] * s + w[:, 2] * c + place["z"]])
        t = q[i]                                                   # triangles that cut through the level 1.5 m above the water
        level = terrain.water_level(np.array([place["x"]]), np.array([-place["z"]]))[0]
        level = 96.5 if not np.isfinite(level) else level
        t = t[(t[:, :, 1].min(1) < level + 1.5) & (t[:, :, 1].max(1) > level - 0.5)]
        out.append(np.vstack([t[:, k] * (1 - f) + t[:, (k + 1) % 3] * f for k in range(3) for f in (0, 0.25, 0.5, 0.75)]))
        print(f"{x['name']}: {len(t)} triangles in the water")
    out = np.vstack(out)
    return cKDTree(np.column_stack([out[:, 0], -out[:, 2]]))


def _reach(water, p, d, far=420.0):
    hit = shapely.intersection(shapely.linestrings([p, p + d * far]), water)
    for g in shapely.get_parts(hit):
        if g.distance(shapely.Point(p)) < 1.0:
            return float(g.length)
    return 0.0


def _turn(a, b, n=14):
    """Half a round from the end of a to the start of b."""
    p, q, d = a[-1], b[0], a[-1] - a[-2]
    d = d / np.hypot(*d)
    r = np.hypot(*(q - p)) / 2
    t = np.linspace(0, np.pi, n + 2)[1:-1, None]
    return (p + q) / 2 + (p - q) / 2 * np.cos(t) + d * r * 1.25 * np.sin(t)


def moored(water):
    """Pontoons with their gangways and mostly a ship, and the ships that lie there for good (landing_stages.py). -> [[model, x, y, z, yaw, pitch, scale]]; origin of a model: its bow, at the water"""
    table, out, taken = landing_stages.load(), [], []

    def place(model, c, u, y, scale=1.0):                          # c: middle, u: direction of the bow
        bow = c + u * landing_stages.HULLS.get(model, landing_stages.PONTOONS.get(model))[0] * scale / 2
        out.append([model, round(float(bow[0]), 2), round(float(y), 2), round(float(-bow[1]), 2), round(float(compass(u)), 1), 0.0, round(scale, 3)])

    for s in table["stages"]:
        place(s["model"], s["m"], s["u"], s["y"], s["scale"])
        taken.append(landing_stages.outline(s))
        if s["gangway"]:
            g = s["gangway"]
            d = g["head"] - g["foot"]
            out.append([g["model"], round(float(g["foot"][0]), 2), round(float(g["foot"][2]) + LIP, 2), round(float(-g["foot"][1]), 2), round(float(compass(-d[:2])), 1),
                        round(float(np.degrees(np.arctan2(d[2], np.hypot(*d[:2])))), 1), round(g["scale"], 3)])
            if s["model"] == "boat_pontoon" and landing_stages.ABROAD[0] < s["m"][1] < landing_stages.ABROAD[1]:
                at = g["head"][:2] + d[:2] / np.hypot(*d[:2]) * landing_stages.BOARD
                out.append(["boat_board", round(float(at[0]), 2), round(float(g["head"][2] - landing_stages.OVER), 2), round(float(-at[1]), 2), out[-1][4], 0.0, 1.0])
    for s in table["ships"]:
        place(s["model"], s["m"], s["u"], s["y"], s["scale"])
        L, W = landing_stages.HULLS[s["model"]]
        taken.append(landing_stages.rectangle(s["m"], s["u"], L * s["scale"], W * s["scale"]))
    rnd = common_rng(5)
    for s in table["stages"]:
        m, u, W = s["m"], s["u"], s["size"][1]
        inner, what = -2100 < m[1] < 1100, rnd()
        if inner and ("Dock" in s["name"] or m[1] < -550 and what < 0.7):
            order = ["boat_hotel", "boat_tour", "boat_bkk"]
        else:                                                      # many pontoons are empty: which ones is a guess
            order = [] if what > (0.75 if inner else 0.3) else ["boat_tour", "boat_bkk"] if what < 0.5 and inner else ["boat_bkk"]
        for ship in order:
            length, width = landing_stages.HULLS[ship]
            c = m - landing_stages.landward(u) * (W / 2 + width / 2 + landing_stages.APART) + u * (rnd() - 0.5) * 6
            v = u if u[1] > 0 else -u                              # bow upstream
            box = landing_stages.rectangle(c, v, length + 2, width)
            if shapely.within(box, water) and not any(shapely.intersects(box, x) for x in taken):
                place(ship, c, v, s["y"])
                taken.append(box)
                break
    print("moored:", dict(collections.Counter(x[0] for x in out)))
    return out


def ships():
    """Only what lies at the quays, into the file that is there: python pack_traffic.py ships"""
    there = moored(landing_stages.Bank().river)
    size, _ = container.replace(OUT, OUT, {}, {"ships": there})
    print(f"{OUT}: {size / 1e6:.2f} MB, {len(there)} things at the quays")


CARS = ["car_small", "car_hatchback", "car_hatchback_old", "car_saloon", "car_estate", "car_suv", "car_suv_small", "car_van", "car_minibus", "car_electric", "car_oldtimer", "car_trabant", "car_taxi"]


def driving():
    """What the browser must know of the models that drive (props/car_*.bin): size, axles, places of the lamps.  Metres in the frame of the game: x to the left, y up, z to the front."""
    out = []
    for name in CARS:
        meta, a = container.read(common.DATA / "props" / f"{name}.bin")
        i, w = meta["info"], a["v0"].reshape(-1, 8)
        front, rear = (min(k[1] for k in i["wheels"]), max(k[1] for k in i["wheels"]))
        lamp = {}
        for which in ("head", "tail"):
            m = [p["name"] for p in meta["palette"]].index(which)
            q = w[(w[:, 6].astype(np.uint16) & 255) == m][:, :3] * meta["unit"]
            q = q[q[:, 0] > 0]
            lamp[which] = np.round(q.mean(0), 2).tolist()
        out.append({"name": name, "length": i["length"], "width": i["width"], "height": round(meta["max"][1], 2), "track": abs(i["wheels"][0][0]), "front": -front, "rear": rear, "r": i["wheels"][0][2], **lamp})
    return out


def common_rng(seed):
    r = np.random.default_rng(seed)
    return lambda: float(r.random())


# ----------------------------------------------------------------

def main():
    core = common.packed()                                         # wherever one can skate
    shapely.prepare(core)
    d = ground_roads.load()
    blocks = [b for b in d["blocks"] if wanted(b, core)]
    del d
    o = P.load("objects.pkl")
    codes = o["meta"]["codes"]["parked_car"]["kind"]
    sizes = np.array([k[:2] for k in codes] if isinstance(codes, dict) else [(4.5, 1.85)] * 40, float)
    cars = o["parked_car"]                                         # without those that pack_props.py leaves out for the buses: else a street with a bus seems too narrow, and its only lane for cars lies in the way of the bus
    cars = cars[~transit_room.Room().cars(np.column_stack([cars["e"], cars["n"]]).astype(float), np.zeros(len(cars)), cars["dir"].astype(float))]
    print(f"{len(o['parked_car']) - len(cars)} of {len(o['parked_car'])} parked cars stand where a tram or a bus drives and do not count")
    parked, transit, emptied = Parked(cars, sizes), Ways(CAR), 0.0
    for b in blocks:
        t = b["tags"]
        f = b["frame"] = Frame(b)
        b["rank"] = RANK[highway_class(t)]
        line = shapely.linestrings(f.p)
        b["met"] = transit.limits(f)                                 # what comes towards the lanes along the line and towards those against it
        laid = lanes(b, f, parked.room(f, line), b["met"])
        late = still_met(laid, b["met"])
        if max(late) > STILL_MET:                                  # cars park on both sides of a street in which trams or buses drive both ways: those on the side of the lane go
            other = lanes(b, f, parked.room(f, line, [x > STILL_MET for x in late]), b["met"])
            if max(still_met(other, b["met"])) < max(late) - 0.1:
                laid, emptied = other, emptied + b["length"]
        b["of"], b["ob"], b["wide"], b["nf"], b["nb"], b["narrow"], b["turns"], b["room"] = laid
        if oneway_back(t):
            b["nf"], b["nb"], b["of"], b["ob"] = 0, max(b["nf"], 1), 0.0, b["of"]
        q = f.xy(f.s, f.middle(f.s))
        b["mid"], b["nrm"] = q, f.n / np.maximum(np.hypot(*f.n.T), 1e-9)[:, None]
        reach = min(8.0, f.length / 2)
        ends = f.xy(np.array([0, reach, f.length - reach, f.length]), 0.0)
        b["d0"], b["d1"] = (v / max(np.hypot(*v), 1e-6) for v in (ends[1] - ends[0], ends[3] - ends[2]))
    one_direction(blocks)
    print(f"in {emptied:.0f} m of streets the cars that park on one side give way, or trams and buses would meet the cars that drive")
    print(f"{len(blocks)} blocks, {sum(b['length'] for b in blocks) / 1000:.0f} km, {sum(b['narrow'] for b in blocks)} too narrow for two cars; in {parked.closed} blocks parked cars left less than 2 m")
    # main streets first, then by place, so that neighbours are near each other in the file
    key = lambda b: (b["rank"] < MAIN, *(int(v // 512) for v in b["mid"][0][::-1]), b["tags"].get("name", ""), b["id"], b["s"][0])
    blocks.sort(key=key)
    raw = [(tuple(node_key(b["raw"][0])[0].tolist()), tuple(node_key(b["raw"][-1])[0].tolist())) for b in blocks]
    number_of = {}
    for pair in raw:
        for k in pair:
            number_of.setdefault(k, len(number_of))
    ends = [(number_of[a], number_of[b]) for a, b in raw]
    if len(number_of) > 65535 or len(blocks) > 65535:
        raise ValueError("too many blocks for 16 bits")
    print("rings without a way out: %d streets turned, %d lanes closed" % open_traps(blocks, ends))
    # room at the junctions
    arms = collections.defaultdict(list)
    for i, b in enumerate(blocks):
        arms[ends[i][0]].append((i, 0, b["d0"]))
        arms[ends[i][1]].append((i, 1, -b["d1"]))
    lanes_apart.part(blocks, lambda: room_at_junctions(blocks, arms), MEET)
    gap = room_at_junctions(blocks, arms)
    pulled = 0
    for i, b in enumerate(blocks):                                 # nobody waits on the rails
        for end, n, first, sign in ((1, b["nf"], b["of"], 1), (0, b["nb"], b["ob"], -1)):
            if n and len(arms[ends[i][end]]) > 1:
                far = transit.before_track(b["frame"], end, [first + sign * b["wide"] * k for k in range(n)])
                pulled += far > gap[i, end]
                gap[i, end] = max(gap[i, end], far)
    print(f"{pulled} ends of lanes pulled back before a track that crosses the street")
    # heights and simplified lines
    lines = [b["mid"] for b in blocks]
    hz = heights(blocks, lines)
    corners, count = [], []
    for b, q, (z, cross) in zip(blocks, lines, hz):
        k = simplify(np.column_stack([q, z * STEEP]), FLAT)
        if len(k) > 255:
            raise ValueError(f"block {b['id']} has {len(k)} corners")
        corners.append(np.column_stack([(q[k, 0] - ORIGIN[0]) / UNIT, (q[k, 1] - ORIGIN[1]) / UNIT, z[k] * 100 - 20000, cross[k] * 1000]))
        count.append(len(k))
    bp = P.to_i16(np.round(np.vstack(corners)), "corners")
    # lights, signs, crossings
    shp = np.array([shapely.linestrings(b["frame"].p) for b in blocks], object)
    tree = shapely.STRtree(shp)
    sig = o["signal"]
    cars = sig[sig["kind"] < 2]
    found = match(blocks, tree, shp, None, cars["e"], cars["n"], cars["dir"])
    stops = cKDTree(stop_lines())
    sg, moved = {}, 0
    for x, hit in zip(cars, found):
        if hit is None:
            continue
        i, against, s = hit
        f = blocks[i]["frame"]
        s += 0.5 * (1 if against else -1)
        for k in stops.query_ball_point(f.xy(s, 0.0), 16.0):       # the painted line, where there is one
            q = shapely.Point(stops.data[k])
            a = float(shapely.line_locate_point(shp[i], q))
            nrm = np.array([np.interp(a, f.s, f.n[:, 0]), np.interp(a, f.s, f.n[:, 1])])
            u = float((stops.data[k] - f.xy(a, 0.0)) @ nrm) - float(f.middle(a))
            if abs(u) < blocks[i]["w"] / 2 and (u > 0) == bool(against) or (abs(u) < blocks[i]["w"] / 2 and not (blocks[i]["nf"] and blocks[i]["nb"])):
                s, moved = a, moved + 1
                break
        sg.setdefault((i, against), []).append((float(np.clip(s, 0, f.length)), int(x["junction"]) * 2 + int(x["phase"])))
    rows = [(i >> 15, (i & 32767) * 2 + against, round(s * 10), j) for (i, against), v in sorted(sg.items()) for s, j in v]
    print(f"{len(cars)} lights for cars, {sum(h is not None for h in found)} belong to a lane, {moved} of them to a painted line")
    flags = np.array([(NARROW if b["narrow"] else 0) | (ROUNDABOUT if b["tags"].get("junction") in ("roundabout", "circular") else 0) | (DECK if b["storey"] == "deck" else 0) for b in blocks])
    lit = cKDTree(np.column_stack([sig["e"], sig["n"]]))
    where = np.array([np.concatenate([b["frame"].p[0], b["frame"].p[-1]]) for b in blocks])
    for end, bit in ((0, LIGHTS_START), (1, LIGHTS_END)):
        near = lit.query_ball_point(where[:, end * 2:end * 2 + 2], 26.0)
        flags |= np.array([bit if len(k) >= 3 and len(arms[ends[i][end]]) > 2 else 0 for i, k in enumerate(near)])
    sign = o["sign"]
    sign = sign[sign["kind"] < 2]                                  # stop, give way
    hits = match(blocks, tree, shp, None, sign["e"], sign["n"], sign["dir"])
    for h in hits:
        if h is not None:
            flags[h[0]] |= YIELD_BACK if h[1] else YIELD_FORWARD
    print(f"{len(sign)} stop and give-way signs, {sum(h is not None for h in hits)} belong to a lane")
    cr = o["crossing"]
    cr = cr[(cr["kind"] == 0) & (cr["signals"] == 0)]
    zb = []
    pts = shapely.points(cr["e"], cr["n"])
    a, k = tree.query_nearest(pts, max_distance=6.0, all_matches=False)
    for p, i in zip(a, k):
        s = float(shapely.line_locate_point(shp[i], pts[p]))
        zb.append((int(i), round(s * 10)))
    tl = []
    bit = {"left": 1, "sharp_left": 1, "slight_left": 1, "through": 2, "right": 4, "sharp_right": 4, "slight_right": 4, "merge_to_left": 2, "merge_to_right": 2, "reverse": 1}
    for i, b in enumerate(blocks):
        for against, v in enumerate(b["turns"]):
            if v and len(v) <= 5 and any(v):
                w = sum((sum({bit[x] for x in q if x in bit}) or 2) << 3 * j for j, q in enumerate(v))
                tl.append((i, against, w))
    ways = chains(blocks, ends)
    terrain = surface.shared()["terrain"]
    boats, ships = river(terrain)
    speed = [min(number(b["tags"].get("maxspeed"), SPEED[b["rank"]]) or SPEED[b["rank"]], 130) for b in blocks]
    bk = np.array([[c, b["rank"], v, b["nf"], b["nb"], fl, min(round(b["wide"] * 20), 255), round(g[0] * 5), round(g[1] * 5), min(round(b["w"] * 5), 255)] for c, b, v, fl, g in zip(count, blocks, speed, flags, gap)], np.uint8)
    li = np.column_stack([np.round((sig["e"] - LIGHT_ORIGIN[0]) / LIGHT_UNIT), np.round((sig["n"] - LIGHT_ORIGIN[1]) / LIGHT_UNIT), np.round(sig["dir"] % 360 / 360 * 65536) % 65536, sig["junction"].astype(int) * 16 + sig["kind"].astype(int) * 2 + sig["phase"]])
    order = np.lexsort((li[:, 0], li[:, 1] // 700))
    bw, table, at = [], {}, 0
    for name, w in boats.items():
        bw.append(np.column_stack([(w[:, 0] - ORIGIN[0]) / UNIT, (w[:, 1] - ORIGIN[1]) / UNIT, w[:, 2] * 100]))
        table[name] = [at, len(w)]
        at += len(w)
    meta = {"unit": UNIT, "origin": ORIGIN, "lightUnit": LIGHT_UNIT, "lightOrigin": LIGHT_ORIGIN, "nodes": len(number_of), "junctions": int(sig["junction"].max()) + 1,
            "routes": np.cumsum([0] + [len(w) for w in ways]).tolist(), "ways": table, "ships": ships, "cars": driving()}
    u16 = lambda a, k: P.to_u16(np.array(a).reshape(-1, k), "traffic")
    arrays = {"bn": (u16(ends, 2), "steps"), "bk": bk, "bo": (P.to_i16(np.round([[b["of"] * 100, b["ob"] * 100] for b in blocks]), "offsets"), "steps"), "bp": (bp, "steps"), "sg": u16(rows, 4), "tl": u16(tl, 3),
              "zb": u16(zb, 2), "li": (P.to_u16(li[order], "lights"), "steps"), "rt": (u16(np.concatenate(ways), 1), "steps"), "bw": (P.to_i16(np.round(np.vstack(bw)), "boats"), "steps")}
    size, _ = container.write(OUT, meta, arrays)
    print(f"{OUT}: {size / 1e6:.2f} MB, {len(bp)} corners, {len(number_of)} junctions, {len(ways)} long ways with {len(arrays['rt'][0])} blocks, {len(zb)} zebras, {len(tl)} blocks with arrows")
    print("speeds:", sorted(collections.Counter(speed).items(), key=lambda q: -q[1])[:8])


if __name__ == "__main__":
    ships() if sys.argv[1:] == ["ships"] else main()
