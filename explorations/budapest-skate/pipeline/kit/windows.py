"""The size of every window, written into its corners, so that the shader can draw a frame all round it, divide it into equal parts and hang curtains inside (landmarkWindow() in web/src/world/models.js).

A window is a group of faces of one material of the kind "window" that hang together and have the same number (aux of k.mesh) and one net of texture coordinates; it may be level, round or curved.
Each of its corners [x, y, z, normal, u, v, material | sky, floodlight | lamp] (pack() in kit.py) keeps its place, and gets
    u, v          centimetres from the lower left corner of the window plus MARGIN, plus STEP times five more bits, minus 32768
    floodlight    eight bits; a window needs no floodlight, it shines by itself
    lamp          six bits for the number of the window, two for the form of its head (HEADS)
The eighteen bits hold width and height in units of UNIT centimetres; the net is stretched by less than half a unit, so that the right edge of the window lies where the shader expects it.
Materials without bars, with a window wider or higher than MOST, or with bars thicker than THICK (they stand for walls) stay as they are and are drawn as before.

kit.export does this for new models, pack_landmarks.py for finished files that do not have it yet.  In the palette the word "sized" tells which materials have it; "inside" what one sees behind the glass
(home: curtains and blinds, hall: a shop or a hall, plain: small panes in lead or a dark church), "sash" how the window is divided (grid: by the size of the pattern, transom: two casements under a light
of their own), "wood" which share of the windows is frame and bars.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

WINDOW, PANES = 1, 7                                                # as KINDS and PATTERNS in kit.py
UNIT, STEP, MARGIN = 4, 2048, 4                                     # centimetres; the margin keeps the edges away from the next step
MOST, THICK = (STEP - 2 * MARGIN) / 100, 0.25                       # metres
HEADS = ["level", "flat curve", "round", "round window"]
FRAME = (1.3, 0.02)                                                 # width of the outer frame: times the width of the bars, plus metres (as in models.js)
INSIDE, SASH = ("home", "hall", "plain"), ("grid", "transom")
DARK = ("church", "cathedral", "synagogue", "basilica", "bastion", "chapel", "tower")          # names of buildings whose windows have no curtains


def inside(p, name):
    """What one sees behind the glass of a material whose script does not say it."""
    if "inside" in p:
        return p["inside"]
    if max(p["size"]) <= 0.6 or any(w in name for w in DARK):
        return "plain"
    return "hall" if p["lit"] >= 0.75 or p["name"] == "shop" else "home"


def _light(v):
    return v[:, 6:].copy().view(np.uint8).reshape(-1, 4)            # material, sky, floodlight, lamp


class _Level:
    """The windows of one level."""

    def __init__(self, v, f, able):
        self.v = np.array(v, np.int16).reshape(-1, 8)
        f = np.asarray(f, np.int64).reshape(-1, 3)
        self.b = b = _light(self.v)
        self.f = f = f[able[b[f[:, 0], 0]]]
        self.n = 0
        if not len(f):
            return
        key = np.column_stack([self.v[:, :3], self.v[:, 4:6], b[:, 0], b[:, 3]])
        w = np.unique(key[f.reshape(-1)], axis=0, return_inverse=True)[1].reshape(-1, 3)
        m = int(w.max()) + 1
        c = connected_components(coo_matrix((np.ones(2 * len(w)), (w[:, :2].reshape(-1), w[:, 1:].reshape(-1))), shape=(m, m)), directed=False)[1]
        self.part = np.unique(c[w[:, 0]], return_inverse=True)[1].reshape(-1)
        self.n = n = int(self.part.max()) + 1
        self.uv = self.v[:, 4:6].astype(float)
        self.lo, hi = np.full((n, 2), 1e9), np.full((n, 2), -1e9)
        corner, at = np.repeat(self.part, 3), f.reshape(-1)
        np.minimum.at(self.lo, corner, self.uv[at]); np.maximum.at(hi, corner, self.uv[at])
        self.size = np.maximum(hi - self.lo, 1)                     # centimetres
        self.mat = np.zeros(n, int)
        self.mat[self.part] = b[f[:, 0], 0]
        self.of = np.full(len(self.v), -1)
        self.of[at] = corner

    def large(self):
        return {int(m) for m in np.unique(self.mat[(self.size > MOST * 100).any(1)])} if self.n else set()

    def heads(self):
        order = np.argsort(self.part, kind="stable")
        ends = np.searchsorted(self.part[order], np.arange(self.n + 1))
        out = np.zeros(self.n, int)
        for q in range(self.n):
            t = self.uv[self.f[order[ends[q]:ends[q + 1]]]] - self.lo[q]
            out[q] = _head(t, *self.size[q])
        return out

    def written(self, sized):
        """The corners with the sizes of the windows of these materials"""
        v = self.v.copy()
        if not self.n:
            return v
        units = np.clip(np.round(self.size / UNIT), 1, 511).astype(int)
        use = np.flatnonzero(self.of >= 0)
        use = use[np.isin(self.mat[self.of[use]], list(sized))]
        q = self.of[use]
        w, h = units[q].T
        net = np.round((self.uv[use] - self.lo[q]) * (units[q] * UNIT) / self.size[q]).astype(int) + MARGIN
        v[use, 4:6] = net + np.column_stack([w >> 8 | (h & 15) << 1, h >> 4]) * STEP - 32768
        b = self.b.copy()
        b[use, 2] = w & 255
        b[use, 3] = b[use, 3] >> 2 | self.heads()[q] << 6
        v[:, 6:] = np.ascontiguousarray(b).reshape(-1).view(np.int16).reshape(-1, 2)
        return v

    def wood(self, palette):
        """{material: share of its windows that is frame and bars}"""
        whole, free = np.zeros(len(palette)), np.zeros(len(palette))
        for (w, h), m in zip(self.size / 100 if self.n else (), self.mat if self.n else ()):
            p = palette[m]
            rim, n = FRAME[0] * p["line"] + FRAME[1], [max(1, round(w / p["size"][0])), max(1, round(h / p["size"][1]))]
            whole[m] += w * h
            free[m] += max(w - 2 * rim, 0) * max(h - 2 * rim, 0) * max(0, 1 - (n[0] - 1) * p["line"] / w) * max(0, 1 - (n[1] - 1) * p["line"] / h)
        return {m: round(float(1 - free[m] / whole[m]), 3) for m in np.flatnonzero(whole)}


def _head(t, w, h):
    """Form of a window; t: its triangles [n, 3, 2], centimetres from its lower left corner"""
    a, b = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    missing = (w * h - np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2) / (w * w)        # what the head cuts off, in squares of the width: 0.06 flat curve, 0.11 half circle (0.13 with five sides)
    foot = all((np.abs(t.reshape(-1, 2) - q).max(1) < 6).any() for q in ((0, 0), (w, 0)))
    if missing < 0.02:
        return 0
    if not foot:
        return 3 if missing < 0.3 * h / w else 0
    return 1 if missing < 0.085 else 2 if missing < 0.3 else 0


def measured(levels, palette, name, only=None):
    """levels: [(corners, triangles), ...] as pack() in kit.py gives them. -> [corners, ...] with the sizes of the windows in them, palette that says so.
    only: numbers of the materials that have to be sized, because other levels of the same file are (an error if one cannot)"""
    able = np.zeros(256, bool)
    for i, p in enumerate(palette):
        able[i] = p["kind"] == WINDOW and p["pattern"] == PANES and p["line"] <= THICK and not p.get("sized") and (only is None or i in only)
    read = [_Level(v, f, able) for v, f in levels]
    sized = {int(i) for i in np.flatnonzero(able)} - set().union(*(r.large() for r in read))
    if only is not None and sized != set(only):
        raise ValueError(f"{name}: the windows of {[palette[i]['name'] for i in set(only) - sized]} have sizes in the other levels and are too large for it here; export the model in full")
    wood = read[0].wood(palette)
    new = [{**p, "sized": True, "inside": inside(p, name), "wood": wood.get(i, 0.3)} if i in sized else p for i, p in enumerate(palette)]
    return [r.written(sized) for r in read], new



def unmeasured(palette):
    """The palette of a file as its script has it, without what measured() adds"""
    return [{k: v for k, v in p.items() if not (p.get("sized") and k in ("sized", "wood", "inside"))} for p in palette]
