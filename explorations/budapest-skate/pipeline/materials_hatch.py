"""Pencil hatching in six tones, drawn stroke by stroke on the tooth of a sheet of paper.

Each darker tone keeps all strokes of the lighter ones and adds more (tones that nest), so a shader can blend from tone to tone and strokes seem to be added.
A stroke is one movement of the hand: a slightly bent line whose pressure rises quickly, wavers and fades out.  Graphite stays only where the pressure
reaches down to the paper: the tooth decides that, and it is the same sheet under all strokes, which gives the grain of a real pencil.
"""
import numpy as np

from materials_lib import blur, noise, rough_noise

SIDE = 1024                                                        # texels of a tile; meant to be shown at one texel per pixel
TONES = (0.085, 0.19, 0.32, 0.47, 0.63, 0.80)                      # mean share of ink of the six tones
# direction in degrees (0 = right, 90 = up), pressure and radius of the strokes that carry the drawing from the tone before to this one
MAIN, CROSS, THIRD = 57.0, 122.0, 88.0
PASSES = (((MAIN, 1.0),), ((MAIN, 1.0),), ((MAIN, 1.0),), ((CROSS, 0.8), (MAIN, 0.2)), ((CROSS, 0.6), (MAIN, 0.4)), ((THIRD, 0.45), (MAIN, 0.3), (CROSS, 0.25)))
PRESSURE = (0.40, 0.45, 0.52, 0.62, 0.74, 0.88)
RADIUS = (1.7, 1.8, 1.9, 2.0, 2.2, 2.6)                            # texels
SPACING = (17.0, 10.0, 7.5, 11.0, 8.0, 6.5)                        # texels between neighbours that the hand tries to keep
LENGTH, LENGTH_SPREAD = 185.0, 0.28
WANDER = 1.8                                                       # degrees by which single strokes miss the direction
SWAY = 5.0                                                         # degrees by which the direction changes slowly over the sheet
TRIES = 40                                                         # places looked at for each stroke; the emptiest is taken
COARSE = 4                                                         # texels per cell of the map that remembers where strokes are
BLACK = 0.80                                                       # share of the light that one pass of the pencil can take away
BITE = 0.42                                                        # how much of the pressure decides between the high and the low places of the paper: 0 = smooth paper


def even(a):
    """Every value equally frequent, 0..1."""
    order = np.empty(a.size, np.float32)
    order[np.argsort(a, axis=None)] = (np.arange(a.size, dtype=np.float32) + 0.5) / a.size
    return order.reshape(a.shape)


def tooth(n=SIDE, seed=301):
    """Height of drawing paper: soft grains of 3 to 10 texels, and longer fibres."""
    grain = rough_noise(seed, n / 10, n / 2.8, 0.0, n=n)
    fibre = sum(rough_noise(seed + 1 + k, n / 40, n / 5, 0.2, stretch=s, n=n) for k, s in enumerate((0.25, 4.0)))
    return even(grain + 0.35 * fibre + 0.30 * rough_noise(seed + 5, 12, 60, 0.3, n=n))


def _stroke(r, sheet, ink, x, y, degrees, pressure, radius, length):
    """Draws one stroke into the ink; returns the points along its middle."""
    n = sheet.shape[0]
    a = np.radians(degrees)
    ux, uy = np.cos(a), -np.sin(a)                                 # rows run down
    half, bend = length / 2, r.normal(0, 0.016) * length + 0.010 * length                       # the hand turns round the wrist: most strokes bend the same way
    bx, by = abs(ux) * half + abs(uy) * (abs(bend) + 5) + 3, abs(uy) * half + abs(ux) * (abs(bend) + 5) + 3
    x0, y0 = int(np.floor(x - bx)), int(np.floor(y - by))
    cols, rows = np.arange(x0, int(np.ceil(x + bx)) + 1), np.arange(y0, int(np.ceil(y + by)) + 1)
    dx, dy = np.meshgrid(cols - x, rows - y)
    u, v = dx * ux + dy * uy, -dx * uy + dy * ux
    t = u / half                                                   # -1 at the start, 1 at the end
    shake = 0.35 * np.sin(u * r.uniform(0.05, 0.09) + r.uniform(0, 6.3)) + 0.20 * np.sin(u * r.uniform(0.14, 0.22) + r.uniform(0, 6.3))
    off = v - bend * (1 - t * t) + 0.5 * bend + shake
    waver = 1 + 0.10 * np.sin(u * r.uniform(0.02, 0.05) + r.uniform(0, 6.3)) + 0.05 * np.sin(u * r.uniform(0.08, 0.16) + r.uniform(0, 6.3))
    start, end = np.clip((t + 1) / r.uniform(0.05, 0.16), 0, 1), np.clip((1 - t) / r.uniform(0.30, 0.75), 0, 1)
    along = start ** 0.6 * end ** 0.75 * waver
    wide = radius * (0.62 + 0.38 * along)
    across = 1 - (off / wide) ** 2
    near = (across > 0) & (np.abs(t) < 1)
    i, j = np.nonzero(near)
    where = (rows[i] % n, cols[j] % n)
    push = pressure * along[near] * across[near] ** 0.55
    left = np.clip((push + BITE * (sheet[where] - 0.5) - 0.08) / 0.78, 0, 1)                    # high places of the paper take the graphite first
    ink[where] = 1 - (1 - ink[where]) * (1 - BLACK * left)
    s = np.arange(-0.9 * half, 0.9 * half, COARSE)
    m = bend * (1 - (s / half) ** 2) - 0.5 * bend
    return x + s * ux - m * uy, y + s * uy + m * ux, a


def _cells(x, y, shape):
    return np.floor(y / COARSE).astype(int) % shape[0], np.floor(x / COARSE).astype(int) % shape[1]


def _emptiest(r, busy, sway, direction, length, n):
    """The place, of some tried by chance, where a stroke would lie farthest from its neighbours."""
    x, y = r.uniform(0, n, TRIES), r.uniform(0, n, TRIES)
    d = direction + SWAY * sway[y.astype(int) // 16, x.astype(int) // 16]
    s = np.linspace(-0.46, 0.46, 14) * length
    a = np.radians(d)[:, None]
    full = busy[_cells(x[:, None] + s * np.cos(a), y[:, None] - s * np.sin(a), busy.shape)]
    k = np.argmin(full.mean(1) + 0.4 * full.max(1))
    return x[k], y[k], d[k]


def tones(n=SIDE, seed=311):
    """Six pictures of ink, 0 = paper, 1 = black, and the sheet they are drawn on."""
    r = np.random.default_rng(seed)
    sheet = tooth(n)
    ink = np.zeros((n, n), np.float32)
    names = (MAIN, CROSS, THIRD)
    sway = [noise(seed + 1 + k, 2, 2, n // 16) * 2.5 for k in range(3)]
    hand = noise(seed + 9, 4, 4, n // 16) * 2.5                    # some areas are pressed a little harder
    middles = [np.zeros((n // COARSE, n // COARSE), np.float32) for _ in names]                  # where strokes of each direction lie
    out = []
    for level, goal in enumerate(TONES):
        wide = SPACING[level] / 2.4 / COARSE                       # cells
        steps = np.arange(-int(np.ceil(2.5 * wide)), int(np.ceil(2.5 * wide)) + 1)
        weight = np.exp(-0.5 * (steps / wide) ** 2) / (np.sqrt(2 * np.pi) * wide)
        begin, done = float(ink.mean()), 0.0
        for direction, share in PASSES[level]:
            done += share
            which = names.index(direction)
            busy = blur(middles[which], wide)
            while ink.mean() < begin + (goal - begin) * done:
                for _ in range(16):
                    length = LENGTH * np.exp(r.normal(0, LENGTH_SPREAD))
                    x, y, d = _emptiest(r, busy, sway[which], direction, length, n)
                    p = PRESSURE[level] * (1 + 0.09 * float(hand[int(y) // 16, int(x) // 16]) + r.normal(0, 0.10))
                    qx, qy, a = _stroke(r, sheet, ink, x, y, d + r.normal(0, WANDER), p, RADIUS[level] * np.exp(r.normal(0, 0.10)), length)
                    np.add.at(middles[which], _cells(qx, qy, busy.shape), 1.0)
                    for k, w in zip(steps, weight):
                        np.add.at(busy, _cells(qx + k * COARSE * np.sin(a), qy + k * COARSE * np.cos(a), busy.shape), w)
        rubbed = 0.0 if level < 3 else 0.05 * (level - 2)          # graphite rubbed by the hand fills the valleys of dark tones
        shown = 1 - (1 - ink) * (1 - rubbed * blur(ink, 5))
        out.append(np.maximum(shown, out[-1]) if out else shown)
    return out, sheet


def paper(n=512, seed=351):
    """Four maps of the paper, each with all values 0..1 equally frequent: tooth, two sets of soft patches of about 16 texels, streaks."""
    return [tooth(n, seed), even(noise(seed + 10, n / 32, n=n)), even(noise(seed + 11, n / 32, n=n)), even(rough_noise(seed + 12, 6, n / 4, 0.1, stretch=0.10, n=n))]


