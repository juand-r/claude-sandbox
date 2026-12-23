"""Smooth rail network.

OSM gives every track as a chain of nodes with an error of a decimetre or two. A tram that followed the raw chain would
twitch at each node. Here every track is replaced by the smoothest curve that stays within that error.

A `strand` is a track followed straight on through all switches and crossings. Strands are smoothed one by one. A branch
starts at the smoothed point of the strand it leaves, with the same direction, so switches have no kink.

An `edge` is the piece of a strand between two junctions. Edges are what the map matching and rails.pkl use, so a vehicle
runs exactly on the drawn rails.
"""
from collections import defaultdict

import numpy as np
from scipy.linalg import solveh_banded

import transit_osm
from transit_base import arc_length, cached, point_at

STEP = 1.0             # metres between the points of a smoothed strand
SMOOTHNESS = 1000.0    # weight of the change of curvature, see _smooth()
MAX_ERROR = 0.20       # metres; where the curve is further from a node, SMOOTHNESS is lowered around that node
MAX_CHORD_ERROR = 0.30 # the same for a point on a long straight line between two nodes
RELAX = (0.2, 12.0, 6) # factor for lowering it, metres around the node, number of rounds
STRAIGHTNESS = 0.01    # tiny weight of the curvature itself: two lone nodes give a straight line
CHORD_MIN = 14.0       # a longer gap between two nodes was drawn as a straight line and is meant so
CHORD_STEP = 3.0       # distance between the extra points on such a line
CHORD_WEIGHT = 0.25    # their weight, relative to a node
FIXED = 1e4            # weight of the conditions at the end of a branch, relative to a node
MAX_THROUGH = 50.0     # degrees; a sharper angle at a junction is not one continuous track
MAX_BRANCH = 40.0      # degrees; a vehicle can go from one edge to another below this angle
HEADING_BASE = 4.0     # metres over which the direction of a track at a junction is measured
MAX_TANGENT = 35.0     # degrees; a branch that leaves at a sharper angle is a traverser or a sketch: only its end is fixed


def _half_edges(ways):
    """node -> list of (way id, segment index, +1 if the segment leaves the node in way direction else -1).

    A segment that is mapped twice (same two nodes) is taken once.
    """
    at = defaultdict(list)
    seen = set()
    for w in ways.values():
        n = w["nodes"].tolist()
        for i in range(len(n) - 1):
            pair = (min(n[i], n[i + 1]), max(n[i], n[i + 1]))
            if pair in seen or n[i] == n[i + 1]:
                continue
            seen.add(pair)
            at[n[i]].append((w["id"], i, 1))
            at[n[i + 1]].append((w["id"], i, -1))
    return at


def _chains(ways, at):
    """Split the network at nodes where the number of incident segments is not two."""
    ends = {n for n, h in at.items() if len(h) != 2}
    done = set()
    chains = []

    def walk(node, way, seg, sign):
        nodes, spans = [node], []
        while True:
            done.add((way, seg))
            w = ways[way]
            node = int(w["nodes"][seg + 1] if sign > 0 else w["nodes"][seg])
            nodes.append(node)
            spans.append((way, seg, sign))
            if node in ends:
                break
            onward = [h for h in at[node] if (h[0], h[1]) != (way, seg)]
            way, seg, sign = onward[0]
            if (way, seg) in done:
                break
        chains.append(dict(nodes=np.array(nodes, np.int64), spans=spans))

    for n in sorted(ends):
        for way, seg, sign in at[n]:
            if (way, seg) not in done:
                walk(int(n), way, seg, sign)
    for n, half in at.items():  # closed loops without a junction
        for way, seg, sign in half:
            if (way, seg) not in done:
                walk(int(n), way, seg, sign)
    xy_of = {}
    for w in ways.values():
        xy_of.update(zip(w["nodes"].tolist(), map(tuple, w["xy"])))
    for c in chains:
        c["xy"] = np.array([xy_of[n] for n in c["nodes"].tolist()])
    return chains


def _heading_from(xy, base=HEADING_BASE):
    """Direction in which a polyline leaves its first point, measured over `base` metres."""
    s = arc_length(xy)
    d = point_at(xy, s, [min(base, s[-1])])[0] - xy[0]
    return np.arctan2(d[1], d[0])


def _deflection(h1, h2):
    """Angle in degrees by which a vehicle turns when it arrives over a track leaving at h1 and goes on at h2."""
    return abs((np.degrees(h2 - (h1 + np.pi)) + 180.0) % 360.0 - 180.0)


def _junctions(chains):
    """node -> list of (chain index, end) with end 0 = first node, 1 = last node."""
    at = defaultdict(list)
    for i, c in enumerate(chains):
        at[int(c["nodes"][0])].append((i, 0))
        at[int(c["nodes"][-1])].append((i, 1))
    return at


def _end_heading(chain, end):
    return _heading_from(chain["xy"] if end == 0 else chain["xy"][::-1])


def _pair_through(chains, at, rank):
    """At each junction join the two ends that continue each other best. Returns (chain, end) -> (chain, end)."""
    partner = {}
    for node, ends in at.items():
        if len(ends) < 2:
            continue
        head = {e: _end_heading(chains[e[0]], e[1]) for e in ends}
        options = []
        for i, a in enumerate(ends):
            for b in ends[i + 1:]:
                angle = _deflection(head[a], head[b])
                if angle < MAX_THROUGH:
                    # Prefer the running track over a crossover when the angles are about the same.
                    options.append((angle + 4.0 * (rank[a[0]] + rank[b[0]]), a, b))
        used = set()
        for _, a, b in sorted(options):
            if a not in used and b not in used:
                partner[a], partner[b] = b, a
                used |= {a, b}
    return partner


def _strands(chains, partner):
    """List of [(chain, forward)], each a track followed straight through its junctions."""
    seen = set()
    out = []

    def extend(chain, forward):
        path = []
        while chain not in seen:
            seen.add(chain)
            path.append((chain, forward))
            nxt = partner.get((chain, 1 if forward else 0))
            if nxt is None:
                break
            chain, forward = nxt[0], nxt[1] == 0
        return path

    order = sorted(range(len(chains)), key=lambda i: -arc_length(chains[i]["xy"])[-1])
    for i in order:
        if i in seen:
            continue
        ahead = extend(i, True)
        nxt = partner.get((i, 0))
        back = extend(nxt[0], nxt[1] == 0) if nxt is not None and nxt[0] not in seen else []
        out.append([(c, not f) for c, f in reversed(back)] + ahead)
    return out


def _smooth(xy, start=None, end=None):
    """Smooth curve near the polyline xy.

    start and end are None or (point, unit direction along the curve). Returns the dense curve P, the parameter of each
    node in units of points, and the distance of the curve from each node.
    """
    s = arc_length(xy)
    n = max(4, int(round(s[-1] / STEP)))
    h = s[-1] / n
    chord = [q for k in np.flatnonzero(np.diff(s) > CHORD_MIN)
             for q in np.arange(s[k] + CHORD_MIN / 2, s[k + 1] - CHORD_MIN / 2 + 1e-6, CHORD_STEP)]
    u = np.concatenate((s, chord)) / h
    target = np.concatenate((xy, point_at(xy, s, chord))) if chord else xy
    weight = np.concatenate((np.ones(len(s)), np.full(len(chord), CHORD_WEIGHT)))
    limit = np.concatenate((np.full(len(s), MAX_ERROR), np.full(len(chord), MAX_CHORD_ERROR)))

    strength = np.full(n - 2, float(SMOOTHNESS))
    factor, reach, rounds = RELAX
    for _ in range(rounds):
        p = _solve(u, target, weight, h, strength, start, end)
        i = np.arange(len(p))
        err = np.hypot(np.interp(u, i, p[:, 0]) - target[:, 0], np.interp(u, i, p[:, 1]) - target[:, 1])
        bad = u[err > limit]
        if not len(bad):
            break
        near = np.abs(np.arange(n - 2)[:, None] + 1.5 - bad[None, :]).min(1) < reach / h
        strength[near] *= factor
    return p, u[:len(s)], err[:len(s)]


def _solve(u, target, weight, h, strength, start, end):
    """Least squares for one strand.

    Minimises, over points P at distances h, weight * |P(u) - target|^2 plus `strength` (one value per third difference)
    times the squared change of curvature. A constant curvature costs nothing, so curves are not flattened.
    """
    n = len(strength) + 2
    m = n + 1
    ab = np.zeros((4, m))  # upper banded form, bandwidth 3
    rhs = np.zeros((m, 2))

    j = np.minimum(u.astype(int), n - 1)
    f = u - j
    np.add.at(ab[3], j, weight * (1 - f) ** 2)
    np.add.at(ab[3], j + 1, weight * f ** 2)
    np.add.at(ab[2], j + 1, weight * f * (1 - f))
    np.add.at(rhs, j, (weight * (1 - f))[:, None] * target)
    np.add.at(rhs, j + 1, (weight * f)[:, None] * target)
    for cond, first, second, sign in ((start, 0, 1, 1), (end, n, n - 1, -1)):
        if cond is not None:
            point, direction = cond
            fixed = [(first, point)] if direction is None else [(first, point), (second, point + sign * h * direction)]
            for idx, where in fixed:
                ab[3, idx] += FIXED
                rhs[idx] += FIXED * where

    # n-th difference / h^n is the n-th derivative; a sum over points times h is an integral along the track.
    for diff, lam in ((np.array([-1.0, 3.0, -3.0, 1.0]), strength / h ** 5),
                      (np.array([1.0, -2.0, 1.0]), STRAIGHTNESS / h ** 3)):
        r = len(diff)
        for a in range(r):
            for b in range(a, r):
                ab[3 - (b - a), b:b + m - r + 1] += lam * diff[a] * diff[b]
    return solveh_banded(ab, rhs)


def _tangent(p, u):
    """Unit direction of the dense curve p at parameter u."""
    a, b = max(0.0, u - 1.0), min(len(p) - 1.0, u + 1.0)
    k = np.arange(len(p))
    d = np.array([np.interp(b, k, p[:, 0]) - np.interp(a, k, p[:, 0]), np.interp(b, k, p[:, 1]) - np.interp(a, k, p[:, 1])])
    return d / np.hypot(*d)


def _at(p, u):
    k = np.arange(len(p))
    return np.array([np.interp(u, k, p[:, 0]), np.interp(u, k, p[:, 1])])


def build(ways, crossing_nodes, rank_of=lambda tags: 1 if "service" in tags else 0):
    """Smoothed network of OSM ways. crossing_nodes: node ids where tracks cross without a switch.

    Returns dict:
      edges: list of dict(a, b: end node ids, xy: smooth points [n, 2], spans: [(way id, from, to)] in metres along xy,
             nodes: OSM node ids, node_s: their distance along xy, node_err: how far the curve is from them)
      links: (edge, end) -> list of (edge, end): where a vehicle that leaves over this end can go on.
    """
    at_node = _half_edges(ways)
    chains = _chains(ways, at_node)
    rank = [max(rank_of(ways[w]["tags"]) for w, _, _ in c["spans"]) for c in chains]
    at = _junctions(chains)
    partner = _pair_through(chains, at, rank)
    strands = _strands(chains, partner)

    fixed = {}  # junction node -> (point, direction) on the strand that was smoothed first
    edges = [None] * len(chains)
    # A strand has to wait until the strands it branches from are done.
    ends_of = {}
    through = defaultdict(set)
    for k, st in enumerate(strands):
        nodes = [int(chains[c]["nodes"][0 if f else -1]) for c, f in st] + [int(chains[st[-1][0]]["nodes"][-1 if st[-1][1] else 0])]
        ends_of[k] = (nodes[0], nodes[-1])
        for n in nodes[1:-1]:
            through[n].add(k)
    order = sorted(range(len(strands)), key=lambda k: -sum(arc_length(chains[c]["xy"])[-1] for c, _ in strands[k]))
    pending = list(order)
    done = set()
    while pending:
        ready = [k for k in pending if all(not (through[n] - {k}) - done for n in ends_of[k])]
        if not ready:  # two strands that branch from each other: take the longest as it is
            ready = pending[:1]
        for k in ready:
            _smooth_strand(k, strands[k], chains, ends_of[k], through, fixed, edges)
            done.add(k)
        pending = [k for k in pending if k not in done]

    for e in edges:  # edges that meet share the point exactly
        e["xy"][0], e["xy"][-1] = fixed[e["a"]][0], fixed[e["b"]][0]
    links = _links(edges, at, partner, crossing_nodes)
    return dict(edges=edges, links=links)


def _smooth_strand(k, strand, chains, ends, through, fixed, edges):
    pieces, index = [], [0]
    for c, f in strand:
        xy = chains[c]["xy"] if f else chains[c]["xy"][::-1]
        pieces.append(xy if not pieces else xy[1:])
        index.append(index[-1] + len(xy) - 1)
    xy = np.concatenate(pieces)

    def condition(node, inner, sign):
        """Point and direction at an end that lies on another strand."""
        if node not in fixed or not (through[node] - {k}):
            return None
        p, d = fixed[node]
        own = inner - p
        cos = d @ own / np.hypot(*own)
        if abs(cos) < np.cos(np.radians(MAX_TANGENT)):
            return p, None
        return p, d * np.sign(cos) * sign  # away from the junction, on the side where the branch goes

    s = arc_length(xy)
    probe = min(HEADING_BASE, s[-1] / 2)
    start = condition(ends[0], point_at(xy, s, [probe])[0], 1)
    end = condition(ends[1], point_at(xy, s, [s[-1] - probe])[0], -1)
    p, u, err = _smooth(xy, start, end)

    for (c, f), i0, i1 in zip(strand, index[:-1], index[1:]):
        for i in (i0, i1):
            node = int((chains[c]["nodes"] if f else chains[c]["nodes"][::-1])[0 if i == i0 else -1])
            if node not in fixed:
                fixed[node] = (_at(p, u[i]), _tangent(p, u[i]))
        ua, ub = u[i0], u[i1]
        inner = np.arange(int(np.floor(ua)) + 1, int(np.ceil(ub)))
        inner = inner[(inner - ua > 0.2) & (ub - inner > 0.2)]
        q = np.concatenate(([ua], inner, [ub]))
        pts = np.column_stack((np.interp(q, np.arange(len(p)), p[:, 0]), np.interp(q, np.arange(len(p)), p[:, 1])))
        sp = arc_length(pts)
        node_s = np.interp(u[i0:i1 + 1], q, sp)
        node_err = err[i0:i1 + 1]
        nodes, spans = chains[c]["nodes"], chains[c]["spans"]
        if not f:
            pts, node_s, node_err = pts[::-1], (sp[-1] - node_s)[::-1], node_err[::-1]
        merged = []
        for (way, _, sign), a, b in zip(spans, node_s[:-1], node_s[1:]):
            if merged and merged[-1][0] == way:
                merged[-1][2] = float(b)
            else:
                merged.append([way, float(a), float(b), sign])
        edges[c] = dict(a=int(nodes[0]), b=int(nodes[-1]), xy=pts, spans=[tuple(m) for m in merged], nodes=nodes,
                        node_s=node_s, node_err=node_err)


def _links(edges, at, partner, crossing_nodes):
    links = defaultdict(list)
    for node, ends in at.items():
        head = {e: _heading_from(edges[e[0]]["xy"] if e[1] == 0 else edges[e[0]]["xy"][::-1]) for e in ends}
        for a in ends:
            for b in ends:
                if a == b:
                    continue
                through = partner.get(a) == b
                if through or (node not in crossing_nodes and _deflection(head[a], head[b]) < MAX_BRANCH):
                    links[a].append(b)
    return dict(links)


ACTIVE = {"tram", "light_rail", "rail", "narrow_gauge", "subway", "funicular"}


def rail_network(force=False):
    def make():
        osm = transit_osm.rails()
        ways = {i: w for i, w in osm["ways"].items()}
        crossings = {i for i, n in osm["nodes"].items() if n["tags"].get("railway") == "railway_crossing"
                     and "switch" not in n["tags"].get("railway:switch", "")}
        net = build(ways, crossings)
        net["tags"] = {i: w["tags"] for i, w in ways.items()}
        return net
    return cached("rail_net", make, force)


if __name__ == "__main__":
    net = rail_network(force=True)
    err = np.concatenate([e["node_err"] for e in net["edges"]])
    length = sum(arc_length(e["xy"])[-1] for e in net["edges"])
    print(len(net["edges"]), "edges", round(length / 1000, 1), "km; distance from OSM nodes, metres: median %.3f p95 %.3f p99 %.3f max %.2f"
          % (*np.percentile(err, [50, 95, 99]), err.max()))
