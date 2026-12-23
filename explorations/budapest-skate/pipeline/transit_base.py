"""Constants, cache helper and small geometry tools shared by the transit steps.

Start with transit.py: it runs the steps in order. See docs/sources/transit.md for how it all works.
"""
import pickle
import time

import numpy as np

from common import BUILD, RAW

GTFS = RAW / "bkk_gtfs.zip"
CACHE = BUILD / "cache" / "transit"
PREVIEW = BUILD / "preview"

# A Wednesday in school term. All tram, HEV and trolleybus lines run in their normal pattern on it.
WEEKDAY = "20270113"

MODE_TRAM, MODE_COG, MODE_HEV, MODE_TROLLEY, MODE_BUS, MODE_FUNICULAR, MODE_CHILDREN = (
    "tram", "cog", "hev", "trolley", "bus", "funicular", "children")
RAIL_MODES = {MODE_TRAM, MODE_COG, MODE_HEV, MODE_FUNICULAR, MODE_CHILDREN}

PROJECT_CELLS = 400_000  # points times segments worked on at once by project()


def cached(name, build, force=False):
    """Return BUILD/cache/transit/<name>.pkl, or call build() and store its result there."""
    path = CACHE / f"{name}.pkl"
    if path.exists() and not force:
        with open(path, "rb") as f:
            return pickle.load(f)
    t = time.time()
    result = build()
    save_pickle(path, result)
    print(f"  {name}: built in {time.time() - t:.1f} s, {path.stat().st_size / 1e6:.2f} MB")
    return result


def load_pickle(name):
    """A result that an earlier step has left in the cache."""
    with open(CACHE / f"{name}.pkl", "rb") as f:
        return pickle.load(f)


def save_pickle(path, obj):
    """Write through a temporary file, so that a reader never sees half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        pickle.dump(obj, f, protocol=5)
    tmp.replace(path)


def arc_length(xy):
    """Distance along a polyline [n, 2], starting at 0."""
    return np.concatenate(([0.0], np.cumsum(np.hypot(*np.diff(xy, axis=0).T))))


def point_at(xy, s, q):
    """Points at distances q along the polyline xy, whose arc lengths are s."""
    return np.column_stack((np.interp(q, s, xy[:, 0]), np.interp(q, s, xy[:, 1])))


def resample(xy, step):
    """Polyline with points at equal distances of about `step`; both ends are kept."""
    s = arc_length(xy)
    n = max(2, int(np.ceil(s[-1] / step)) + 1)
    return point_at(xy, s, np.linspace(0, s[-1], n))


def drop_repeats(xy, eps=1e-3):
    """Remove points closer than eps to the one before."""
    keep = np.concatenate(([True], np.hypot(*np.diff(xy, axis=0).T) > eps))
    return xy[keep]


def project(xy, s, p):
    """Nearest point of polyline xy to each point p [m, 2]: distance along, distance off (left positive)."""
    p = np.atleast_2d(p)
    a, d = xy[:-1], np.diff(xy, axis=0)
    ll = np.maximum((d ** 2).sum(1), 1e-12)
    along, off = np.empty(len(p)), np.empty(len(p))
    block = max(1, PROJECT_CELLS // len(a))
    for i in range(0, len(p), block):
        r = p[i:i + block, None, :] - a[None]
        t = np.clip((r * d).sum(2) / ll, 0, 1)
        r -= t[:, :, None] * d
        k = np.argmin((r ** 2).sum(2), axis=1)
        j = np.arange(len(k))
        r = r[j, k]
        side = np.where(d[k, 0] * r[:, 1] - d[k, 1] * r[:, 0] < 0, -1.0, 1.0)
        along[i:i + block] = s[k] + t[j, k] * (s[k + 1] - s[k])
        off[i:i + block] = side * np.hypot(r[:, 0], r[:, 1])
    return along, off


def follow(xy, s, p, back=2.0, reach=40.0):
    """Like project(), for points p that run along the polyline in order: each is looked for near the one before it.

    Needed where a line crosses itself or runs back beside itself. Returns the distances along, never decreasing.
    """
    along = np.empty(len(p))
    at = 0.0
    for i, q in enumerate(p):
        j0 = max(0, int(np.searchsorted(s, at - back)) - 1)
        j1 = min(len(s) - 1, int(np.searchsorted(s, at + reach)) + 1)
        x, _ = project(xy[j0:j1 + 1], s[j0:j1 + 1], q)
        at = max(at, float(x[0]))
        along[i] = at
    return along


def simplify_max(xy, tol):
    """Douglas-Peucker: indices of the points to keep so that no dropped point is further than tol."""
    keep = np.zeros(len(xy), bool)
    keep[[0, -1]] = True
    stack = [(0, len(xy) - 1)]
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        a, d = xy[i], xy[j] - xy[i]
        r = xy[i + 1:j] - a
        ll = float(d @ d)
        if ll < 1e-12:
            off = np.hypot(r[:, 0], r[:, 1])
        else:
            t = np.clip((r @ d) / ll, 0, 1)
            off = np.hypot(*(r - t[:, None] * d).T)
        k = int(np.argmax(off))
        if off[k] > tol:
            k += i + 1
            keep[k] = True
            stack += [(i, k), (k, j)]
    return np.flatnonzero(keep)
