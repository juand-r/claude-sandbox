"""Pictures that repeat and are pure arithmetic: blue noise, a block of cloud noise, two water surfaces, and masks for dirt on walls."""
import numpy as np
from scipy import fft as sfft

from materials_lib import N, blur, look_up, noise, ramp, rough_noise, shrink, slopes

# ---- blue noise ----
BLUE = 512
ROUNDS = 24


def blue_noise(seed, n=BLUE):
    """Every value 0..1 equally often, neighbours as different as possible: slow changes are filtered out and the values are spread evenly again, many times."""
    k = np.hypot(*np.meshgrid(sfft.fftfreq(n), sfft.rfftfreq(n), indexing="ij"))
    keep = 1 - np.exp(-0.5 * (k / 0.23) ** 2 * 2.2)
    a = np.random.default_rng(seed).random((n, n))
    for _ in range(ROUNDS):
        b = sfft.irfft2(sfft.rfft2(a - 0.5) * keep, s=(n, n))
        order = np.empty(n * n)
        order[np.argsort(b, axis=None)] = (np.arange(n * n) + 0.5) / (n * n)
        a = order.reshape(n, n)
    return a.astype(np.float32)


# ---- clouds ----
CLOUD = (64, 128, 128)                                             # z, y, x


def _lattice(cells):
    """Position of every voxel in units of cells, for each axis."""
    return np.meshgrid(*[np.arange(s, dtype=np.float32) / s * c for s, c in zip(CLOUD, cells)], indexing="ij")


def _worley(r, cells):
    """1 - distance to the nearest scattered point, on a block that repeats."""
    p = r.random(tuple(cells) + (3,)).astype(np.float32)
    pos = _lattice(cells)
    base = [np.floor(a).astype(np.int32) for a in pos]
    best = np.full(CLOUD, 9.0, np.float32)
    for dz in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                c = [b + d for b, d in zip(base, (dz, dy, dx))]
                q = p[c[0] % cells[0], c[1] % cells[1], c[2] % cells[2]]
                best = np.minimum(best, sum((a - i - q[..., k]) ** 2 for k, (a, i) in enumerate(zip(pos, c))))
    return np.clip(1 - np.sqrt(best), 0, 1)


def _perlin(r, cells):
    g = r.normal(size=tuple(cells) + (3,)).astype(np.float32)
    g /= np.linalg.norm(g, axis=-1, keepdims=True)
    pos = _lattice(cells)
    base = [np.floor(a).astype(np.int32) for a in pos]
    f = [a - b for a, b in zip(pos, base)]
    w = [t * t * t * (t * (t * 6 - 15) + 10) for t in f]
    out = np.zeros(CLOUD, np.float32)
    for k in range(8):
        d = (k >> 2 & 1, k >> 1 & 1, k & 1)
        v = g[tuple((b + e) % c for b, e, c in zip(base, d, cells))]
        out += sum(v[..., a] * (f[a] - d[a]) for a in range(3)) * np.prod([w[a] if d[a] else 1 - w[a] for a in range(3)], axis=0)
    return out


def clouds(seed=401):
    """Perlin noise swollen by Worley noise, as in "The real-time volumetric cloudscapes of Horizon Zero Dawn" (Schneider 2015); uint8 [z, y, x], 0..255.

    The block is half as high as wide, so it has half as many cells upwards: bumps are round when one repeat covers twice as much to the side as upwards."""
    r = np.random.default_rng(seed)
    cells = lambda c: (max(c // 2, 1), c, c)
    perlin = sum(_perlin(r, cells(c)) * 0.5 ** k for k, c in enumerate((4, 8, 16, 32)))
    perlin = np.clip(0.5 + 0.75 * perlin, 0, 1)
    w = [_worley(r, cells(c)) for c in (4, 8, 16, 32)]
    low = 0.625 * w[0] + 0.25 * w[1] + 0.125 * w[2]
    a = low + perlin * (1 - low)                                   # Perlin noise pushed up where a Worley cell bulges
    detail = 0.625 * w[1] + 0.25 * w[2] + 0.125 * w[3]
    a = (a - 0.18 * (1 - detail)) / 0.82
    lo, hi = np.percentile(a, (0.5, 99.5))
    return np.uint8(np.round(np.clip((a - lo) / (hi - lo), 0, 1) * 255))


# ---- water ----
WATER = {"swell": (36.0, 0.8, 9.0, 1.6), "ripple": (3.0, 0.045, 0.75, 1.3)}                      # metres of a repeat, shortest and longest wave, how much the waves follow the wind
CHOP = 0.5


def _sea(seed, metres, shortest, longest, follow, n=N):
    """Heights of a random sea; wind blows to the right.  Waves of all lengths between the two, crests sharpened by moving the surface towards them."""
    fy, fx = np.meshgrid(sfft.fftfreq(n) * n / metres, sfft.rfftfreq(n) * n / metres, indexing="ij")
    k = np.maximum(np.hypot(fx, fy), 1e-6)
    along = np.abs(fx) / k
    amp = k ** -2.0 * np.exp(-0.5 * (1 / (k * longest)) ** 4) * np.exp(-0.5 * (k * shortest) ** 2) * (0.12 + along ** (2 * follow))
    amp[0, 0] = 0
    w = sfft.rfft2(np.random.default_rng(seed).normal(size=(n, n))) * amp
    h = sfft.irfft2(w, s=(n, n)).astype(np.float32)
    dx, dy = [sfft.irfft2(-1j * f / k * w, s=(n, n)).astype(np.float32) for f in (fx, fy)]
    s = CHOP / max(np.abs(np.gradient(dx, axis=1)).std() * 3, 1e-9)
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    return look_up(h, x + s * dx, y + s * dy)


def water(kind, seed):
    """Slopes to the right and up, standard deviation 1 (the game scales them with the wind), and the metres of a repeat."""
    metres, shortest, longest, follow = WATER[kind]
    gx, gy = slopes(_sea(seed, metres, shortest, longest, follow), metres)
    s = np.sqrt((gx ** 2 + gy ** 2).mean() / 2)
    return gx / s, gy / s, metres


# ---- dirt on walls ----
def _runs(seed, count, n=2 * N, wide=(3, 14), long=(0.15, 0.95), top=0.0):
    """Streaks that water leaves: columns that start at the upper edge, waver a little, and fade downwards.  Repeats to the sides."""
    r = np.random.default_rng(seed)
    y = np.arange(n, dtype=np.float32)[:, None]
    x = np.arange(n, dtype=np.float32)[None, :]
    out = np.zeros((n, n), np.float32)
    for _ in range(count):
        w, l, begin = np.exp(r.uniform(*np.log(wide))), n * r.uniform(*long) ** 1.4, n * top * r.random()
        wave = np.cumsum(r.normal(0, 0.05, n)).astype(np.float32)[:, None]
        t = np.clip((y - begin) / l, 0, None)
        width = w * (0.55 + 0.45 * np.exp(-3 * t)) * (1 + 0.5 * t)
        d = np.abs(np.mod(x - r.uniform(0, n) - wave + n / 2, n) - n / 2)
        a = r.uniform(0.25, 1.0) * np.exp(-(d / width) ** 2) * np.where(y >= begin, (1 - np.clip(t, 0, 1)) ** 1.3, 0) * np.minimum((y - begin) / (3 * w) + 0.3, 1).clip(0, 1)
        out = 1 - (1 - out) * (1 - 0.8 * a)
    return out


def grime(n=N):
    """Four masks, 0 = clean, 1 = dirty.  In the first, second and fourth, row 0 is the upper edge; they repeat to the sides only.

    streaks: below a window sill or a cornice, over the height of the picture; the ends of the sill drip more, the game stretches it to the width of the sill
    splash: the lowest part of a wall; the lower edge is the ground
    blotches: soot and damp on the whole wall, repeats both ways
    leaks: a few long, sharp runs, as below a broken gutter or a rusty bracket
    """
    m = 2 * n
    y = (np.arange(m, dtype=np.float32)[:, None] + 0.5) / m
    fine = rough_noise(451, 20, 400, 0.3, n=m)
    drawn = rough_noise(452, 10, 500, 0.4, stretch=0.10, n=m)
    veil = np.exp(-y / 0.10) * (0.65 + 0.22 * drawn) + np.exp(-y / 0.42) * np.clip(0.26 + 0.20 * drawn, 0, 1)
    streaks = 1 - (1 - np.clip(veil, 0, 1)) * (1 - 0.85 * _runs(453, 90))
    streaks = np.clip(streaks * (1 + 0.16 * fine), 0, 1) * ramp(1 - y, 0.0, 0.25)
    up = 1 - y                                                     # 0 at the ground
    edge = 0.30 + 0.07 * noise(454, 5, 1, m)[:1] + 0.05 * noise(455, 23, 1, m)[:1] + 0.02 * rough_noise(456, 10, 200, 0.4, n=m)
    damp = ramp(edge - up, -0.05, 0.10) * (0.42 + 0.12 * rough_noise(457, 6, 120, 0.5, n=m)) + 0.25 * np.exp(-np.abs(up - edge) / 0.018) * ramp(rough_noise(458, 8, 90, 0.4, n=m), -0.8, 0.8)
    drops = ramp(rough_noise(459, 40, 260, 0.2, n=m) + 1.0 * (0.45 - up) / 0.45, 1.9, 2.6) * ramp(0.75 - up, 0.0, 0.4) * ramp(up - edge, -0.06, 0.05)
    splash = np.clip(damp + 0.55 * drops + 0.45 * np.exp(-up / 0.05) + 0.05 * fine * (up < edge), 0, 1) * ramp(1 - up, 0.0, 0.3)
    cloud = rough_noise(460, 3, 300, 0.75, stretch=0.7, n=m)
    blotches = ramp(cloud + 0.25 * drawn, -1.2, 3.6)
    leaks = np.clip(_runs(461, 16, wide=(4, 15), long=(0.35, 1.0), top=0.25) * (1 + 0.35 * drawn), 0, 1) * ramp(1 - y, 0.0, 0.12)
    return [shrink(np.clip(a, 0, 1).astype(np.float32), n) for a in (streaks, splash, blotches, leaks)]
