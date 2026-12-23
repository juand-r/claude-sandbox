"""Picture arithmetic for textures that repeat: every filter wraps round at the edges.  Arrays are float32, rows run downwards.

A layer is a dict: albedo [n, n, 3] linear, height [n, n] metres, normal [n, n, 2] (x to the right, y UP in the picture), rough, ao [n, n] 0..1.
"""
import cv2
import numpy as np
from scipy import fft as sfft

N = 512                                                            # texels along the side of a layer
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


# ---- colour ----
def linear(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4).astype(np.float32)


def srgb(a):
    a = np.clip(a, 0, 1)
    return np.where(a <= 0.0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - 0.055).astype(np.float32)


def lum(a):
    return a @ LUMA


def hexa(s):
    """'#rrggbb' -> linear colour"""
    return linear(np.array([int(s[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255)


def ramp(x, a, b):
    """Smooth step from 0 at a to 1 at b."""
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    if np.ndim(a) == 3 and np.ndim(t) == 2 or np.ndim(b) == 3 and np.ndim(t) == 2:
        t = t[..., None]
    return a + (b - a) * t


# ---- filters that wrap ----
def _freq(n, m):
    return np.meshgrid(sfft.fftfreq(n), sfft.rfftfreq(m), indexing="ij")


def blur(a, sx, sy=None):
    """Gaussian blur; standard deviation in texels, across (sx) and down (sy)."""
    sy = sx if sy is None else sy
    if a.ndim == 3:
        return np.dstack([blur(a[..., i], sx, sy) for i in range(a.shape[2])])
    fy, fx = _freq(*a.shape)
    g = np.exp(-2 * np.pi ** 2 * ((fx * sx) ** 2 + (fy * sy) ** 2))
    return sfft.irfft2(sfft.rfft2(a.astype(np.float32)) * g, s=a.shape).astype(np.float32)


def shrink(a, n):
    """Area average down to n x n (or [h, w])."""
    h, w = (n, n) if np.isscalar(n) else n
    if a.shape[0] < h or a.shape[1] < w:
        raise ValueError(f"cannot shrink {a.shape} to {h} x {w}")
    return cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)


def grow(a, n):
    """Enlarge a tile smoothly without a seam."""
    k = 4
    big = np.pad(a, [(k, k), (k, k)] + [(0, 0)] * (a.ndim - 2), mode="wrap")
    s = n / a.shape[0]
    M = np.array([[s, 0, (0.5 - k) * s - 0.5], [0, s, (0.5 - k) * s - 0.5]], np.float32)
    return cv2.warpAffine(big, M, (n, n), flags=cv2.INTER_CUBIC)


def look_up(a, x, y, flags=cv2.INTER_LINEAR):
    """Values of a tile at any place (texel coordinates, wrap round)."""
    h, w = a.shape[:2]
    pad = np.pad(a, [(1, 2), (1, 2)] + [(0, 0)] * (a.ndim - 2), mode="wrap")
    return cv2.remap(pad, (np.mod(x, w) + 1).astype(np.float32), (np.mod(y, h) + 1).astype(np.float32), flags)


# ---- noise that repeats ----
def noise(seed, cells_x, cells_y=None, n=N):
    """Smooth random field, about -1..1 (standard deviation 0.4), with cells_x by cells_y bumps on the tile."""
    cells_y = cells_x if cells_y is None else cells_y
    fy, fx = _freq(n, n)
    r = np.random.default_rng(seed)
    w = sfft.rfft2(r.normal(size=(n, n)).astype(np.float32))
    k = np.hypot(fx * n / cells_x, fy * n / cells_y)
    a = sfft.irfft2(w * np.exp(-0.5 * (k / 0.55) ** 2), s=(n, n)).astype(np.float32)
    return 0.4 * (a - a.mean()) / a.std()


def rough_noise(seed, first=4, last=256, fall=1.0, stretch=1.0, n=N):
    """Noise with bumps of all sizes: the amplitude of an octave falls with 1 / frequency ** fall.  Standard deviation 1.

    first, last: bumps across the tile, of the largest and of the smallest ones.  stretch below 1 makes the bumps 1 / stretch times higher than wide (streaks)."""
    fy, fx = _freq(n, n)
    k = np.hypot(fx * n * stretch, fy * n)
    amp = np.where((k >= first) & (k <= last), np.maximum(k, 1) ** (-1 - fall), 0)
    r = np.random.default_rng(seed)
    a = sfft.irfft2(sfft.rfft2(r.normal(size=(n, n)).astype(np.float32)) * amp, s=(n, n)).astype(np.float32)
    return (a - a.mean()) / a.std()


# ---- relief ----
def slopes(h, metres):
    """Height in metres on a tile of the given size -> change per metre to the right and up."""
    d = metres / h.shape[1]
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * d)
    gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / (2 * d)
    return gx, gy


def normal_of(h, metres, strength=1.0):
    gx, gy = slopes(h, metres)
    return from_slopes(gx * strength, gy * strength)


def from_slopes(gx, gy):
    k = 1 / np.sqrt(gx * gx + gy * gy + 1)
    return np.dstack([-gx * k, -gy * k]).astype(np.float32)


LEAN = 0.026                                                       # sine of 1.5 degrees


def level(normal):
    """Takes out a lean of the whole surface: some files have a wrong zero.  A smaller lean than LEAN is left, it cannot be seen."""
    mean = normal.mean((0, 1))
    return normal - mean if np.abs(mean).max() > LEAN else normal


def to_slopes(normal):
    """x, y of a unit normal -> slopes; slopes can be added, averaged and scaled, normals cannot."""
    z = np.sqrt(np.clip(1 - (normal ** 2).sum(-1), 0.02, 1))
    return -normal[..., 0] / z, -normal[..., 1] / z


def height_of(normal, metres):
    """The surface whose slopes fit the normals best (Frankot and Chellappa), in metres."""
    gx, gy = to_slopes(normal)
    n, m = gx.shape
    fy, fx = _freq(n, m)
    wx, wy = 2j * np.pi * fx * m / metres, -2j * np.pi * fy * n / metres                # y up
    q = np.abs(wx) ** 2 + np.abs(wy) ** 2
    q[0, 0] = 1
    H = (np.conj(wx) * sfft.rfft2(gx) + np.conj(wy) * sfft.rfft2(gy)) / q
    H[0, 0] = 0
    return sfft.irfft2(H, s=(n, m)).astype(np.float32)


def cavity(h, metres, reach=0.10, directions=12):
    """Share of the light of an even sky that reaches each point of a relief, 0..1: looks for the horizon in some directions, up to `reach` metres away."""
    d = metres / h.shape[0]
    steps = np.unique(np.round(np.geomspace(1, max(reach / d, 1.5), 9)).astype(int))
    total = np.zeros_like(h)
    for k in range(directions):
        a = 2 * np.pi * (k + 0.5) / directions
        horizon = np.zeros_like(h)                                 # tangent of the height of the horizon
        for s in steps:
            ix, iy = int(round(np.cos(a) * s)), int(round(np.sin(a) * s))
            horizon = np.maximum(horizon, (np.roll(h, (iy, ix), (0, 1)) - h) / (np.hypot(ix, iy) * d))
        total += 1 / (1 + horizon ** 2)
    return (total / directions).astype(np.float32)


# ---- making pictures even ----
def flatten(albedo, sigma, amount=1.0, colour=True):
    """Divide slow changes of brightness (and colour) out of a tile.  sigma in texels: larger things vanish."""
    a = np.maximum(albedo, 1e-4)
    if colour:
        slow = blur(a, sigma)
        mean = slow.mean((0, 1))
        return a * (mean / np.maximum(slow, 1e-4)) ** amount
    slow = blur(lum(a), sigma)
    return a * ((slow.mean() / np.maximum(slow, 1e-4)) ** amount)[..., None]


def tame(albedo, k, sigma):
    """Soften the few places that differ most from their surroundings: they are what the eye finds again in every repeat.  k: how many usual deviations are let through."""
    base = np.maximum(blur(albedo, sigma), 1e-4)
    d = np.log(np.maximum(albedo, 1e-4) / base)
    limit = k * np.percentile(np.abs(d), 68)
    return (base * np.exp(limit * np.tanh(d / limit))).astype(np.float32)


def tame_slopes(gx, gy, k):
    s = np.hypot(gx, gy)
    limit = k * np.percentile(s, 68)
    f = limit * np.tanh(s / limit) / np.maximum(s, 1e-6)
    return gx * f, gy * f


def set_mean(albedo, target, keep=0.0):
    """Scale to a mean colour (linear).  keep: share of the picture's own hue that stays."""
    mean, target = albedo.mean((0, 1)), np.asarray(target, np.float32)
    if target.ndim == 0:
        target = np.repeat(target, 3)
    if keep:
        own = mean / lum(mean) * lum(target)
        target = target ** (1 - keep) * own ** keep
    out = albedo * (target / mean)
    for _ in range(4):                                             # what is cut at 1 is made up for elsewhere
        out = np.clip(out, 0, 0.98)
        out *= target / np.maximum(out.mean((0, 1)), 1e-6)
    return np.clip(out, 0, 0.98).astype(np.float32)


def contrast(albedo, k, sigma=None):
    """Strengthen (k > 1) or soften the detail around the mean, or around a blurred copy; works on the logarithm so that colours stay."""
    a = np.maximum(albedo, 1e-4)
    base = a.mean((0, 1)) if sigma is None else np.maximum(blur(a, sigma), 1e-4)
    return (base * (a / base) ** k).astype(np.float32)


def seam(a):
    """How much a tile jumps at its edges compared with inside: 1 = no seam."""
    a = a if a.ndim == 3 else a[..., None]
    dy, dx = np.abs(np.diff(a, axis=0)).mean(), np.abs(np.diff(a, axis=1)).mean()
    return float(max(np.abs(a[0] - a[-1]).mean() / max(dy, 1e-9), np.abs(a[:, 0] - a[:, -1]).mean() / max(dx, 1e-9)))


def make_tile(maps, band):
    """Crossfade the edges of pictures that do not repeat.  band: width of the overlap as a share of the size.  Cuts it off the size."""
    out = {}
    for name, a in maps.items():
        for axis in (0, 1):
            n = a.shape[axis]
            w = int(round(n * band))
            t = ramp(np.arange(w) + 0.5, 0, w).reshape([-1 if i == axis else 1 for i in range(a.ndim)]).astype(np.float32)
            head, body = np.take(a, range(w), axis), np.take(a, range(w, n), axis)
            tail = np.take(body, range(n - 2 * w, n - w), axis)
            k = np.sqrt(t ** 2 + (1 - t) ** 2) if name != "colour" else 1.0        # keeps the contrast of relief in the overlap
            joined = (tail * (1 - t) + head * t) / 1.0
            mean = joined.mean(axis, keepdims=True)
            joined = mean + (joined - mean) / k
            a = np.concatenate([np.take(body, range(n - 2 * w), axis), joined], axis)
        out[name] = a.astype(np.float32)
    return out
