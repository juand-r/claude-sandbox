"""Does the skater meet the walls that he sees?  Compares the collision mesh of every landmark with its finest level, near the places where one can skate.

    /home/user/budapest-raw/venv/bin/python tests/landmark_solids.py [-v] [name ...]          about a minute for all landmarks, with two processes

Two numbers for each landmark, in square metres:
    open       surface of level 0 that one passes through: steep, between 0.25 and 1.6 m above a floor that one can reach, at least 0.8 m high there, no collision mesh within 0.35 m
    invisible  the opposite: collision mesh of that kind without anything visible within 0.35 m
-v lists where they are (local frame of the kit: x to the right, y into the depth) and of which material.

Floors are the ground of the packed city (streets, bridges, what the landmarks cut out of it is missing there) and the level surfaces of the model.  A floor counts when it can be
reached from the streets round the model: steps and jumps of up to 1.8 m (the highest jump, docs/SKATING.md), through openings at least 1.7 m high and not blocked by a wall higher than
that.  What the model marks as not solid on purpose (k.nocollide) is left out: the files hold these triangles ("nv", "ni", written by kit.export).

Only the finished files are read, with numpy: web/data/landmarks/*.bin (or LANDMARKS=<folder>) and the ground in web2/city of the build folder (or CITY=<folder>).
Fails when a landmark is over the limits below.
"""
import json
import math
import os
import sys
import time
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))
import container  # noqa: E402
from kit.reach import CELL, FINE, MARGIN, PER, Reach, missing  # noqa: E402

LANDMARKS = Path(os.environ.get("LANDMARKS", ROOT / "web/data/landmarks"))
CITY = Path(os.environ.get("CITY", "/home/user/budapest-build/web2/city"))
OPEN, INVISIBLE = 12.0, 12.0                                       # square metres that a landmark may have of each
LOW, HIGH, TALL, NEAR = 0.25, 1.6, 0.8, 0.35                       # metres: band above the floor, height of what counts, distance within which a surface is there
SURE = NEAR * FINE / (FINE + 3 ** 0.5)                             # metres: missing() finds nothing for this distance that is not within NEAR
REGION, WATER = 1024.0, (24, 27)                                   # size of a region of the city; ground classes that nobody skates on (packlib.GROUND)


# ---- reading ---------------------------------------------------------------------------------------------------------------------------------
class Frame:
    """From the city (east, north) to the local frame of a model, turned but not moved in height."""

    def __init__(self, place):
        a = math.radians((180 - place["yaw"]) % 360)
        self.o = np.array([place["x"], -place["z"]])
        self.x, self.y = np.array([-math.cos(a), math.sin(a)]), np.array([-math.sin(a), -math.cos(a)])

    def local(self, en):
        d = en - self.o
        return np.column_stack([d @ self.x, d @ self.y])

    def world(self, xy):
        return self.o + xy[:, :1] * self.x + xy[:, 1:] * self.y


@lru_cache(maxsize=None)
def region(rx, rn):
    """The streets of a region of the city: corners [n, 3] east, north, altitude, and triangles; None outside the districts, where only the backdrop is."""
    f = CITY / f"r_{rx}_{rn}.bin"
    if not f.exists():
        return None
    meta, a = container.read(f)
    g, i = a["gv"], a["gi"].reshape(-1).astype(np.int64)
    for c0, _, i0, m in meta["ground"]:
        i[i0:i0 + m] += c0
    t = i.reshape(-1, 3)
    return (np.column_stack([g[:, 0] * 0.02 + (rx + 0.5) * REGION, (rn + 0.5) * REGION - g[:, 1] * 0.02, g[:, 2].view(np.uint16) * 0.01]),
            t[~np.isin(g[t[:, 0], 4].view(np.uint16) & 255, WATER)])


def city_ground(frame, base, lo, hi):
    """Triangles [n, 3, 3] of the streets inside the rectangle lo..hi of the local frame."""
    c = frame.world(np.array([[lo[0], lo[1]], [hi[0], lo[1]], [hi[0], hi[1]], [lo[0], hi[1]]]))
    r0, r1 = np.floor(c.min(0) / REGION).astype(int), np.floor(c.max(0) / REGION).astype(int)
    out = []
    for r in ((x, n) for x in range(r0[0], r1[0] + 1) for n in range(r0[1], r1[1] + 1)):
        if region(*r):
            v, t = region(*r)
            q = np.column_stack([frame.local(v[:, :2]), v[:, 2] - base])[t]
            out.append(q[(q[:, :, :2].max(1) > lo).all(1) & (q[:, :, :2].min(1) < hi).all(1)])
    if not out:
        raise ValueError(f"no ground of the city at {frame.o}")
    return np.concatenate(out)


def model(name):
    meta, a = container.read(LANDMARKS / f"{name}.bin")
    u = meta["unit"]
    axes = lambda v: np.column_stack([v[:, 0], -v[:, 2].astype(np.int64), v[:, 1]]) * u                      # game axes -> x, y, z of the kit
    seen = axes(a["v0"].reshape(-1, 8))[a["i0"].reshape(-1, 3).astype(np.int64)]
    mat = a["v0"].reshape(-1, 8)[a["i0"].reshape(-1, 3)[:, 0], 6].astype(np.int64) & 255
    solid = axes(a["cv"].reshape(-1, 3))[a["ci"].reshape(-1, 3).astype(np.int64)] if "cv" in a else np.zeros((0, 3, 3))
    free = axes(a["nv"].reshape(-1, 3))[a["ni"].reshape(-1, 3).astype(np.int64)] if "nv" in a else np.zeros((0, 3, 3))
    return meta, seen, mat, free, solid


def on(t, u, within=0.01):
    """Which triangles t are parts of one of the triangles u?  (The light bake has cut those of the file into smaller ones.)"""
    c, out = t.mean(1), np.zeros(len(t), bool)
    a, e, f = u[:, 0], u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
    n = np.cross(e, f)
    size = np.linalg.norm(n, axis=1)
    ok = size > 1e-9
    a, e, f, n, lo, hi = a[ok], e[ok], f[ok], n[ok] / size[ok, None], u[ok].min(1) - within, u[ok].max(1) + within
    ee, ef, ff = (e * e).sum(1), (e * f).sum(1), (f * f).sum(1)
    d = ee * ff - ef * ef
    for i in np.array_split(np.arange(len(c)), max(1, len(c) * len(a) // 2000000)):
        p, j = np.nonzero(((c[i][:, None] >= lo) & (c[i][:, None] <= hi)).all(2))
        q = c[i][p] - a[j]
        x, y = (q * e[j]).sum(1), (q * f[j]).sum(1)
        s, w = (ff[j] * x - ef[j] * y) / d[j], (ee[j] * y - ef[j] * x) / d[j]
        hit = (np.abs((q * n[j]).sum(1)) < within) & (s > -0.02) & (w > -0.02) & (s + w < 1.02)
        out[i[p[hit]]] = True
    return out


def apart(p, of, near):
    """Which of the points p have no point of `of` within `near` metres.  Exact, for few points; kit.reach.missing is the quick look."""
    if not len(p) or not len(of):
        return np.ones(len(p), bool)
    lo = p.min(0) - 2 * near
    size = np.ceil((p.max(0) + 2 * near - lo) / near).astype(np.int64) + 1
    code = lambda c: (c[:, 0] * size[1] + c[:, 1]) * size[2] + c[:, 2]
    of = of[((of > lo) & (of < p.max(0) + 2 * near)).all(1)]
    v = code(np.floor((of - lo) / near).astype(np.int64))
    order = np.argsort(v)
    v, of, c, gone = v[order], of[order], np.floor((p - lo) / near).astype(np.int64), np.arange(len(p))
    for step in sorted(np.ndindex(3, 3, 3), key=lambda o: sum((i - 1) ** 2 for i in o)):
        want = code(c[gone] + step - 1)
        first, last = np.searchsorted(v, want), np.searchsorted(v, want, side="right")
        n = last - first
        k = np.repeat(np.arange(len(gone)), n)
        j = np.arange(len(k)) - np.repeat(np.cumsum(n) - n, n) + np.repeat(first, n)
        there = np.zeros(len(gone), bool)
        there[k[((p[gone[k]] - of[j]) ** 2).sum(1) < near ** 2]] = True
        gone = gone[~there]
    out = np.zeros(len(p), bool)
    out[gone] = True
    return out


# ---- one landmark ---------------------------------------------------------------------------------------------------------------------------
class Scene(Reach):
    def __init__(self, name):
        self.meta, self.seen, self.mat, self.free, self.solid = model(name)
        place, v = self.meta["place"], self.seen.reshape(-1, 3)
        super().__init__(city_ground(Frame(place), place["y"], v.min(0)[:2] - MARGIN, v.max(0)[:2] + MARGIN), self.seen)

    def compare(self):
        """-> open surface and invisible walls: points [n, 3] and the numbers of their triangles; square metres left out because they are not solid on purpose"""
        solid, sk = self.near(self.solid)
        out = []
        for p, k, other in ((self.wall, self.of, solid), (solid, sk, self.wall)):
            gone = np.flatnonzero(missing(p, other, SURE))
            gone = gone[self.beside(p[gone], LOW, HIGH)]
            gone = gone[apart(p[gone], other, NEAR)]
            gone = gone[self.tall(p[gone], TALL)]
            out.append((p[gone], k[gone]))
        (p, k), unseen = out
        of, back = np.unique(k, return_inverse=True)
        free = on(self.seen[of], self.free)[back.reshape(-1)]
        return (p[~free], k[~free]), unseen, np.count_nonzero(free) / PER


def places(p, side=4.0):
    c, n = np.unique(np.round(p / side).astype(int), axis=0, return_counts=True)
    return [(*(c[i] * side).astype(int).tolist(), round(float(n[i]) / PER, 1)) for i in np.argsort(-n)[:6]]


def check(name):
    t = time.process_time()
    s = Scene(name)
    (a, k), (b, _), free = s.compare()
    mats = [p["name"] for p in s.meta["palette"]]
    by = sorted(((round(float((s.mat[k] == i).sum()) / PER, 1), mats[i]) for i in np.unique(s.mat[k])), reverse=True)
    return {"name": name, "open": len(a) / PER, "invisible": len(b) / PER, "free": free, "floor": len(s.floors.cell) * CELL ** 2, "triangles": len(s.solid),
            "materials": by[:6], "open_at": places(a), "invisible_at": places(b), "seconds": time.process_time() - t}


def names():
    """All landmarks, neighbours one after the other, because each process keeps the regions that it has read."""
    at = {f.stem: json.loads(f.read_text())["place"] for f in LANDMARKS.glob("*.json") if f.stem != "index"}
    return sorted(at, key=lambda n: (at[n]["x"] // REGION, at[n]["z"] // REGION, n))


def main():
    want = [a for a in sys.argv[1:] if a != "-v"]
    with Pool(2) as pool:
        rows = pool.map(check, want or names(), chunksize=4)
    bad = [r["name"] for r in rows if r["open"] > OPEN or r["invisible"] > INVISIBLE]
    for r in sorted(rows, key=lambda r: -r["open"]):
        if "-v" in sys.argv or r["name"] in bad:
            print(f"{r['name']:26s} open {r['open']:6.1f} m2   invisible {r['invisible']:6.1f} m2   {r['triangles']:6d} triangles   floor {r['floor']:7.0f} m2   not solid on purpose {r['free']:5.1f} m2")
            if "-v" in sys.argv:
                print("     ", ", ".join(f"{m} {a}" for a, m in r["materials"]), "| x, y, z, m2:", r["open_at"], "| invisible:", r["invisible_at"], f"| {r['seconds']:.1f} s")
    print(f"{len(rows)} landmarks: open {sum(r['open'] for r in rows):.0f} m2, invisible {sum(r['invisible'] for r in rows):.0f} m2, {sum(r['seconds'] for r in rows):.0f} s of processor time")
    if bad:
        raise SystemExit(f"over the limit of {OPEN:.0f} m2 open or {INVISIBLE:.0f} m2 invisible: {', '.join(bad)}")


if __name__ == "__main__":
    main()
