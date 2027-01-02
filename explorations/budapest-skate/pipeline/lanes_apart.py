"""Lanes of two streets that lie in each other, so that cars would meet head on: for pack_traffic.py.

The map gives each carriageway of a wide road a line and a number of lanes, and the lanes get their usual width.  Where the two carriageways lie closer together than that, their inner lanes cover the
same ground (Kerepesi út behind Keleti station: 46 m).  The direction with more lanes gives up its inner lane there; where both have only one, each moves towards its own kerb.
"""
import numpy as np
from scipy.spatial import cKDTree

STEP = 1.0                                                         # metres between the points of a lane that are compared
OPPOSITE = -0.8                                                    # cosine of the angle between two lanes on which cars meet
LEAST = 3                                                          # so many points must lie too near: two cars that pass each other at the very end of a lane do no harm
ASIDE = 0.8                                                        # metres that a single lane may move


def points(blocks, gap):
    """All lanes as points: -> position, direction of travel, block, against (0, 1), number of the lane from the kerb, height class"""
    xy, d, of = [], [], []
    for i, b in enumerate(blocks):
        f = b["frame"]
        s = np.arange(gap[i, 0] + 0.5, f.length - gap[i, 1] - 0.4, STEP)
        if not len(s):
            continue
        for against, n, first, sign in ((0, b["nf"], b["of"], 1), (1, b["nb"], b["ob"], -1)):
            for k in range(n):
                u = f.middle(s) + first + sign * k * b["wide"]
                p = f.xy(s, u)
                t = f.xy(s, 1.0) - f.xy(s, 0.0)
                xy.append(p)
                d.append(np.column_stack([t[:, 1], -t[:, 0]]) * sign)
                of.append(np.column_stack([np.full(len(s), v) for v in (i, against, k, b["storey"] == "deck")]))
    return np.vstack(xy), np.vstack(d), np.vstack(of)


def head_on(blocks, gap, near):
    """-> {(block, against, lane, other block, against, lane): metres}, the smaller block first"""
    xy, d, of = points(blocks, gap)
    a, b = cKDTree(xy).query_pairs(near, output_type="ndarray").T
    ok = (of[a, 0] != of[b, 0]) & (of[a, 3] == of[b, 3]) & ((d[a] * d[b]).sum(1) < OPPOSITE)
    a, b = a[ok], b[ok]
    swap = of[a, 0] > of[b, 0]
    a, b = np.where(swap, b, a), np.where(swap, a, b)
    pairs, where = np.unique(np.column_stack([of[a, :3], of[b, :3]]), axis=0, return_inverse=True)
    metres = np.zeros(len(pairs))
    for k in range(len(pairs)):
        metres[k] = len(np.unique(a[where.ravel() == k])) * STEP
    return {tuple(map(int, p)): m for p, m in zip(pairs, metres) if m >= LEAST}


def part(blocks, gaps, near):
    """Takes lanes away or moves them until none of two streets meet head on.  gaps(): metres kept free at the ends of all blocks, which depend on the lanes.  near: metres between two lanes that are too few"""
    given_up = moved = 0
    for _ in range(6):
        gap, left = gaps(), 0
        done = set()
        for (i, x, k, j, y, m), metres in sorted(head_on(blocks, gap, near).items(), key=lambda q: -q[1]):
            if (i, x) in done or (j, y) in done:
                continue
            n = [blocks[q]["nb" if w else "nf"] for q, w in ((i, x), (j, y))]
            pick = [(q, w) for q, w, c, lane in ((i, x, n[0], k), (j, y, n[1], m)) if c > 1 and lane == c - 1]                     # only the inner lane can go
            if pick:
                q, w = max(pick, key=lambda v: (blocks[v[0]]["nb" if v[1] else "nf"], -blocks[v[0]]["rank"], blocks[v[0]]["length"]))
                blocks[q]["nb" if w else "nf"] -= 1
                if blocks[q]["turns"][w]:
                    blocks[q]["turns"][w] = blocks[q]["turns"][w][:-1] or None
                given_up += 1
            else:
                for q, w in ((i, x), (j, y)):
                    b = blocks[q]
                    if abs(b.get("aside", [0.0, 0.0])[w]) >= ASIDE:
                        continue
                    b.setdefault("aside", [0.0, 0.0])[w] += ASIDE / 2
                    b["ob" if w else "of"] += ASIDE / 2 if w else -ASIDE / 2                 # towards the kerb: to the right of who drives there
                    moved += 1
                    left += 1
            done |= {(i, x), (j, y)}
            left += bool(pick)
        if not left:
            break
    rest = head_on(blocks, gaps(), near)
    print(f"lanes of two streets that met head on: {given_up} given up, {moved} times one moved by {ASIDE / 2} m; {sum(rest.values()):.0f} m in {len(rest)} places stay")
    return rest
