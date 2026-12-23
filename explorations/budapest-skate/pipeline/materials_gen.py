"""Surfaces that no library has: made from their real shapes and sizes, with the grain of real scans on top.

Every function takes the entry of the table and scan() of materials_layers, and returns a layer (see materials_lib).  Shapes are computed at four times the
final size and then averaged.  Lengths are in metres; x to the right, y up.
"""
import cv2
import numpy as np

from materials_lib import N, blur, cavity, from_slopes, grow, hexa, look_up, lum, mix, noise, ramp, rough_noise, shrink, slopes, to_slopes

FINE = 4 * N
STEEPEST = 3.0                                                     # slopes above this are the sides of steps; a texel shows them as a tilt of at most 70 degrees


def _places(metres, n=FINE):
    x = (np.arange(n, dtype=np.float32) + 0.5) / n * metres
    return np.meshgrid(x, x[::-1])


def _relief(h, metres, extra=(0.0, 0.0)):
    """Height at the fine size -> normal, height, ao at the final size.  extra: slopes of a finer grain (final size)."""
    gx, gy = [shrink(np.clip(g, -STEEPEST, STEEPEST), N) for g in slopes(h, metres)]
    height = shrink(h, N)
    return {"normal": from_slopes(gx + extra[0], gy + extra[1]), "height": height, "ao": cavity(height, metres)}


def _detail(source, metres, scan, repeats=1):
    """Brightness (mean 1) and slopes of a scan, for use as grain."""
    m = scan(source, metres / repeats)
    grey = lum(m["albedo"])
    grey = grey / np.maximum(blur(grey, 40), 1e-3)
    gx, gy = to_slopes(m["normal"])
    if repeats > 1:
        grey, gx, gy = [np.tile(shrink(a, N // repeats), (repeats, repeats)) for a in (grey, gx, gy)]
    return grey, gx, gy


# ---- roofs of flat tiles with round ends ("hodfarku") ----
TILES_ACROSS, TILES_UP = 12, 14                                    # tiles of 18 cm on 2.16 m; rows every 15.4 cm: each tile of 38 cm lies on two others
TILE_END = 0.062                                                   # height of the rounded end
TILE_THICK = 0.014
TILE_GAP = 0.003


def _flat_tiles(metres, seed, loose):
    """The top tile at every point.  loose: 1 = laid by hand a century ago, 0 = exactly on the grid.

    Returns u (-1..1 across the tile), v (metres above its lower end), distance to its outline, height, and the number of the tile."""
    x, y = _places(metres)
    w, gauge = metres / TILES_ACROSS, metres / TILES_UP
    r = np.random.default_rng(seed)
    move = r.normal(size=(5, TILES_UP, TILES_ACROSS)).astype(np.float32) * loose
    out = {k: np.zeros_like(x) for k in ("u", "v", "edge", "height")}
    tile, open_ = np.zeros(x.shape, np.int32), np.ones(x.shape, bool)
    for down in (0, 1, 2, 3):                                      # from the uppermost row that can reach here to those below it
        row = np.floor(y / gauge + 0.12).astype(np.int32) - down
        shift = 0.5 * (row % 2)
        col = np.floor(x / w - shift).astype(np.int32)
        i, j = row % TILES_UP, col % TILES_ACROSS
        dx, dy, turn = move[0][i, j] * 0.0012, move[1][i, j] * 0.0028, move[2][i, j] * 0.008
        px, py = x - (col + 0.5 + shift) * w - dx, y - row * gauge - dy
        px, py = px + turn * py, py - turn * px
        u = px / (w / 2)
        side = w / 2 - TILE_GAP / 2 - np.abs(px)
        end = TILE_END * (1 - np.sqrt(np.clip(1 - u * u, 0, 1)))
        steep = TILE_END * np.abs(u) / np.sqrt(np.clip(1 - u * u, 0.02, 1)) / (w / 2)
        d = np.minimum(side, (py - end) / np.sqrt(1 + steep ** 2))
        here = open_ & (d > 0)
        lie = TILE_THICK * (-py / gauge) + move[3][i, j] * 0.0011 + move[4][i, j] * 0.0010 * u + 0.0016 * (1 - u * u)
        rim = 0.004
        lie = lie - rim * (1 - np.sqrt(np.clip(1 - np.clip(1 - d / rim, 0, 1) ** 2, 0, 1)))
        for k, a in (("u", u), ("v", py), ("edge", d), ("height", lie)):
            out[k] = np.where(here, a, out[k])
        tile = np.where(here, i * TILES_ACROSS + j, tile)
        open_ &= ~here
    out["height"] = np.where(open_, -2.2 * TILE_THICK, out["height"])
    return out, tile, open_


def _per_tile(tile, seed, count=TILES_ACROSS * TILES_UP):
    return np.random.default_rng(seed).normal(size=count).astype(np.float32)[tile]


def _clay_roof(e, seed, loose, colours, dirtier, lichen, moss):
    """colours: usual, burnt, pale, soot."""
    t, tile, gap = _flat_tiles(e.size, seed, loose)
    grain = rough_noise(seed + 1, 24, 1000, 0.35, n=FINE)
    drawn = rough_noise(seed + 2, 8, 700, 0.5, stretch=0.12, n=FINE)                             # lines from pulling the clay out of the mould
    cloud = rough_noise(seed + 3, 5, 200, 0.6, n=FINE)
    h = t["height"] + 0.00022 * drawn + 0.00016 * grain
    clay, burnt, pale, soot = [hexa(c) for c in colours]
    kind = _per_tile(tile, seed + 4)
    c = mix(np.broadcast_to(clay, h.shape + (3,)), burnt, ramp(kind, 0.3, 1.6))
    c = mix(c, pale, ramp(-kind, 0.8, 2.2) * 0.55)
    c = c * np.exp(0.13 * np.clip(_per_tile(tile, seed + 5), -1.8, 1.5) + 0.10 * grain + 0.07 * drawn)[..., None]
    v = np.clip(t["v"] / 0.154, 0, 1.4)
    drip = np.exp(-(t["u"] / 0.30) ** 2) * ramp(v, 0.0, 1.0)                                     # water from the joint above runs down the middle
    dirt = np.clip(0.30 * ramp(1 - v, 0.55, 1.0) + 0.28 * drip + 0.20 * cloud + 0.16 * _per_tile(tile, seed + 6) - 0.02 + dirtier, 0, 0.72)
    c = mix(c, soot, dirt)
    c = mix(c, soot * 0.6, (1 - ramp(t["edge"], 0.0, 0.006)) * 0.55)
    spots = ramp(rough_noise(seed + 7, 60, 420, 0.1, n=FINE) + 0.5 * cloud, 2.25 - lichen, 2.7 - lichen) * ramp(t["edge"], 0.002, 0.008)
    c = mix(c, mix(np.broadcast_to(hexa("#a39d86"), h.shape + (3,)), hexa("#8d8a55"), ramp(rough_noise(seed + 8, 30, 90, 0.2, n=FINE), 0.4, 1.2)), spots * 0.75)
    h = h + 0.0006 * spots
    if moss:                                                       # cushions along the lower edges and in the joints
        near = np.exp(-np.maximum(t["edge"], 0) / 0.012)
        wet = ramp(1.1 * near + 0.45 * cloud + 0.30 * rough_noise(seed + 9, 40, 300, 0.2, n=FINE) + 0.3 * _per_tile(tile, seed + 10), 1.75 - moss, 2.05 - moss)
        c = mix(c, hexa("#4c5230") * np.exp(0.25 * grain)[..., None], wet * 0.9)
        h = h + 0.004 * wet
    c = np.where(gap[..., None], soot * 0.35, c)
    out = _relief(h, e.size)
    out["albedo"] = shrink(np.maximum(c, 1e-4).astype(np.float32), N)
    out["rough"] = shrink(np.clip(0.86 - 0.10 * dirt + 0.03 * grain, 0, 1), N)
    return out


def roof_beaver(e, scan):
    return _clay_roof(e, 111, 1.0, ("#a4553b", "#7a3f31", "#b9775a", "#352b27"), 0.0, 0.0, 0.0)


def roof_old(e, scan):
    return _clay_roof(e, 131, 1.9, ("#7d5040", "#54392f", "#94705a", "#2e2a27"), 0.08, 0.75, 0.35)


def roof_zsolnay(e, scan):
    """Glazed tiles on an exact grid, so that the game can work out which tile a point belongs to and give it a colour of the pattern."""
    t, tile, gap = _flat_tiles(e.size, 21, 0.0)
    r1, r2, r3 = [_per_tile(tile, s) for s in (22, 23, 24)]
    flow = rough_noise(25, 6, 90, 0.9, stretch=0.4, n=FINE)
    pits = ramp(rough_noise(26, 150, 700, 0.0, n=FINE), 3.1, 3.6)
    h = t["height"] + 0.0004 * flow + 0.0009 * r1 * t["u"] + 0.0007 * r2 * (t["v"] / 0.077 - 1) - 0.0008 * pits
    rim = ramp(t["edge"], 0.0, 0.009)
    pool = np.exp(-np.maximum(t["edge"] - 0.006, 0) / 0.010) * ramp(0.05 - t["v"], -0.02, 0.05)      # glaze collects above the lower edge
    c = np.exp(0.075 * r3 + 0.06 * flow - 0.30 * pool) * (0.62 + 0.38 * rim) * (1 - 0.55 * pits)
    c = np.where(gap, 0.06, c)
    out = _relief(h, e.size)
    out["albedo"] = np.repeat(shrink(np.maximum(c, 0.02).astype(np.float32), N)[..., None], 3, 2)
    out["rough"] = shrink(np.clip(0.16 + 0.03 * np.abs(flow) + 0.5 * (1 - rim) + 0.4 * pits + np.where(gap, 0.6, 0), 0, 1).astype(np.float32), N)
    return out


# ---- sheet metal with standing seams ----
SHEETS = 4                                                         # sheets of 60 cm on 2.4 m
SEAM_HIGH, SEAM_WIDE = 0.022, 0.010


def _sheets(metres, seed):
    """Height of the roof, distance to the nearest standing seam, distance below the cross fold of the sheet (0..metres), number of the sheet."""
    x, y = _places(metres)
    w = metres / SHEETS
    r = np.random.default_rng(seed)
    k = np.floor(x / w).astype(np.int32)
    d = np.minimum(x - k * w, (k + 1) * w - x)
    fold = (r.permutation(SHEETS) + 0.5 + r.uniform(-0.2, 0.2, SHEETS)) / SHEETS * metres
    below = np.mod(fold[k] - y, metres)
    seam = SEAM_HIGH * (1 - ramp(d, SEAM_WIDE * 0.45, SEAM_WIDE * 1.25))
    waves = blur(noise(seed + 1, 7, 5, FINE), 6) * 0.0016 * ramp(d, 0.0, 0.10)       # thin sheet never lies flat
    lock = 0.0022 * (1 - ramp(below, 0.0, 0.004)) + 0.0022 * ramp(below, metres - 0.034, metres - 0.030)
    return seam + waves + lock, d, below, k


def _seams(e, scan, seed, light, dark, stain, rough):
    h, d, below, k = _sheets(e.size, seed)
    grey, gx, gy = _detail("acg:Metal055A", e.size, scan)
    grey = grow(np.clip(grey, 0.5, 1.6), FINE)
    cloud = rough_noise(seed + 2, 4, 60, 0.7, stretch=0.35, n=FINE)
    fine = rough_noise(seed + 3, 30, 900, 0.3, stretch=0.5, n=FINE)
    own = np.random.default_rng(seed + 4).normal(size=SHEETS)[k]
    t = np.clip(0.5 + 1.5 * (grey - 1) + 0.13 * cloud + 0.07 * fine + 0.10 * own, 0, 1)
    c = mix(np.broadcast_to(dark, h.shape + (3,)), light, t)
    run = np.exp(-below / 0.35) * (0.5 + 0.5 * np.clip(rough_noise(seed + 5, 20, 300, 0.3, stretch=0.06, n=FINE), -1, 1))        # streaks below a fold
    side = np.exp(-d / 0.022)
    c = mix(c, stain, np.clip(0.55 * run + 0.42 * side, 0, 0.8))
    out = _relief(h, e.size, (gx * 0.6, gy * 0.6))
    out["albedo"] = shrink(np.maximum(c, 1e-4).astype(np.float32), N)
    out["rough"] = shrink(np.clip(rough + 0.16 * (t - 0.5) + 0.12 * run + 0.02 * fine, 0.1, 1).astype(np.float32), N)
    return out


def seams_copper(e, scan):
    return _seams(e, scan, 31, hexa("#84b09c"), hexa("#56796b"), hexa("#4a564b"), 0.66)


def seams_zinc(e, scan):
    return _seams(e, scan, 41, hexa("#93989a"), hexa("#6a6f72"), hexa("#55585a"), 0.48)


WAVES = 16                                                         # waves of 76 mm on 1.216 m, 18 mm deep


def corrugated(e, scan):
    x, y = _places(e.size)
    pitch = e.size / WAVES
    phase = 2 * np.pi * x / pitch
    dents = 0.0007 * noise(44, 9, 4, FINE)
    lap = 0.0012 * (np.mod(x, e.size / 2) < pitch * 0.55)          # edge of the next sheet
    h = 0.009 * np.cos(phase) + dents + lap
    grey, gx, gy = _detail("acg:Metal055A", e.size, scan)
    grey = grow(np.clip(grey, 0.6, 1.5), FINE)
    streak = rough_noise(45, 12, 500, 0.4, stretch=0.05, n=FINE)
    trough = 0.5 - 0.5 * np.cos(phase)
    c = grey ** 0.8 * np.exp(0.05 * streak - 0.16 * trough * (1 + 0.4 * streak))
    out = _relief(h, e.size, (gx * 0.4, gy * 0.4))
    out["albedo"] = np.repeat(shrink(np.maximum(c, 1e-3).astype(np.float32), N)[..., None], 3, 2)
    out["rough"] = shrink(np.clip(0.50 + 0.05 * streak + 0.10 * trough, 0, 1).astype(np.float32), N)
    return out


# ---- felt on flat roofs ----
FELT_ROWS = 3                                                      # strips of felt 1 m wide


def bitumen(e, scan):
    x, y = _places(e.size)
    w = e.size / FELT_ROWS
    wander = 0.010 * noise(51, 3, 3, FINE) + 0.0025 * noise(52, 40, 40, FINE)
    s = np.mod(y + wander, w)                                      # distance above the lap of a strip
    k = (np.floor((y + wander) / w).astype(int)) % FELT_ROWS
    grey, gx, gy = _detail("acg:Gravel043", e.size, scan, 2)
    grey = grow(grey, FINE)
    lap = 0.0045 * (1 - ramp(s, 0.0, 0.10)) * ramp(s, 0.0, 0.004)
    swell = 0.0022 * noise(53, 9, 6, FINE)
    bleed = np.exp(-((s - 0.004) / (0.007 + 0.005 * np.clip(noise(54, 60, 6, FINE) + 0.3, 0, 1))) ** 2)
    cloud = rough_noise(55, 9, 60, 0.4, n=FINE)
    own = np.random.default_rng(56).normal(size=FELT_ROWS)[k]
    bald = ramp(rough_noise(57, 14, 300, 0.45, n=FINE), 2.1, 2.7)  # places that lost their chippings
    c = np.repeat((np.clip(grey, 0.4, 2.2) * np.exp(0.05 * cloud + 0.05 * own))[..., None], 3, 2) * hexa("#54524f")
    c = mix(c, hexa("#8b867b"), np.clip(0.05 * cloud + 0.08, 0, 0.35))
    c = mix(c, hexa("#2c2b2b"), np.clip(0.9 * bleed + 0.6 * bald, 0, 1))
    keep = shrink(1 - np.clip(bleed + bald, 0, 1), N)
    out = _relief(lap + swell + 0.002 * bleed, e.size, (gx * keep, gy * keep))
    out["albedo"] = shrink(np.maximum(c, 1e-4).astype(np.float32), N)
    out["rough"] = shrink(np.clip(0.92 - 0.45 * bleed - 0.25 * bald, 0, 1).astype(np.float32), N)
    return out


# ---- glazed street bricks of Koebanya ("keramit") ----
KERAMIT_ACROSS, KERAMIT_UP = 8, 16                                 # bricks of 20 x 10 cm


def _bricks(metres, across, up, seed, wobble):
    """Running bond.  Position inside the brick in metres from its middle, half sizes, number of the brick, own random numbers."""
    x, y = _places(metres)
    w, v = metres / across, metres / up
    r = np.random.default_rng(seed)
    row = np.floor(y / v).astype(int)
    own = r.normal(size=(6, up, across)).astype(np.float32)
    shift = 0.5 * (row % 2) + (own[5][:, 0] * wobble * 4)[row % up]
    col = np.floor(x / w - shift).astype(int)
    i, j = row % up, col % across
    turn = own[2][i, j] * wobble * 0.35
    px = x - (col + 0.5 + shift) * w - own[0][i, j] * wobble * w * 0.06
    py = y - (row + 0.5) * v - own[1][i, j] * wobble * v * 0.10
    return px + turn * py, py - turn * px, w / 2, v / 2, own[:, i, j], i * across + j


def _rounded(px, py, hx, hy, corner):
    """Distance to the outline of a rectangle with round corners, positive inside."""
    qx, qy = np.abs(px) - (hx - corner), np.abs(py) - (hy - corner)
    return corner - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)


def keramit(e, scan):
    px, py, hx, hy, own, brick = _bricks(e.size, KERAMIT_ACROSS, KERAMIT_UP, 61, 0.05)
    chip = 0.0035 * np.clip(rough_noise(62, 30, 300, 0.4, n=FINE), 0, 3)
    d = _rounded(px, py, hx - 0.0032, hy - 0.0032, 0.007) - chip * ramp(own[3], 0.0, 1.5)
    worn = 0.010
    top = -worn * 0.55 * (1 - np.sqrt(np.clip(1 - np.clip(1 - d / worn, 0, 1) ** 2, 0, 1)))
    dish = 0.0016 * noise(63, 26, 26, FINE) + 0.0010 * own[2]
    fine = rough_noise(64, 40, 900, 0.3, n=FINE)
    cloud = rough_noise(65, 5, 120, 0.6, n=FINE)
    joint = ramp(-d, -0.0005, 0.002)
    filled = -0.0062 + 0.0009 * fine + 0.0012 * cloud
    h = np.where(d > 0, top + dish + own[4] * (px * 0.012) + own[0] * (py * 0.012) + 0.00010 * fine, filled)
    h = np.maximum(h, filled)
    a, b, g = hexa("#b39a57"), hexa("#8f7a48"), hexa("#8f8d62")
    c = mix(np.broadcast_to(a, h.shape + (3,)), b, ramp(own[3], -0.6, 1.8))
    c = mix(c, g, ramp(own[1], 0.4, 1.8) * 0.7)
    c = c * np.exp(0.10 * own[4] + 0.05 * fine + 0.05 * cloud)[..., None]
    c = mix(c, hexa("#4b443a"), np.clip((1 - ramp(d, 0.0, 0.014)) * 0.55 + 0.10 * cloud + 0.05, 0, 0.8))
    specks = ramp(rough_noise(66, 90, 600, 0.1, n=FINE), 2.6, 3.2)
    c = mix(c, hexa("#3a352e"), specks * 0.7)
    c = mix(c, hexa("#4a4540") * np.exp(0.18 * fine)[..., None], joint)
    out = _relief(h, e.size)
    out["albedo"] = shrink(np.maximum(c, 1e-4).astype(np.float32), N)
    out["rough"] = shrink(np.clip(0.42 + 0.10 * cloud + 0.05 * fine + 0.45 * joint + 0.2 * (1 - ramp(d, 0.0, 0.012)), 0.2, 0.95).astype(np.float32), N)
    return out


# ---- lines that wander, for cracks ----
def _path(r, start, angle, length, step, bend):
    """A line that changes its direction by chance: points in metres."""
    n = max(int(length / step), 2)
    a = angle + np.cumsum(r.normal(0, bend, n)) * 0.5 + r.normal(0, bend * 2.2, n)
    return start + np.cumsum(np.stack([np.cos(a), np.sin(a)], 1) * step, 0)


def _distance(lines, metres, n=FINE // 2):
    """Distance in metres to the nearest of some polylines, on the tile."""
    img = np.full((n, n), 255, np.uint8)
    for p in lines:
        q = np.stack([p[:, 0], metres - p[:, 1]], 1) / metres * n
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                cv2.polylines(img, [np.int32(np.round((q + (ox, oy)) * 16))], False, 0, 1, cv2.LINE_8, 4)
    pad = n // 8
    d = cv2.distanceTransform(np.pad(img, pad, mode="wrap"), cv2.DIST_L2, 5)[pad:-pad, pad:-pad]
    return grow(d.astype(np.float32) * metres / n, FINE)


# middle x, y, half width, half height in metres, turn, how new (0 = as the old surface, 1 = fresh), brightness, sealed edge
REPAIRS = ((3.05, 2.00, 0.34, 2.20, 0.0, 1.0, 0.93, 1),            # a trench along the street: longer than the tile, so that it never ends
           (1.05, 2.95, 0.62, 0.40, 0.012, 0.6, 0.97, 0), (1.62, 0.80, 0.30, 0.26, -0.014, 0.9, 1.03, 0))


def asphalt_patched(e, scan):
    """Old asphalt with repairs of several years: each has its own grain and grey, a cut edge or one sealed with bitumen, and there are cracks."""
    x, y = _places(e.size)
    r = np.random.default_rng(71)
    old, ox, oy = _detail(e.extra[0], e.size, scan, 2)
    new, nx, ny = _detail(e.extra[1], e.size, scan, 2)
    uneven = 0.0035 * rough_noise(72, 5, 90, 0.7, n=FINE)
    fresh, tone_, step, cut, band = np.zeros_like(x), np.ones_like(x), np.zeros_like(x), np.full_like(x, 9.0), np.full_like(x, 9.0)
    for cx, cy, hx, hy, turn, age, bright, sealed in REPAIRS:
        px, py = np.mod(x - cx + e.size / 2, e.size) - e.size / 2, np.mod(y - cy + e.size / 2, e.size) - e.size / 2
        d = _rounded(px + turn * py, py - turn * px, hx, hy, 0.015) + uneven
        t = ramp(d, -0.004, 0.004)
        fresh, tone_, step = mix(fresh, age, t), mix(tone_, bright, t), mix(step, r.uniform(-0.002, 0.003), t)
        cut, band = np.where(d > 0.02, 9.0, cut), np.where(d > 0.03, 9.0, band)                 # a later repair cuts through the edges of the earlier ones
        cut = np.minimum(cut, np.abs(d))
        band = np.minimum(band, np.abs(d)) if sealed else band
    seals = [_path(r, np.array(s), a, l, 0.05, 0.16) for s, a, l in (((0.1, 2.5), 0.10, 2.0), ((2.0, 0.1), 1.45, 1.5))]
    cracks = [_path(r, np.array(s), a, l, 0.035, 0.30) for s, a, l in (((0.4, 2.1), -0.5, 1.4), ((2.2, 1.7), 1.9, 1.1), ((0.6, 0.5), 0.9, 0.9), ((3.7, 3.4), 1.2, 0.8))]
    ds, dc = _distance(seals, e.size) + 1.2 * uneven, _distance(cracks, e.size)
    seal = np.maximum(1 - ramp(ds, 0.010, 0.022), 1 - ramp(band + uneven, 0.012, 0.022))
    seal = seal * ramp(rough_noise(73, 6, 90, 0.5, n=FINE), -2.2, -0.2)                          # worn away in places
    line = (1 - ramp(cut, 0.001, 0.007)) * ramp(rough_noise(77, 6, 60, 0.4, n=FINE), -1.4, 0.4)
    crack = (1 - ramp(dc, 0.0015, 0.0055)) * ramp(rough_noise(74, 5, 60, 0.4, n=FINE), -1.0, 0.1) * (1 - 0.8 * fresh)
    p, s, k = [shrink(np.asarray(a, np.float32), N) for a in (fresh, seal, np.maximum(line * 0.7, crack))]
    grey = mix(old, new, p) * shrink(tone_.astype(np.float32), N)
    c = np.repeat(grey[..., None], 3, 2) * np.array([1.02, 1.0, 0.97], np.float32)
    c = mix(c, np.array([0.40, 0.40, 0.41], np.float32), s * 0.75)
    c = mix(c, np.array([0.25, 0.24, 0.23], np.float32), k * 0.85)
    keep = 1 - 0.7 * s
    h = step + 0.0012 * seal - 0.006 * np.maximum(crack, 0.5 * line) + 0.0012 * noise(76, 9, 9, FINE)
    out = _relief(h, e.size, (mix(ox, nx, p) * keep, mix(oy, ny, p) * keep))
    out["albedo"] = np.maximum(c, 1e-3).astype(np.float32)
    out["rough"] = np.clip(0.90 - 0.05 * p - 0.33 * s, 0.1, 1).astype(np.float32)
    return out


# ---- plaster that has fallen off ----
PLASTER = 0.45                                                     # brightness of whole plaster, the same as plaster_smooth, so that the two can be blended


def _chips(seed, cells, n=FINE):
    """Number of the nearest of cells x cells scattered points, for places that break along straight lines."""
    r = np.random.default_rng(seed)
    p = (np.stack(np.meshgrid(np.arange(cells), np.arange(cells)), -1) + r.uniform(0.05, 0.95, (cells, cells, 2))) / cells
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    i, j = (x * cells).astype(np.int32), (y * cells).astype(np.int32)
    best, who = np.full((n, n), 9.0, np.float32), np.zeros((n, n), np.int32)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            ci, cj = (i + a) % cells, (j + b) % cells
            q = p[cj, ci]
            dx, dy = np.abs(x - q[..., 0]), np.abs(y - q[..., 1])
            d = np.minimum(dx, 1 - dx) ** 2 + np.minimum(dy, 1 - dy) ** 2
            near = d < best
            best, who = np.where(near, d, best).astype(np.float32), np.where(near, cj * cells + ci, who)
    return who


def plaster_weathered(e, scan):
    """Plaster in two coats on a wall of old bricks; the outer coat, and in places the inner one, have fallen off."""
    where = 0.85 * rough_noise(91, 2, 12, 0.7, n=FINE) + 0.40 * rough_noise(92, 10, 300, 0.5, n=FINE)
    for seed, cells, share in ((93, 48, 0.55), (94, 130, 0.45)):   # large and small flakes
        flat = np.random.default_rng(seed + 5).normal(size=cells * cells).astype(np.float32)
        who = _chips(seed, cells)
        count = np.maximum(np.bincount(who.ravel(), minlength=cells * cells), 1)
        middle = (np.bincount(who.ravel(), where.ravel(), cells * cells) / count).astype(np.float32)
        where = mix(where, middle[who] + 0.10 * flat[who], share)
    top, base = np.percentile(where, 88), np.percentile(where, 94)
    fine = rough_noise(95, 40, 900, 0.3, n=FINE)
    off = ramp(where + 0.02 * fine, top - 0.012, top + 0.012)      # 1 = the outer coat is gone
    bare = ramp(where + 0.02 * fine, base - 0.012, base + 0.012)   # 1 = the brick shows
    brick = scan(e.extra[0], e.size / 2)
    skin, sx, sy = _detail(e.extra[1], e.size, scan, 2)
    coat, cx, cy = _detail(e.extra[2], e.size, scan, 2)
    quarter = lambda a: np.tile(shrink(a, N // 2), (2, 2) + (1,) * (a.ndim - 2))
    bx, by = [quarter(g) for g in to_slopes(brick["normal"])]
    r = np.random.default_rng(96)
    cracks = [_path(r, r.uniform(0, e.size, 2), r.uniform(0, 6.3), r.uniform(0.4, 1.1), 0.03, 0.30) for _ in range(9)]
    crack = (1 - ramp(_distance(cracks, e.size), 0.0008, 0.0042)) * (1 - off)
    d = where - top
    rim = np.exp(-(np.abs(d - 0.02) / 0.03) ** 2)                  # broken edge: clean lime
    halo = np.exp(-np.maximum(-d, 0) / 0.16) * (1 - off)           # dirt around the holes
    cloud = rough_noise(97, 5, 80, 0.6, stretch=0.5, n=FINE)
    a, b = shrink(off, N), shrink(bare, N)
    small = lambda q: shrink(q.astype(np.float32), N)[..., None]
    whole = np.repeat((PLASTER * skin * small(np.exp(0.030 * cloud - 0.10 * halo - 0.9 * crack))[..., 0])[..., None], 3, 2) * mix(np.ones(3, np.float32), np.array([1.03, 1.0, 0.95], np.float32), small(halo))
    under = (np.clip(coat, 0.5, 1.6) ** 1.6)[..., None] * np.array([0.300, 0.262, 0.205], np.float32) * small(np.exp(0.10 * cloud))
    wall = quarter(brick["albedo"])
    wall = mix(wall * np.array([0.235, 0.125, 0.082], np.float32) / wall.mean((0, 1)), np.array([0.30, 0.26, 0.21], np.float32), 0.22)
    c = mix(mix(whole, under, a), wall, b)
    c = mix(c, np.array([0.50, 0.48, 0.43], np.float32), small(rim * 0.55))
    h = -0.008 * off - 0.013 * bare - 0.0015 * crack
    slopes_ = [mix(mix(p, 1.6 * q, a), t, b) for p, q, t in ((sx, cx, bx), (sy, cy, by))]
    out = _relief(h, e.size, slopes_)
    out["height"] = out["height"] + b * quarter(brick["height"])
    out["ao"] = out["ao"] * mix(1.0, quarter(brick["ao"]), b)
    out["albedo"] = np.maximum(c, 1e-3).astype(np.float32)
    out["rough"] = np.clip(0.90 + 0.04 * b, 0, 1).astype(np.float32)
    out["tint"] = 1 - a                                            # the colour of the house is only on what is left of the outer coat
    return out


# ---- long grass, blade by blade ----
BLADES = 30000


def grass_long(e, scan):
    r = np.random.default_rng(81)
    px = FINE / e.size
    colour, side, high = np.zeros((FINE, FINE, 3), np.float32), np.zeros((FINE, FINE, 3), np.float32), np.zeros((FINE, FINE), np.float32)
    colour[:] = hexa("#2c2a18")
    lean = [noise(s, 5, 5, 64) for s in (82, 83)]                  # tufts lean the same way
    order = np.sort(r.beta(1.6, 1.5, BLADES))                      # from the ones close to the soil to the uppermost
    greens, dry = [hexa(c) for c in ("#5f7a2e", "#7d9440", "#48622a", "#8b9a52")], [hexa(c) for c in ("#b3a468", "#8f7d4a")]
    steps = 6
    for q in order:
        x0, y0 = r.uniform(0, FINE, 2)
        i, j = int(y0 / FINE * 64), int(x0 / FINE * 64)
        a = np.arctan2(lean[1][i, j], lean[0][i, j]) + r.normal(0, 0.9)
        length, wide = r.uniform(0.07, 0.21) * px, r.uniform(0.0016, 0.0036) * px
        s = np.linspace(0, 1, steps + 1)
        angle = a + r.normal(0, 0.8) * s
        cx, cy = x0 + np.cumsum(np.cos(angle)) * length / steps, y0 + np.cumsum(np.sin(angle)) * length / steps
        half = wide * (1 - s ** 2.2) * (0.55 + 0.45 * np.minimum(s * 4, 1)) + 0.25
        nx, ny = -np.sin(angle), np.cos(angle)
        tone_ = dry[r.integers(2)] if r.random() < 0.13 else greens[r.integers(4)]
        tone_ = tone_ * np.exp(r.normal(0, 0.16))
        lift = q * 0.9 + 0.1
        shine = r.uniform(0.35, 0.75)                              # how steeply the two halves of the blade fold
        box = [np.floor(min(cx.min(), cy.min()) - 4), np.ceil(max(cx.max(), cy.max()) + 4)]
        shifts = [(0, 0)] if box[0] > 0 and box[1] < FINE else [(u * FINE, v * FINE) for u in (-1, 0, 1) for v in (-1, 0, 1)
                                                                if cx.max() + u * FINE > -4 and cx.min() + u * FINE < FINE + 4 and cy.max() + v * FINE > -4 and cy.min() + v * FINE < FINE + 4]
        for k in range(steps):
            t = (k + 0.5) / steps
            bright = tone_ * (0.35 + 0.75 * lift) * (0.62 + 0.50 * t)
            up = lift * (0.35 + 0.65 * np.sin(np.pi * min(t * 0.8 + 0.1, 1)))
            for sign in (-1, 1):
                quad = np.array([[cx[k], cy[k]], [cx[k + 1], cy[k + 1]], [cx[k + 1] + sign * nx[k + 1] * half[k + 1], cy[k + 1] + sign * ny[k + 1] * half[k + 1]],
                                 [cx[k] + sign * nx[k] * half[k], cy[k] + sign * ny[k] * half[k]]])
                n = np.array([sign * nx[k] * shine, -sign * ny[k] * shine, 0.0])                # picture rows run down, normals up
                for u, v in shifts:
                    pts = np.int32(np.round((quad + (u, v)) * 16))
                    cv2.fillConvexPoly(colour, pts, tuple(map(float, bright * (1.06 if sign > 0 else 0.94))), cv2.LINE_8, 4)
                    cv2.fillConvexPoly(side, pts, tuple(map(float, n)), cv2.LINE_8, 4)
                    cv2.fillConvexPoly(high, pts, float(up), cv2.LINE_8, 4)
    height = shrink(high, N) * 0.12
    ao = np.clip(0.30 + 0.85 * shrink(high, N), 0, 1) * cavity(height, e.size)
    return {"albedo": shrink(colour, N), "normal": shrink(side, N)[..., :2], "height": height, "ao": ao, "rough": np.full((N, N), 0.62, np.float32)}
