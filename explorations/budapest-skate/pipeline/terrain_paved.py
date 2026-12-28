"""Even pavements, quays and squares.  python terrain_paved.py [processes]  -> BUILD/terrain_paved.npz

The terrain is a grid of 8 m, with exact heights along the ways (strips.py).  Between and beside the ways the grid still counts: beside a slope, a quay or a cutting it is wrong by a metre or two
over its last 8 m, so pavements rose and fell with the slope behind them, cobbled banks and squares lay in waves.

Here all paved ground of a street space is one thin elastic plate on a grid of 2 m:
    it is cut at its outer edge, at houses and at walls that hold ground, so nothing beyond them bends it and the slope begins behind the pavement
    it is held to the present heights in the middle of every street, track and path
    near a carriageway it wants to be as high as the carriageway, further away as high as it is now; where the ground climbs faster than a street can, the present height counts for nothing
    it is cut round flights of stairs, which keep their slope; only their ends go with the pavement that they meet
    the ends of bridges keep their height where the paved ground around them lies on another level
    paved ground between a street and the river is one with the street up to its edge, with the paths on it: the heights measured there mix the quay with the water beside it
Beside the plate the old ground takes over within a few metres, and before the next way.

Such cures have moved the waves to other places before.  So the ways and pavements are measured afterwards, and around every place that became worse the ground stays as it was (TRIES).

The file holds for some cells of the terrain (8 m) the heights at 5 x 5 points; packlib.Terrain reads it.
Runs after terrain_level.py; everything that asks for heights must be packed again after it.
"""
import functools
import pickle
import sys
from multiprocessing import Pool

import numpy as np
import rasterio.features
import scipy.ndimage as nd
import shapely
from rasterio.transform import from_origin

import common
import ground_decks
import packlib as P
import terrain_lines
import terrain_solver
import terrain_waves

OUT = P.BUILD / P.PAVED_FILE
CELL = P.LEVEL_CELL                                                # metres between two points
ACROSS = round(P.REGION / CELL)
MARGIN = 40                                                        # points around a region; over them its heights pass into those of its neighbours
PAVED = ("road", "sidewalk", "plaza", "setts", "tram_paved", "parking", "concrete", "path", "bridge_deck")
# what is known about a point, and about the square between it, its eastern and its northern neighbour
PAVEMENT, OPEN, WET, MIDDLE, FOOT, FIXED, KNOWN = (1 << k for k in range(7))      # squares: paved, other ground, water; points: middle of a street or track, of a path, at a landmark; region that is packed
CUT_EAST, CUT_NORTH, WALL, INSIDE, RIVER, FLIGHT = (1 << k for k in range(7, 13))      # a wall crosses the line to the eastern or northern neighbour; a wall runs through the square; the point itself is paved; square of the Danube; point on stairs
GAP = 2                                                            # points: green strips twice as wide between two paved places belong to the street ...
GENTLE = 0.25                                                      # ... unless they climb faster than this
MIDDLES = {"rail": 2.0, "service": 1.8, "foot": 1.0}               # metres beside its middle line where a way has its exact height; streets: their half width without the pavement
PAVEMENT_WIDE = 2.0                                                # metres of pavement in the half width of a street (terrain_roads.half_width)
FOOTWAYS = ("footway", "path", "cycleway", "bridleway", "pedestrian")
NOT_HELD = ("corridor", "platform")
MEET, HEAD, ROUND = 1.8, 0.5, 1.5                                  # metres: stairs go with a correction of the pavement at their end as long as it is not larger; else that pavement lies on another level.  The same at the end
                                                                   # of a bridge, where the points of the grid as near as ROUND steps keep their height: under a footbridge the square lies some metres lower than the top of its stairs
# How strongly a point is held, compared with the stiffness of the plate: a wave of 6 m keeps half its height at 10, one of 12 m at 1, one of 40 m at 0.01
HOLD_FIXED, HOLD_MIDDLE, HOLD_FOOT, HOLD_NEAR, HOLD_FAR, HOLD_LEAST = 300.0, 30.0, 3.0, 0.03, 0.02, 1e-4
BESIDE, AWAY = 2, 8                                                # steps from the carriageway: up to the first a place is pavement, from the second on it is a square with a height of its own
BANK, BANK_REACH, BANK_RISE = 26.0, 20, 1.8                        # metres from the Danube, steps from the carriageway, metres above or below it: the paved ground of a quay.  The upper quay lies 2.5 m and more over the lower one
REACH = 12                                                         # steps to a street or path: what lies further from both keeps its height where it is steep
LEVEL, BREAK = 0.6, 0.30                                           # metres, rise over run: two ways that differ by both lie on two levels, with a wall or a bank between them ...
KEEP = 2                                                           # ... which stays as it is, with so many points on both sides of its middle
STREET_SLOPE, TOO_STEEP = 0.06, 0.20                               # rise over run at which the present height of a square begins to be doubted, and from which on it counts for nothing
STEPS, STEPS_AGAIN = 900, 300                                      # of the solver: from nothing, and from the result of the try before
FADE, FADE_MOST = 2.5, 8                                           # steps for each metre of correction over which the ground beside the plate returns to its old height, and their largest number
LEAST, TINY = 0.02, 0.005                                          # metres; cells with corrections below the first and points with corrections below the second stay as they are
TRIES = 4
WORSE, WORSE_BY = 0.12, 0.05                                       # metres: a wave so high that has grown by so much is a new one
STAY = 5                                                           # points around it that keep their old height
FOUR = ((0, 1), (0, -1), (1, 0), (-1, 0))
STEP_PRICE = 0.02                                                  # metres of climbing that a step on level ground counts for


LOW = np.array(P.regions()).min(0)
SIZE = tuple((np.array(P.regions()).max(0) - LOW + 1)[::-1] * ACROSS + 1)
HEIGHTS, CODES = P.BUILD / "terrain_paved_h.tmp", P.BUILD / "terrain_paved_c.tmp"


def city(path, kind, mode="r+"):
    """A value for each point of the city; the first one is the corner of the region LOW."""
    return np.memmap(path, kind, mode, shape=SIZE)


# ---- what lies where ----
@functools.lru_cache(maxsize=1)
def world():
    """Terrain without this step; middle lines of the ways with the width that has an exact height, True for footways; flights of stairs, half their width; walls that hold ground; ground of the
    landmarks; the Danube"""
    terrain = P.Terrain(paved=False)
    with open(common.BUILD / "terrain_cache" / "roads_z.pkl", "rb") as f:
        ways = [r for r in pickle.load(f).values() if len(r["xyz"]) > 1 and r["tags"].get("highway") not in NOT_HELD and r["tags"].get("railway") != "abandoned"]
    line = lambda r: shapely.LineString(r["xyz"][:, :2])
    stairs = [r for r in ways if r["tags"].get("highway") == "steps"]
    flights, half = np.array([line(r) for r in stairs], object), np.array([r["half"] for r in stairs])
    ways = [r for r in ways if r["tags"].get("highway") != "steps"]
    foot = np.array([r["tags"].get("highway") in FOOTWAYS for r in ways])
    kind = ["rail" if "railway" in r["tags"] else "foot" if f else "service" if r["half"] <= 2.5 else "street" for r, f in zip(ways, foot)]
    wide = np.array([MIDDLES.get(k, r["half"] - PAVEMENT_WIDE) for k, r in zip(kind, ways)])
    lines = np.array([line(r) for r in ways], object)
    walls = np.array([g for g, kind in terrain_lines.all_edges()[0] if kind in terrain_lines.CUTS], object)
    marks = np.array([p.buffer(P.Terrain.SLOPE) for p, _ in terrain.pads] + P.landmark_ground("cut"), object)
    with open(ground_decks.DECKS, "rb") as f:
        heads = np.array([w["line"][k][:2] for d in pickle.load(f)["deck"] for w in d["way"] for k, on in zip((0, -1), w["on_ground"]) if on], float)
    return terrain, (lines, wide, foot, shapely.STRtree(lines)), (flights, half, shapely.STRtree(flights), heads), (walls, shapely.STRtree(walls)), (marks, shapely.STRtree(marks)), terrain_lines.river()


def on_stairs(line, half):
    """The ground that belongs to a flight: from its foot to its top, and so wide that every place on it lies between points of the grid that belong to it"""
    return shapely.buffer(line, half + CELL, cap_style="flat")


def crossings(lines, e0, n0, k):
    """Bits CUT_EAST, CUT_NORTH, WALL in a grid of k x k points for lines that run through it"""
    out = np.zeros((k + 1, k + 1), np.uint16)                      # the last row and column take what runs outside
    for g in lines:
        c = shapely.get_coordinates(shapely.segmentize(g, CELL / 8))
        i, j = (np.clip(np.floor((c[:, a] - o) / CELL).astype(int), -1, k) for a, o in ((0, e0), (1, n0)))
        out[j, i] |= WALL
        for a, b, bit in ((i, j, CUT_NORTH), (j, i, CUT_EAST)):
            t = np.flatnonzero(a[1:] != a[:-1])                    # it crosses the line of points between two squares
            x, y = np.maximum(a[t], a[t + 1]), b[t]
            np.bitwise_or.at(out, (y, x) if bit == CUT_NORTH else (x, y), bit)
    return out[:k, :k]


def look(r):
    """Writes heights and codes of a region into the grids of the city."""
    from pack_ground import load_part
    (terrain, (lines, wide, foot, tree), (flights, half, ftree, _), (walls, wtree), (marks, mtree), river), part = world(), load_part(*r)
    e0, n0 = np.array(r) * P.REGION
    box = shapely.box(e0 - 20, n0 - 20, e0 + P.REGION + 20, n0 + P.REGION + 20)
    squares = from_origin(e0, n0 + P.REGION, CELL, CELL)
    points = from_origin(e0 - CELL / 2, n0 + P.REGION - CELL / 2, CELL, CELL)
    burn = lambda g, at, touched=False: rasterio.features.rasterize([(x, 1) for x in g], out_shape=(ACROSS, ACROSS), transform=at, all_touched=touched)[::-1] > 0 if len(g) else np.zeros((ACROSS, ACROSS), bool)
    ground = {k: [g for tail in ("", "_outside") for c, l in part.get("poly" + tail, {}).items() if (("water" if c == "water" else "paved" if c in PAVED else "open") == k) for g in l] for k in ("paved", "open", "water")}
    q = tree.query(box, predicate="intersects")
    near = lambda keep: shapely.buffer(lines[q][keep], wide[q][keep], quad_segs=3)
    stairs = ftree.query(box, predicate="intersects")
    code = np.full((ACROSS, ACROSS), KNOWN, np.uint16)
    for what, bit in ((burn(ground["paved"], squares, True), PAVEMENT), (burn(ground["paved"], points), INSIDE), (burn(ground["open"], squares), OPEN), (burn(ground["water"], squares), WET),
                      (burn([river] if river.intersects(box) else [], squares, True), RIVER), (burn(near(~foot[q]), points), MIDDLE),
                      (burn(near(foot[q]), points), FOOT), (burn(on_stairs(flights[stairs], half[stairs]), points), FLIGHT), (burn(marks[mtree.query(box, predicate="intersects")], points), FIXED)):
        code[what] |= bit
    code |= crossings(walls[wtree.query(box, predicate="intersects")], e0, n0, ACROSS)
    i, j = (np.array(r) - LOW) * ACROSS
    at = np.arange(ACROSS + 1) * CELL
    city(HEIGHTS, np.float32)[j:j + ACROSS + 1, i:i + ACROSS + 1] = terrain.height(*np.meshgrid(e0 + at, n0 + at))
    city(CODES, np.uint16)[j:j + ACROSS, i:i + ACROSS] = code


def window(r):
    """Heights and codes of a region with MARGIN points around it, and the place of its first point in the city"""
    i, j = (np.array(r) - LOW) * ACROSS - MARGIN
    k = ACROSS + 2 * MARGIN + 1
    a, b, c, d = max(j, 0), min(j + k, SIZE[0]), max(i, 0), min(i + k, SIZE[1])
    pad = ((a - j, j + k - b), (c - i, i + k - d))
    h, code = (np.pad(np.asarray(city(p, t, "r")[a:b, c:d]), pad) for p, t in ((HEIGHTS, np.float32), (CODES, np.uint16)))
    return h.astype(float), code, (j, i)


# ---- the plate ----
def shifted(a, dj, di, fill):
    """The value of the neighbour (dj, di) at each point"""
    out = np.full_like(a, fill)
    ny, nx = a.shape
    out[max(-dj, 0):ny - max(dj, 0), max(-di, 0):nx - max(di, 0)] = a[max(dj, 0):ny + min(dj, 0), max(di, 0):nx + min(di, 0)]
    return out


def links(squares, code):
    """(to the east, to the north): is each point joined to its neighbour?  They are when one of the two squares beside the line between them belongs to the area and no wall crosses it."""
    east = (squares | shifted(squares, -1, 0, False)) & (code & CUT_EAST == 0)
    north = (squares | shifted(squares, 0, -1, False)) & (code & CUT_NORTH == 0)
    east[:, -1] = north[-1] = False
    return east, north


def ways_out(joined):
    """For each of the four directions: is the line to that neighbour open?"""
    east, north = joined
    return {(0, 1): east, (0, -1): shifted(east, 0, -1, False), (1, 0): north, (-1, 0): shifted(north, -1, 0, False)}


def flood(start, value, joined, most, ground=None):
    """Spreads the values at the points `start` along the links -> steps to the start that a point belongs to (`most` + 1: none within reach), the value there.
    ground: heights; then a point belongs to the start from which one climbs least, so that the border between two of them lies in the middle of the steepest place between them."""
    steps, out, cost = np.where(start, 0, most + 1), np.where(start, value, 0.0), np.where(start, 0.0, np.inf)
    open_ = ways_out(joined)
    price = {d: STEP_PRICE if ground is None else STEP_PRICE + np.abs(shifted(ground, *d, 0.0) - ground) for d in FOUR}
    for _ in range(most):
        for d in FOUR:
            come = shifted(cost, *d, np.inf) + price[d]
            new = open_[d] & (come < cost - 1e-6) & (shifted(steps, *d, most + 1) < most)
            cost[new] = come[new]
            steps[new], out[new] = shifted(steps, *d, 0)[new] + 1, shifted(out, *d, 0.0)[new]
    return steps, out


def ramp(x, lo, hi):
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def street_space(h, code):
    """The squares of the plate: all paved ones and the green strips between them"""
    paved = (code & PAVEMENT > 0) & (code & WET == 0)
    dn, de = np.gradient(h, CELL)
    gentle = np.hypot(de, dn) < GENTLE
    closed = nd.binary_closing(np.pad(paved, GAP), np.ones((3, 3)), iterations=GAP)[GAP:-GAP, GAP:-GAP]
    return paved | closed & (code & OPEN > 0) & gentle


def ways_of(h, code, joined, on):
    """Points with a height that is known: (middles of streets, paths that run on a level of their own or away from the street)"""
    middle, foot = (code & MIDDLE > 0) & on, (code & FOOT > 0) & on
    steps, street = flood(middle, h, joined, BESIDE, h)
    other = np.abs(h - street) > np.maximum(LEVEL, BREAK * CELL * steps)
    return middle, foot & ((steps > BESIDE) | other) & ~middle


def quay(h, code, joined, middle):
    """Points of the paved ground between a street and the Danube, on the level of that street"""
    if not (code & RIVER).any():
        return np.zeros(h.shape, bool)
    river = nd.distance_transform_edt(code & RIVER == 0) * CELL
    steps, start = flood(middle, np.arange(h.size, dtype=float).reshape(h.shape), joined, BANK_REACH, h)
    start = start.astype(int)
    return (steps <= BANK_REACH) & (river < BANK) & (river < river.ravel()[start]) & (np.abs(h - h.ravel()[start]) < BANK_RISE)


def two_levels(h, squares, code, joined, known):
    """Points near a place where two ways lie higher or lower than each other, with a wall between them on the map or so steep a climb that there must be one.  The strips end there in straight slopes
    of 3 m, which a grid of 2 m would only turn into teeth: they stay as they are."""
    steps, value = flood(known, h, joined, REACH, h)
    out = np.zeros(h.shape, bool)
    for link, wall, d in zip(links(squares, np.zeros_like(code)), (CUT_EAST, CUT_NORTH), ((0, 1), (1, 0))):
        far, there = shifted(steps, *d, REACH + 1), shifted(value, *d, 0.0)
        rise = np.abs(there - value)
        jump = link & (steps <= REACH) & (far <= REACH) & (rise > LEVEL) & ((code & wall > 0) | (steps + far > 0) & (rise > BREAK * CELL * (steps + far + 1)))
        out |= jump | shifted(jump, *(-np.array(d)), False)
    return nd.binary_dilation(out, iterations=KEEP)


def wishes(h, code, joined, middle, path, bank, stay):
    """(height that each point wants, how strongly)"""
    steps, street = flood(middle, h, joined, BANK_REACH, h)
    dn, de = np.gradient(h, CELL)
    doubt = 1 - ramp(np.hypot(de, dn), STREET_SLOPE, TOO_STEEP)
    far = ramp(steps, BESIDE, AWAY)
    far = np.where(bank & (steps <= BANK_REACH), 0.0, far)
    want = np.where(steps <= BANK_REACH, (1 - far) * street + far * h, h)
    hold = HOLD_LEAST + (1 - far) * HOLD_NEAR + far * HOLD_FAR * doubt
    want, hold = np.where(path, h, want), np.where(path, HOLD_FOOT, hold)
    want, hold = np.where(middle, h, want), np.where(middle, HOLD_MIDDLE, hold)
    alone = (flood(middle | path, h, joined, REACH)[0] > REACH) & (doubt < 1)      # no way leads here and the ground is steep: nothing is known that would be better
    alone &= ~nd.binary_dilation(code & FLIGHT > 0, iterations=2)  # but beside stairs the terrain has their ridge, which is not the ground there
    kept = (code & FIXED > 0) | stay | alone | nd.binary_dilation(code & KNOWN == 0, iterations=2)
    return np.where(kept, h, want), np.where(kept, HOLD_FIXED, hold)


def corners(squares):
    return squares | shifted(squares, -1, 0, False) | shifted(squares, 0, -1, False) | shifted(squares, -1, -1, False)


def touching(points):
    """The squares that have one of these points as a corner"""
    return points | shifted(points, 0, 1, False) | shifted(points, 1, 0, False) | shifted(points, 1, 1, False)


def with_stairs(u, own, flights, heads):
    """Corrections on flights of stairs: each end goes with the pavement that it meets, the steps between them in proportion.  flights: [(line in steps of the grid, points that belong to it)],
    heads: [n, 2] ends of bridges in steps of the grid"""
    out = np.zeros(u.shape)
    for line, (j, i) in flights:
        c, meet = shapely.get_coordinates(shapely.line_interpolate_point(line, np.array([0, 0.1, 0.9, 1]) * line.length)), []
        for end, before in ((c[0], c[1]), (c[3], c[2])):
            x, y = np.rint(end + (end - before) / np.hypot(*(end - before)) * np.array([[1.0], [2.0]])).astype(int).T      # 2 and 4 m beyond the end
            there = (x >= 0) & (y >= 0) & (x < u.shape[1]) & (y < u.shape[0])
            v = u[y[there], x[there]][own[y[there], x[there]]]
            most = HEAD if len(heads) and np.hypot(*(heads - end).T).min() < 0.5 else MEET
            meet.append(v[0] if len(v) and abs(v[0]) < most else 0.0)
        t = shapely.line_locate_point(line, shapely.points(i, j), normalized=True)
        out[j, i] = meet[0] * (1 - t) + meet[1] * t
    return out


def at_bridges(u, heads, stairs):
    """The corrections u, but none at the ends of bridges that they would move by more than HEAD, and none where a bridge begins at the top of stairs: there only the strips are exact enough.
    stairs: points on flights"""
    for x, y in heads:
        i, j = int(x), int(y)
        if not (1 <= i < u.shape[1] - 2 and 1 <= j < u.shape[0] - 2):
            continue
        near = u[j - 1:j + 3, i - 1:i + 3]                         # a view
        a, b = x - i, y - j
        if stairs[j:j + 2, i:i + 2].any() or abs(near[1, 1] * (1 - a) * (1 - b) + near[1, 2] * a * (1 - b) + near[2, 1] * (1 - a) * b + near[2, 2] * a * b) > HEAD:
            near[np.hypot(np.arange(-1, 3) - a, np.arange(-1, 3)[:, None] - b) <= ROUND] = 0
    return u


def even(h, code, stay, start=None, flights=(), heads=()):
    """What is added to the heights h, at all points.  stay: points that keep their height, start: the result of a try before, near which the new one lies, flights, heads: as for with_stairs()"""
    squares = street_space(h, code) & ~touching(code & FLIGHT > 0)
    on = corners(squares) & (code & KNOWN > 0)
    if not on.any():
        return np.zeros(h.shape)
    joined = links(squares, code)
    middle, path = ways_of(h, code, joined, on)
    bank = quay(h, code, joined, middle)
    path &= ~bank
    leave = two_levels(h, squares, code, joined, middle | path)
    squares = squares & ~touching(leave)
    on, joined = corners(squares) & (code & KNOWN > 0), links(squares, code)
    east, north = joined
    # points behind a wall belong to squares of the pavement in front of it, but not to its plate
    own = on & (flood(on & ((code & INSIDE > 0) | middle | path), h, joined, 2)[0] <= 2)
    want, hold = wishes(h, code, joined, middle, path, bank, stay)
    xx, yy = east & shifted(east, 0, -1, False), north & shifted(north, -1, 0, False)
    xy = squares & (code & WALL == 0) & east & north & shifted(north, 0, 1, False) & shifted(east, 1, 0, False)
    # the unknown is the correction: the forces with which the present ground resists stand on the right side
    force = np.where(on, hold * (want - h), 0.0)
    bend = np.where(xx, shifted(h, 0, 1, 0) - 2 * h + shifted(h, 0, -1, 0), 0.0)
    force -= shifted(bend, 0, 1, 0) - 2 * bend + shifted(bend, 0, -1, 0)
    bend = np.where(yy, shifted(h, 1, 0, 0) - 2 * h + shifted(h, -1, 0, 0), 0.0)
    force -= shifted(bend, 1, 0, 0) - 2 * bend + shifted(bend, -1, 0, 0)
    twist = np.where(xy, h - shifted(h, 0, 1, 0) - shifted(h, 1, 0, 0) + shifted(h, 1, 1, 0), 0.0)
    force -= 2 * (twist - shifted(twist, 0, -1, 0) - shifted(twist, -1, 0, 0) + shifted(twist, -1, -1, 0))
    grid = lambda a: np.ascontiguousarray(a, np.float32)
    u, _ = terrain_solver.plate(grid(xx), grid(yy), grid(xy), grid(np.where(on, hold, 1.0)), 1.0, np.zeros((5, *h.shape), np.float32), grid(np.where(on, force, 0.0)),
                                grid(np.where(own, 0.0 if start is None else start, 0.0)), STEPS if start is None else STEPS_AGAIN)
    u = np.where(own, u, 0.0)
    held = (code & FLIGHT > 0) | (code & (MIDDLE | FOOT) > 0) & ~own
    u = at_bridges(u + beyond(h, code, squares, on, own, u, held) + with_stairs(u, own, flights, heads), heads, code & FLIGHT > 0)
    return np.where(stay | (code & FIXED > 0), 0.0, u)             # exactly: the strips are finer than the grid of 2 m


def beyond(h, code, squares, on, own, u, held):
    """The corrections beside the plate.  Its last squares reach over its edge: their outer corners are as high as the plate, so that it is even up to its edge.  From there the ground returns to
    its old height, but not across a wall, not into the water and not across a way or stairs beside the plate (held)."""
    everywhere = np.ones(h.shape, bool)
    steps, level = flood(own, h + u, (everywhere, everywhere), 2)
    outer = on & ~own & ~held & (steps <= 2)
    u = np.where(outer, level - h, u)
    done = own | outer
    east, north = links(code & WET == 0, code)
    steps, first = flood(done, u, (east & ~held & ~shifted(held, 0, 1, False), north & ~held & ~shifted(held, 1, 0, False)), FADE_MOST)
    reach = np.clip(FADE * np.abs(first), 2, FADE_MOST)
    return np.where(own, 0.0, np.where(outer, u, first * np.clip(1 - steps / (reach + 1), 0, 1)))


def share():
    """How much a region says about each point of its window: its neighbours say the rest"""
    x = np.arange(ACROSS + 2 * MARGIN + 1) - MARGIN
    s = ramp(np.minimum(x, ACROSS - x), -MARGIN, MARGIN)
    return (s[:, None] * s).astype(np.float32)


def stairs_near(r, shape):
    """The flights of stairs and the ends of bridges in the window of a region, as with_stairs() wants them"""
    lines, half, tree, heads = world()[2]
    corner = np.array(r) * P.REGION - MARGIN * CELL
    k = tree.query(shapely.box(*corner, *(corner + (np.array(shape[::-1]) - 1) * CELL)), predicate="intersects")
    grid = lambda g: shapely.transform(g, lambda c: (c - corner) / CELL)
    out = []
    for line, area in zip(grid(lines[k]), grid(on_stairs(lines[k], half[k]))):
        i, j = (np.arange(max(int(np.ceil(a)), 0), min(int(b), n - 1) + 1) for a, b, n in zip(area.bounds[:2], area.bounds[2:], shape[::-1]))
        i, j = (a.ravel() for a in np.meshgrid(i, j))
        inside = shapely.contains_xy(area, i, j)
        if line.length > 0 and inside.any():
            out.append((line, (j[inside], i[inside])))
    return out, (heads - corner) / CELL


def solved(job):
    r, places, start = job
    h, code, (j, i) = window(r)
    stay = np.zeros(h.shape, bool)
    if len(places):                                                # [n, 2] east and north of the places that must stay
        e0, n0 = np.array(r) * P.REGION - MARGIN * CELL
        a, b = np.rint((places[:, 1] - n0) / CELL).astype(int), np.rint((places[:, 0] - e0) / CELL).astype(int)
        inside = (a >= 0) & (b >= 0) & (a < h.shape[0]) & (b < h.shape[1])
        stay[a[inside], b[inside]] = True
        stay = nd.distance_transform_edt(~stay) <= STAY if inside.any() else stay
    return even(h, code, stay, start, *stairs_near(r, h.shape)).astype(np.float32)


# ---- the city ----
def joined_up(parts, r, w):
    """Corrections at the points of a region with its last row and column: mean of the regions around, each counts by share()"""
    total, weight = np.zeros((ACROSS + 1, ACROSS + 1)), np.full((ACROSS + 1, ACROSS + 1), 1e-9)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            u = parts.get((r[0] + di, r[1] + dj))
            if u is None:
                continue
            a, b = MARGIN - dj * ACROSS, MARGIN - di * ACROSS      # where the first point of this region lies in the window of the other one
            y0, y1, x0, x1 = max(a, 0), min(a + ACROSS + 1, u.shape[0]), max(b, 0), min(b + ACROSS + 1, u.shape[1])
            if y0 < y1 and x0 < x1:
                total[y0 - a:y1 - a, x0 - b:x1 - b] += (w * u)[y0:y1, x0:x1]
                weight[y0 - a:y1 - a, x0 - b:x1 - b] += w[y0:y1, x0:x1]
    return total / weight


def write(parts):
    """The file for packlib.Paved.  Cells where nothing changes are left out; the points that they share with the others keep their old height, so that no step arises."""
    k, T, w = round(P.Terrain.STEP / CELL), P.Terrain, share()
    many = ACROSS // k
    use, heights = np.zeros((SIZE[0] // k + 2, SIZE[1] // k + 2), bool), city(HEIGHTS, np.float32, "r")
    added = {r: joined_up(parts, r, w) for r in parts}
    for r, u in added.items():
        i, j = (np.array(r) - LOW) * many + 1
        big = np.abs(u) > LEAST
        use[j:j + many, i:i + many] = np.lib.stride_tricks.sliding_window_view(big, (k + 1, k + 1))[::k, ::k].any((2, 3))
    cells, z, on = [], [], []
    for r, u in added.items():
        i, j = (np.array(r) - LOW) * many + 1
        y, x = np.nonzero(use[j:j + many, i:i + many])
        if not len(y):
            continue
        a, b = (np.array(r) - LOW) * ACROSS
        h = np.asarray(heights[b:b + ACROSS + 1, a:a + ACROSS + 1])
        cut = lambda v: np.lib.stride_tricks.sliding_window_view(v, (k + 1, k + 1))[::k, ::k][y, x]
        near = [[use[j + y + dj, i + x + di] for di in (-1, 0, 1)] for dj in (-1, 0, 1)]
        free = cut(nd.binary_dilation(np.abs(u) > TINY)).copy()    # points with a height of their own: not where nothing changes (the strips are exact there) and not beside cells that are left out
        for dj, row in ((-1, 0), (0, slice(None)), (1, k)):
            for di, col in ((-1, 0), (0, slice(None)), (1, k)):
                free[(slice(None), row, col)] &= near[dj + 1][di + 1].reshape((-1,) + (1,) * (free[(slice(None), row, col)].ndim - 1))
        cells.append(np.column_stack([x + round((r[0] * P.REGION - T.E0) / T.STEP), y + round((r[1] * P.REGION - T.N0) / T.STEP)]))
        z.append((cut(h) + np.where(free, cut(u), 0)).astype(np.float32)), on.append(free)
    np.savez_compressed(OUT, cell=np.concatenate(cells).astype(np.int16), z=np.concatenate(z), on=np.concatenate(on))
    return sum(map(len, cells))


def ready(paved):
    global TERRAIN
    TERRAIN = P.Terrain(paved=paved)


def height_of(xy):
    return TERRAIN.height(*xy.T)


def waves(pool_size, places, line, paved):
    """Height of every place on a way over the mean of the places before and behind it"""
    parts = np.array_split(np.arange(len(places)), max(len(places) // terrain_waves.CHUNK, 1))
    with Pool(pool_size, ready, (paved,)) as pool:
        z = np.concatenate(pool.map(height_of, [places[p] for p in parts], chunksize=1))
    k, w, _ = terrain_waves.waves(z, line)
    out = np.zeros(len(places), np.float32)
    out[k] = np.abs(w)
    return out


def pavements():
    """(points [n, 2], number of the line) 1 m behind every kerb with a pavement, a metre apart, as terrain_waves.lines()"""
    with open(P.BUILD / "ground_cache" / "roads.pkl", "rb") as f:
        blocks = [b for b in pickle.load(f)["blocks"] if b["kind"] == "street" and b["storey"] == "ground"]
    xy, line, count = [], [], 0
    for b in blocks:
        q = np.arange(0, b["s"][-1], terrain_waves.STEP)
        for side, sign in (("L", 1), ("R", -1)):
            there = np.interp(q, b["s"], np.isfinite(b["p" + side])) > 0.99
            at = b["p"] + b["n"] * (sign * (b["k" + side] + 1.0))[:, None]
            xy.append(np.column_stack([np.interp(q, b["s"], at[:, i]) for i in (0, 1)])[there])
            line.append((count + np.cumsum(~there))[there])        # a new line begins behind each gap
            count += len(q) + 1
    return np.concatenate(xy), np.concatenate(line)


def main():
    many, regions = int(sys.argv[1]) if len(sys.argv) > 1 else 1, P.regions()
    for path, kind in ((HEIGHTS, np.float32), (CODES, np.uint16)):
        city(path, kind, "w+")
    OUT.unlink(missing_ok=True)
    terrain_solver.THREADS = 1
    with Pool(many) as pool:
        pool.map(look, regions, chunksize=2)
    (places, line, _), (beside, row) = terrain_waves.lines(), pavements()
    places, line = np.concatenate([places, beside]), np.concatenate([line, row + line[-1] + 1])
    known = np.isin((np.floor(places / P.REGION).astype(int) + 1000) @ [10000, 1], (np.array(regions) + 1000) @ [10000, 1])
    places, line = places[known], line[known]
    before, stay, new, parts = waves(many, places, line, False), np.zeros((0, 2)), np.zeros((0, 2)), {}
    for k in range(TRIES):
        near = lambda r, at: at[(np.abs(at - (np.array(r) + 0.5) * P.REGION) < P.REGION / 2 + (MARGIN + STAY) * CELL).all(1)]
        todo = [r for r in regions if not k or len(near(r, new))]
        with Pool(many) as pool:
            parts.update(zip(todo, pool.imap(solved, [(r, near(r, stay), parts.get(r)) for r in todo], chunksize=1)))
        n = write(parts)
        now = waves(many, places, line, True)
        worse = (now > WORSE) & (now > before + WORSE_BY)
        print(f"try {k + 1}: {len(todo)} regions; {n} cells of {P.Terrain.STEP:.0f} m; waves over {WORSE} m on ways and pavements at {(before > WORSE).sum()} places before, {(now > WORSE).sum()} now; {worse.sum()} new ones; {len(stay)} places held", flush=True)
        new = places[worse]
        stay = np.concatenate([stay, new])
    HEIGHTS.unlink(), CODES.unlink()


if __name__ == "__main__":
    main()
