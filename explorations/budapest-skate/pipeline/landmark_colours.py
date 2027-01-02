"""The coarse levels of the landmarks get the colours that the fine level shows.

A coarse level leaves out windows, joints and ledges and has no dark recesses, so in the same light it is lighter than the fine one, and the building changes its colour at 220 and 900 m.
pack_landmarks.py calls matched(): both levels are drawn from VIEWS sides, and for each material of the coarse one the fine one is looked at in the same pixels.  Where the two means differ,
the corners of the coarse level get a copy of the material with a colour that makes up for it.  The scripts of the landmarks and the geometry stay as they are.

    python landmark_colours.py [name ...]        table of the differences, without and with the correction (changes nothing); exit code 1 if one of them is above LIMIT afterwards
"""
import ctypes
import sys

import numpy as np

import common
import container
import landmark_light as light

SOURCE, LIBRARY = common.REPO / "pipeline" / "landmark_colours.cpp", common.BUILD / "bin" / "landmark_colours.so"
SIZE = 256                                                       # pixels of a view along its longer side
VIEWS = [(a, e) for a in range(0, 360, 45) for e in (6, 35)]     # compass direction of the eye and its height over the horizon, degrees: from the street and from the air
SUN = (0.75, 40)                                                 # the sun stands this many radians beside the eye and this many degrees high
SKY, DIRECT = 0.45, 0.9                                          # light of the open sky on a level surface and of the sun, against each other
SOLID, WINDOW, GLASS, LIGHT = 0, 1, 2, 3                         # kinds of material, as KINDS in kit.py
SECOND_STONE = 0.275                                             # share of the third colour in stone of two colours, as in models.js
CARVED = [0.37, 0.29, 0.27, 0.46, 0.35, 0.49, 0.32, 0.24, 0.43]    # share of the second colour in carved ornament, for each motif, as in models.js
LATTICE = 12                                                     # the pattern with holes, as in PATTERNS of kit.py
ROOM, CURTAIN = np.array([0.42, 0.40, 0.35]), 0.25               # applyWindow() in models.js: colour of the curtains and their share of the glass
BEHIND = {"home": np.array([0.30, 0.35, 0.21]), "hall": np.array([0.60, 0.05, 0]), "plain": np.array([0.90, 0, 0])}        # landmarkWindow() in models.js, mean of all numbers of windows: shares of the tone of the glass, of curtains and of blinds
THROUGH_GLASS = 0.60                                            # as in models.js
CLOTH, BLIND = np.array([0.64, 0.62, 0.58]) * THROUGH_GLASS, np.array([0.62, 0.59, 0.53])          # a curtain in its folds behind the glass; the blinds where the script gives no colour
MIRROR = np.array([0.045, 0.055, 0.075])                         # what glass sends back of the sky, on the average of all directions
GROUND_SHINE, STONE = 0.32, 0.4                                   # sky_light(): what bakePoint() in kit/meshtool.cpp counts for the ground, against the sky; light that weathered stone gives back
LEAST_PIXELS = 60                                                # a material that is seen in fewer pixels keeps its colour
GAIN = (0.2, 5.0)                                                # limits of the correction: a wall that stands for an open portal becomes as dark as the portal, a deck without its asphalt as light as the asphalt
WORTH = 0.04                                                     # a smaller change is not worth a new material
MATERIALS = 64                                                   # of a model, as in kit.py and models.js
LIMIT = 6.0                                                      # allowed difference of the mean colours (CIELAB); 2 is just seen side by side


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


def sky_light(baked, up):
    """Light of an even sky on a corner, 1 on open level ground, as the game has it: openness() and hollow() in models.js, then half of the sky for an upright face.  up: height of the normal, 1 = level."""
    sees = 0.5 * (1 + up)
    open_ = np.minimum(baked / (sees + 0.5 * GROUND_SHINE * (1 - up)), 1)
    return sees * open_ / (1 - STONE * (1 - open_))


def mean_colour(p):
    """What a material of the palette shows on the average, linear: the share of its joints, bars and second colours as in applyPattern() and applyWindow() of models.js"""
    c, c2, c3 = (to_linear(p[k]) for k in ("color", "color2", "color3"))
    w, h = p["size"]
    joint = min(1.0, p["line"] / w + p["line"] / h)
    if p.get("sized"):
        glass = BEHIND[p["inside"]] @ np.array([c, CLOTH, (c3 if p.get("blind") else BLIND) * THROUGH_GLASS])
        return glass + (c2 - glass) * p["wood"]
    if p["kind"] == WINDOW:
        glass = (c * 0.85) * (1 - CURTAIN) + ROOM * CURTAIN
        return glass + (c2 - glass) * (joint if p["pattern"] == 7 else 0)
    share = {**dict.fromkeys((1, 2, 7, 9), 0.8 * joint * p["strength"]), 6: 0.8 * joint, 8: 0.75 * min(1.0, 2.5 * joint), 10: h / (w + h)}.get(p["pattern"], 0)
    if p["pattern"] == 15:
        share = CARVED[int(p["texScale"])]
    if p["pattern"] == 4:                                        # diamonds of three colours: the third fills 1 - 0.8 ^ 2
        return (c + c2) / 2 * 0.64 + c3 * 0.36
    if p.get("second"):
        c = c + (c3 - c) * SECOND_STONE
    return c + (c2 - c) * share


class Level:
    def __init__(self, v, i, unit, palette):
        """v: corners [n, 8] as pack() of the kit writes them; i: corners of the triangles"""
        self.v = v.reshape(-1, 8)
        self.f = np.ascontiguousarray(i.reshape(-1, 3), np.int32)
        self.p = np.ascontiguousarray(self.v[:, :3] * unit, np.float32)
        self.n = light.normals(self.v)
        b = light.light_bytes(self.v)
        self.mat, self.sky = b[self.f[:, 0], 0].astype(int), b[:, 1] / 255
        self.uv = np.ascontiguousarray(self.v[:, 4:6] / 100, np.float32)                       # kept in hundredths
        self.holes = np.ascontiguousarray(np.array([[*p["size"], p["line"] if p["pattern"] == LATTICE else 0] for p in palette], np.float32)[self.mat])

    def views(self, draw, lo, hi):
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
            lit_corners = np.ascontiguousarray(SKY * sky_light(self.sky, self.n[:, 1]) + DIRECT * np.maximum(self.n @ sun, 0) * np.minimum(1, 2 * self.sky), np.float32)             # a corner that hardly sees the sky hardly sees the sun
            m = np.array([[*(right * scale), SIZE / 2 - right @ c * scale], [*(up * scale), SIZE / 2 - up @ c * scale], [*-to, to @ c]], np.float32)
            tri, lit = np.empty(SIZE * SIZE, np.int32), np.empty(SIZE * SIZE, np.float32)
            draw(self.p, lit_corners, self.uv, self.holes, self.f, len(self.f), SIZE, SIZE, m, tri, lit)
            mats.append(np.where(tri >= 0, self.mat[tri], -1))
            lits.append(lit)
        return np.concatenate(mats), np.concatenate(lits)


def shown(mats, lits, colours, kinds):
    """Colour of the pixels, black where nothing is"""
    return np.where(mats[:, None] >= 0, colours[mats] * lits[:, None] + MIRROR * np.isin(kinds[mats], (WINDOW, GLASS))[:, None], 0)


def gap(a, b, seen):
    """Difference of the mean colours of two levels in the pixels that both of them fill, CIELAB: mean of the views, worst view"""
    k = SIZE * SIZE
    views = [(slice(i, i + k), seen[i:i + k]) for i in range(0, len(seen), k) if seen[i:i + k].any()]
    if not views:
        raise ValueError("two levels of a model fill no pixel in common")
    one = [np.linalg.norm(lab(a[s][q].mean(0)) - lab(b[s][q].mean(0))) for s, q in views]
    return [float(np.mean(one)), float(np.max(one))]


def look(palette):
    """Kinds and mean colours of the materials"""
    return np.array([p["kind"] for p in palette]), np.array([mean_colour(p) for p in palette])


def tinted(p, gain, name):
    return {**p, "name": name, **{c: [round(float(x), 4) for x in to_srgb(to_linear(p[c]) * gain)] for c in ("color", "color2", "color3")}}


def matched(meta, arrays, levels=(1, 2)):
    """-> palette with the new materials, {level: its corners with them}, {level: [mean, worst difference before, mean, worst after]}"""
    f32, i32, n32 = np.ctypeslib.ndpointer(np.float32, flags="C"), np.ctypeslib.ndpointer(np.int32, flags="C"), ctypes.c_int
    draw = light.library(SOURCE, LIBRARY, "draw", [f32, f32, f32, f32, i32, n32, n32, n32, f32, i32, f32])
    palette = [dict(p) for p in meta["palette"]]
    lo, hi = np.array(meta["min"], float), np.array(meta["max"], float)
    kinds, colours = look(palette)
    m0, l0 = Level(arrays["v0"], arrays["i0"], meta["unit"], palette).views(draw, lo, hi)
    fine = shown(m0, l0, colours, kinds)
    seen, table, wishes = {}, {}, []
    for q in levels:
        level = Level(arrays[f"v{q}"], arrays[f"i{q}"], meta["unit"], palette)
        m, l = level.views(draw, lo, hi)
        coarse, both = shown(m, l, colours, kinds), (m >= 0) & (m0 >= 0)
        table[q], seen[q] = gap(fine, coarse, both), (level.v, m, l, both)
        for k in np.unique(m[both]):
            here = both & (m == k)
            n = int(here.sum())
            if kinds[k] != SOLID or n < LEAST_PIXELS:
                continue
            gain = np.clip(fine[here].mean(0) / np.maximum(coarse[here].mean(0), 1e-4), *GAIN)
            if np.abs(gain - 1).max() > WORTH:
                wishes.append((n * float(np.abs(gain - 1).max()), q, int(k), gain))
    wishes.sort(key=lambda w: -w[0])
    to = {q: np.arange(MATERIALS) for q in levels}
    for _, q, k, gain in wishes[:MATERIALS - len(palette)]:      # if there are too many, those that are seen least go without
        to[q][k] = len(palette)
        palette.append(tinted(palette[k], gain, f"{palette[k]['name']}@{q}"))
    kinds, colours = look(palette)
    corners = {}
    for q, (v, m, l, both) in seen.items():
        b = light.light_bytes(v)
        b[:, 0] = to[q][b[:, 0]]
        corners[q] = light.with_light(v, b)
        after = gap(fine, shown(np.where(m >= 0, to[q][m], -1), l, colours, kinds), both)
        if after[0] > table[q][0]:                                # glass and lamps cannot be corrected, and the rest does not make up for them
            corners[q], after = v, table[q]
        table[q] = [*table[q], *after]
    return palette, corners, table


def main():
    folder = common.DATA / "landmarks"
    names = sys.argv[1:] or sorted(p.stem for p in folder.glob("*.json") if p.stem != "index")
    bad = []
    print(f"{'':26}level 1: mean, worst view, corrected     level 2: the same            materials")
    for name in names:
        meta, a = container.read(folder / f"{name}.bin")
        for q in (0, 1, 2):
            a[f"v{q}"], _ = light.repaired(a[f"v{q}"], a[f"i{q}"], meta["unit"])
        palette, _, t = matched(meta, a)
        bad += [name] * (max(t[1][2], t[2][2]) > LIMIT)
        print(f"{name:26}" + "    ".join("{:5.1f} {:5.1f} -> {:5.1f} {:5.1f}".format(*t[q]) for q in (1, 2)) + f"     {len(meta['palette'])} -> {len(palette)}", flush=True)
    print(f"{len(bad)} above {LIMIT}: {', '.join(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
