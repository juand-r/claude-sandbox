"""The coarse levels of the landmarks get the colours that the fine level shows.

A coarse level leaves out windows, joints and ledges and has no dark recesses, so in the same light it is lighter than the fine one, and the building changes its colour at 220 and 900 m.
pack_landmarks.py calls matched(): both levels are drawn from VIEWS sides, and for each material of the coarse one the fine one is looked at in the same pixels.  Where the two means differ,
the corners of the coarse level get a copy of the material with a colour that makes up for it.  The scripts of the landmarks and the geometry stay as they are.

    python landmark_colours.py [name ...]        table of the differences, without and with the correction (changes nothing); exit code 1 if one of them is above LIMIT afterwards
"""
import ctypes
import subprocess
import sys

import numpy as np

import common
import container

SOURCE, LIBRARY = common.ROOT / "pipeline" / "landmark_colours.cpp", common.BUILD / "bin" / "landmark_colours.so"
SIZE = 256                                                       # pixels of a view along its longer side
VIEWS = [(a, e) for a in range(0, 360, 45) for e in (6, 35)]     # compass direction of the eye and its height over the horizon, degrees: from the street and from the air
SUN = (0.75, 40)                                                 # the sun stands this many radians beside the eye and this many degrees high
SKY, DIRECT = 0.45, 0.9                                          # light of the open sky on a level surface and of the sun, against each other
SOLID, WINDOW, GLASS, LIGHT = 0, 1, 2, 3                         # kinds of material, as KINDS in kit.py
ROOM, CURTAIN = np.array([0.42, 0.40, 0.35]), 0.25               # applyWindow() in models.js: colour of the curtains and their share of the glass
MIRROR = np.array([0.045, 0.055, 0.075])                         # what glass sends back of the sky, on the average of all directions
LEAST_PIXELS = 60                                                # a material that is seen in fewer pixels keeps its colour
GAIN = (0.45, 1.7)                                               # limits of the correction
WORTH = 0.04                                                     # a smaller change is not worth a new material
MATERIALS = 64                                                   # of a model, as in kit.py and models.js
LIMIT = 6.0                                                      # allowed difference of the mean colours (CIELAB); 2 is just seen side by side


def library():
    if not LIBRARY.exists() or LIBRARY.stat().st_mtime < SOURCE.stat().st_mtime:
        LIBRARY.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["g++", "-O2", "-shared", "-fPIC", "-std=c++17", "-o", str(LIBRARY), str(SOURCE)], check=True)
    lib = ctypes.CDLL(str(LIBRARY))
    f, i = np.ctypeslib.ndpointer(np.float32, flags="C"), np.ctypeslib.ndpointer(np.int32, flags="C")
    lib.draw.argtypes, lib.draw.restype = [f, f, i, ctypes.c_int, ctypes.c_int, ctypes.c_int, f, i, f], None
    return lib


def to_linear(c):
    c = np.asarray(c, float)
    return np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)


def to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c > 0.0031308, 1.055 * c ** (1 / 2.4) - 0.055, c * 12.92)


def lab(c):
    """Linear colour with 1 = white -> CIELAB"""
    x = np.asarray(c) @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]]) / np.array([0.9505, 1.0, 1.089])
    f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def mean_colour(p):
    """What a material of the palette shows on the average, linear: the share of its joints, bars and second colours as in applyPattern() and applyWindow() of models.js"""
    c, c2, c3 = (to_linear(p[k]) for k in ("color", "color2", "color3"))
    w, h = p["size"]
    joint = min(1.0, p["line"] / w + p["line"] / h)
    if p["kind"] == WINDOW:
        glass = (c * 0.85) * (1 - CURTAIN) + ROOM * CURTAIN
        return glass + (c2 - glass) * (joint if p["pattern"] == 7 else 0)
    share = {1: 0.8 * joint * p["strength"], 2: 0.8 * joint * p["strength"], 9: 0.8 * joint * p["strength"], 6: 0.8 * joint, 8: 0.75 * min(1.0, 2.5 * joint), 10: h / (w + h)}.get(p["pattern"], 0)
    if p["pattern"] == 4:                                        # diamonds of three colours: the third fills 1 - 0.8 ^ 2
        return (c + c2) / 2 * 0.64 + c3 * 0.36
    return c + (c2 - c) * share


class Level:
    def __init__(self, v, i, unit):
        """v: corners [n, 8] as pack() of the kit writes them; i: corners of the triangles"""
        self.v = v.reshape(-1, 8)
        self.f = i.reshape(-1, 3).astype(np.int32)
        self.p = np.ascontiguousarray(self.v[:, :3] * unit, np.float32)
        b = self.v[:, 3:4].copy().view(np.int8).reshape(-1, 2).astype(float)
        n = np.column_stack([b[:, 0], 127 - np.abs(b).sum(1), b[:, 1]])
        low = np.maximum(-n[:, 1], 0)
        n[:, 0] -= np.where(n[:, 0] >= 0, 1, -1) * low
        n[:, 2] -= np.where(n[:, 2] >= 0, 1, -1) * low
        self.n = n / np.linalg.norm(n, axis=1)[:, None]
        light = self.v[:, 6:].copy().view(np.uint8).reshape(-1, 4)
        self.mat, self.sky = light[self.f[:, 0], 0].astype(int), light[:, 1] / 255

    def views(self, lib, lo, hi):
        """Material (-1: nothing) and light of the pixels of all views"""
        mats, lits = [], []
        c, r = (lo + hi) / 2, float(np.linalg.norm(hi - lo)) / 2
        scale = SIZE / (2 * r)
        for az, el in VIEWS:
            a, e = np.radians(az), np.radians(el)
            to = np.array([np.sin(a) * np.cos(e), np.sin(e), -np.cos(a) * np.cos(e)])           # towards the eye; x east, y up, z south
            right = np.cross([0, 1, 0], to)
            right /= np.linalg.norm(right)
            up = np.cross(to, right)
            s, h = a + SUN[0], np.radians(SUN[1])
            sun = np.array([np.sin(s) * np.cos(h), np.sin(h), -np.cos(s) * np.cos(h)])
            light = np.ascontiguousarray(SKY * self.sky + DIRECT * np.maximum(self.n @ sun, 0) * np.minimum(1, 2 * self.sky), np.float32)             # a corner that hardly sees the sky hardly sees the sun
            m = np.array([[*(right * scale), SIZE / 2 - right @ c * scale], [*(up * scale), SIZE / 2 - up @ c * scale], [*-to, to @ c]], np.float32)
            tri, lit = np.empty(SIZE * SIZE, np.int32), np.empty(SIZE * SIZE, np.float32)
            lib.draw(self.p, light, self.f, len(self.f), SIZE, SIZE, m, tri, lit)
            mats.append(np.where(tri >= 0, self.mat[tri], -1))
            lits.append(lit)
        return np.concatenate(mats), np.concatenate(lits)


def shown(mats, lits, colours, kinds):
    """Colour of the pixels, black where nothing is"""
    return np.where(mats[:, None] >= 0, colours[mats] * lits[:, None] + MIRROR * np.isin(kinds[mats], (WINDOW, GLASS))[:, None], 0)


def gap(a, b, seen_a, seen_b):
    """Difference of the mean colours of two levels, CIELAB; the worst of all views counts half"""
    k = SIZE * SIZE
    one = [np.linalg.norm(lab(a[i:i + k][seen_a[i:i + k]].mean(0)) - lab(b[i:i + k][seen_b[i:i + k]].mean(0))) for i in range(0, len(a), k) if seen_a[i:i + k].any() and seen_b[i:i + k].any()]
    return float(np.mean(one)), float(np.max(one))


def matched(meta, arrays, levels=(1, 2)):
    """-> palette with the new materials, {level: its corners with them}, {level: [mean, worst difference before, mean, worst after]}"""
    lib = library()
    palette = [dict(p) for p in meta["palette"]]
    lo, hi = np.array(meta["min"], float), np.array(meta["max"], float)
    kinds, colours = np.array([p["kind"] for p in palette]), np.array([mean_colour(p) for p in palette])
    m0, l0 = Level(arrays["v0"], arrays["i0"], meta["unit"]).views(lib, lo, hi)
    fine = shown(m0, l0, colours, kinds)
    out, table, wishes = {}, {}, []
    for q in levels:
        level = Level(arrays[f"v{q}"], arrays[f"i{q}"], meta["unit"])
        m, l = level.views(lib, lo, hi)
        coarse, both = shown(m, l, colours, kinds), (m >= 0) & (m0 >= 0)
        table[q] = [*gap(fine, coarse, m0 >= 0, m >= 0)]
        out[q] = (level.v.copy(), m, l)
        for k in np.unique(m[both]):
            here = both & (m == k)
            n = int(here.sum())
            if kinds[k] != SOLID or n < LEAST_PIXELS:
                continue
            gain = np.clip(fine[here].mean(0) / np.maximum(coarse[here].mean(0), 1e-4), *GAIN)
            if np.abs(gain - 1).max() > WORTH:
                wishes.append((n * float(np.abs(gain - 1).max()), q, int(k), gain))
    wishes.sort(key=lambda w: -w[0])
    new = {q: {} for q in levels}
    for _, q, k, gain in wishes[:MATERIALS - len(palette)]:      # if there are too many, those that are seen least go without
        p = {**palette[k], "name": f"{palette[k]['name']}@{q}"}
        for c in ("color", "color2", "color3"):
            p[c] = [round(float(x), 4) for x in to_srgb(to_linear(p[c]) * gain)]
        new[q][k] = len(palette)
        palette.append(p)
    kinds, colours = np.array([p["kind"] for p in palette]), np.array([mean_colour(p) for p in palette])
    corners = {}
    for q in levels:
        v, m, l = out[q]
        to = np.arange(len(palette))
        to[list(new[q])] = list(new[q].values())
        b = v[:, 6:].copy().view(np.uint8).reshape(-1, 4)
        b[:, 0] = to[b[:, 0]]
        v[:, 6:] = b.reshape(-1).view(v.dtype).reshape(-1, 2)
        corners[q] = v
        table[q] += gap(fine, shown(np.where(m >= 0, to[m], -1), l, colours, kinds), m0 >= 0, m >= 0)
    return palette, corners, table


def main():
    folder = common.DATA / "landmarks"
    names = sys.argv[1:] or sorted(p.stem for p in folder.glob("*.json") if p.stem != "index")
    bad = []
    print(f"{'':26}level 1: mean, worst view, corrected     level 2: the same            materials")
    for name in names:
        meta, a = container.read(folder / f"{name}.bin")
        palette, _, t = matched(meta, a)
        bad += [name] * (max(t[1][2], t[2][2]) > LIMIT)
        print(f"{name:26}" + "    ".join("{:5.1f} {:5.1f} -> {:5.1f} {:5.1f}".format(*t[q]) for q in (1, 2)) + f"     {len(meta['palette'])} -> {len(palette)}", flush=True)
    print(f"{len(bad)} above {LIMIT}: {', '.join(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
