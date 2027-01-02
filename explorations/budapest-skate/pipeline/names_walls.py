"""Walls of a region with their ground floors, as the game will draw them.  For pack_shops.py, which gives the shops their window axes, and pack_names.py, which hangs the signs on them.

    region = Region((rx, rn), fronts); wall = Wall(region, i); wall.cells[a]     the piece in window axis a of the ground floor

names_walls.mjs asks web/src/world/facade/layout.js for it, so signs and shop fronts always agree.
"""
import functools
import json
import os
import subprocess
from pathlib import Path

import numpy as np

import common
import container
import facade_table as T
from facade_designs import COLOURED, RULED
import packlib as P

HERE = Path(__file__).resolve().parent
AXES, HEAD, NO_GATE = 255, 4, 255                                   # window axes of a wall in the answer of names_walls.mjs, numbers before them, "no gate stands here by rule"
STREET_WALL, YARD, FIRE, OPEN = range(4)                                # kinds of walls, as in web/src/world/facade/layout.js
UNDER_FLOOR = 0.16                                                  # signs end this far below the first floor
LIFT_UNIT, LIFT_ZERO = 0.1, 128                                     # how far doors and shops are moved on a slope: as LIFT in web/src/world/facade/layout.js
SURROUND, GATE_SURROUND = (0.24, 0.085), (0.52, 0.17)               # width and depth of the mouldings round windows and shop fronts, and of pilasters and rough stones beside gates, arches and wooden shop fronts
BESIDE = 6.0                                                        # metres, see wall_at()
RELIEF, HANGS = 0.05, 14                                            # metres, step of relief(); rows of it below the piece: consoles of balconies reach 0.66 m below their floor
FLAT = (0.03, 0.13, 0.28)                                           # metres that a wall may stand out behind a sign: nothing, a moulding, a keystone
DOOR_LEAF = 2.0                                                     # metres above the step that stay free in front of a door (the arch over it may have an awning)
DOOR_ROOF = 0.4                                                     # what reaches farther out than this over a door is a roof
NO_FRONTS = np.zeros((0, 3), np.int16)
FRONTS = P.BUILD / "shop_fronts"                                    # not inside pack/: pack.py takes every folder there for a part of the city, and the game needs only "sf"
CLOSED, SECOND, AWNED, GATE, OLD = 1, 2, 4, 8, 16                   # flags of a shop front: as FRONT in web/src/world/facade/layout.js
WIDEST = 8                                                          # axes of one front, as there


def wall_at(walls, building, e, n, direction):
    """The wall of a building on which a point lies: (wall, metres from its start, its length), None if there is none.  Walls run from left to right for somebody who looks at them.
    Where a low neighbour stands before the wall, only its part above that roof is in the list: then the nearest part on the ground that looks the same way, at most BESIDE metres away."""
    w = walls.get(building)
    if not w or not building:
        return None
    a = np.array([x[:5] for x in w], float)
    d = a[:, 2:4] - a[:, :2]
    ln = np.maximum(np.hypot(*d.T), 1e-6)
    t = d / ln[:, None]
    u = np.clip(((np.array([e, n]) - a[:, :2]) * t).sum(1), 0, ln)
    off = np.hypot(*(a[:, :2] + t * u[:, None] - (e, n)).T)
    r = np.radians(direction)
    same = (t[:, 1] * np.sin(r) - t[:, 0] * np.cos(r)) >= 0.8      # looks the same way
    for good, reach in ((same & (a[:, 4] <= 1.0), BESIDE), (same, 0.6)):
        d = np.where(good, off, np.inf)
        k = int(d.argmin())
        if d[k] < reach:
            return k, float(u[k]), float(ln[k])
    return None


def light(colour):
    """How bright a colour of three numbers from 0 to 1 looks, 0 to 1"""
    return float(np.dot(colour, (0.299, 0.587, 0.114)))


def field(row, name):
    at, t = T.FIELDS[name]
    return (int(row[at]) | int(row[at + 1]) << 8 if t == "u16" else int(row[at])) / T.SCALE.get(name, 1)


@functools.lru_cache(1)
def pieces():
    """number of a piece -> (name, width and height of its cell, half width and top of its openings on the ground floor)"""
    import pack_pieces
    info = {p["name"]: p for p in json.loads((common.DATA / "pieces/pieces.json").read_text())["pieces"]}
    out = {0: ("plain", 3.0, 3.0, 0.0, 0.0)}
    for name, number in pack_pieces.layers().items():
        p = info[name]
        half = max([abs(o[0]) + o[2] / 2 for o in p["openings"]] or [0.0])
        out[number] = (name, *p["cell"], half, max([o[1] + o[3] for o in p["openings"]] or [0.0]))
    return out


@functools.lru_cache(None)
def relief(name):
    """How far a piece stands out of the wall: metres, [upwards, sideways] in steps of RELIEF over its cell and over what hangs below it (HANGS rows).  Each triangle of the near mesh counts as the rectangle round it."""
    import pack_pieces
    k, (w, h) = pack_pieces.layers()[name], next(p[1:3] for p in pieces().values() if p[0] == name)
    out = np.zeros((HANGS + round(h / RELIEF), round(w / RELIEF)), np.float32)
    a = container.read(common.DATA / "pieces/pieces.bin", (f"v{k}_0", f"i{k}_0"))[1]
    for t in a[f"v{k}_0"][:, :3][a[f"i{k}_0"].reshape(-1, 3)] / 1000 + (w / 2, HANGS * RELIEF, 0):
        (x0, y0), (x1, y1) = np.floor(t[:, :2].min(0) / RELIEF + 0.01).astype(int), np.ceil(t[:, :2].max(0) / RELIEF - 0.01).astype(int)
        part = out[max(y0, 0):max(y1, y0 + 1), max(x0, 0):max(x1, x0 + 1)]
        np.maximum(part, t[:, 2].max(), out=part)
    return out


@functools.lru_cache(1)
def fields_file():
    """The places of the fields of the table of houses, for names_walls.mjs."""
    f = FRONTS / "fields.json"
    FRONTS.mkdir(exist_ok=True)
    new = FRONTS / f"fields.{os.getpid()}"                          # in one step: the other half of the same command may be reading the old one
    new.write_text(json.dumps(T.FIELDS))
    new.replace(f)
    return f


class House:
    def __init__(self, row):
        self.row = row
        self.ground, self.eave, self.levels, self.h, self.seed, self.awning, self.cornice = (field(row, n) for n in ("ground", "eave", "levels", "groundH", "seed", "awning", "cornice"))
        self.floor = field(row, "floorH")
        at = T.FIELDS["base"][0]
        self.colour = light(row[at:at + 3] / 255)                   # of the ground floor
        self.top = self.h if self.levels > 1 else max(self.eave - self.cornice, 0.0)          # signs have to stay below it


class Region:
    """Walls, houses and ground floors of one region, as pack_buildings.py has packed them."""

    def __init__(self, r, fronts=NO_FRONTS):
        """fronts: array "sf" of the region (pack_shops.py)"""
        self.r = r
        with np.load(P.PACK / "buildings" / f"r_{r[0]}_{r[1]}.npz") as d:
            self._read(d["wl"], d["bt"], [d[k] for k in ("dw", "dc", "bp")], fronts)

    @classmethod
    def of(cls, wl, bt, design, fronts=NO_FRONTS):
        """The same for houses that are not packed (house_stage.py).  design: arrays dw, dc, bp"""
        region = cls.__new__(cls)
        region._read(wl, bt, design, fronts)
        return region

    def _read(self, wl, bt, design, fronts):
        self.wl, self.bt = wl, bt
        self.owner = np.concatenate([np.arange(len(self.bt) - len(design[2])), design[2].view(np.uint16)])          # row of the table -> house (one side of a house may have a row of its own)
        self.src = self.wl.view(np.uint16)
        self.at = {}
        for i in np.argsort(-self.src[:, 4].astype(int), kind="stable"):                     # of walls above each other the lowest one stays
            self.at[tuple(self.wl[i, :4])] = i
        head = np.array([len(self.wl), len(self.bt), len(fronts), *(len(a) for a in design)], np.uint32).tobytes()
        out = subprocess.run(["node", str(HERE / "names_walls.mjs"), str(fields_file())], input=head + self.wl.tobytes() + self.bt.tobytes() + fronts.tobytes() + b"".join(a.tobytes() for a in design), capture_output=True, check=False)
        if out.returncode:
            raise RuntimeError(out.stderr.decode())
        self.cells = np.frombuffer(out.stdout, np.uint8).reshape(len(self.wl), HEAD + 3 * AXES)
        self.plans, self.pairs, at = {}, {}, 0                      # wall -> what the ground floor of a designed front has in each axis, and which axes share a piece (PAIR in designed.js)
        for i, axes, storeys, flags in design[0].view(np.uint16).reshape(-1, 4).tolist():
            size = (axes & 255) * storeys
            if not flags & RULED:
                self.plans[i] = design[1][at:at + (axes & 255)]
                at += size
            if flags & COLOURED:
                self.pairs[i] = design[1][at:at + (axes & 255)] >> 4
                at += size
        self.houses, self.levels = {}, {}

    @functools.cached_property
    def sky(self):
        with np.load(P.PACK / "sky" / f"r_{self.r[0]}_{self.r[1]}.npz") as d:
            return d["sky"]

    def wall(self, w):
        """Row of a wall of walls.pkl, None if it was not packed."""
        k = (P.qx(w[0], self.r[0]), P.qz(w[1], self.r[1]), P.qx(w[2], self.r[0]), P.qz(w[3], self.r[1]))
        return self.at.get(tuple(int(v) for v in k))

    def home(self, i):
        """Number of the house in the region to which a wall belongs."""
        return int(self.owner[self.src[i, 6]])

    def house(self, i):
        k = int(self.src[i, 6])
        if k not in self.houses:
            self.houses[k] = House(self.bt[k])
        return self.houses[k]

    def level(self, walls, surface):
        """Reads the altitude of the pavement along these walls, once for all of them."""
        at = [np.linspace(0, w.length, max(2, int(np.ceil(w.length / 3)) + 1)) for w in walls]
        y = grounds([w.point(u, 1.0) for w, us in zip(walls, at) for u in us], surface)
        for w, us, ys in zip(walls, at, np.split(y, np.cumsum([len(a) for a in at])[:-1])):
            self.levels[w.i] = (us, ys)

    def sky_at(self, e, n):
        i = int(np.clip((e - self.r[0] * P.REGION) / 4, 0, 255))
        j = int(np.clip(((self.r[1] + 1) * P.REGION - n) / 4, 0, 255))
        return int(self.sky[j, i])


class Wall:
    """One wall with its ground floor: u = metres from its start, z = metres above floor 0 of the house."""

    def __init__(self, region, i, building=None):
        w, self.region, self.i = region.wl[i], region, i
        cx, cn = (region.r[0] + 0.5) * P.REGION, (region.r[1] + 0.5) * P.REGION
        self.a = np.array([cx + w[0] * P.XY_UNIT, cn - w[1] * P.XY_UNIT])
        b = np.array([cx + w[2] * P.XY_UNIT, cn - w[3] * P.XY_UNIT])
        self.length = float(np.hypot(*(b - self.a)))
        self.t = (b - self.a) / max(self.length, 1e-6)
        self.normal = np.array([self.t[1], -self.t[0]])
        self.house, self.kind = region.house(i), int(region.src[i, 7]) & 255
        self.bottom, self.top = region.src[i, 4] / 100 - self.house.ground, region.src[i, 5] / 100 - self.house.ground
        self.n, self.pier, self.gate = int(region.cells[i, 0]), region.cells[i, 1] * 0.02, int(region.cells[i, 2])
        self.cells = [pieces()[c] for c in region.cells[i, HEAD:HEAD + self.n]]
        self.lift = [(int(v) - LIFT_ZERO) * LIFT_UNIT if v else 0.0 for v in region.cells[i, HEAD + AXES:HEAD + AXES + self.n]]              # metres that the piece of an axis stands above floor 0
        self.over = [pieces()[c] for c in region.cells[i, HEAD + 2 * AXES:HEAD + 2 * AXES + self.n]]         # of the first upper floor
        self.step = (self.length - 2 * self.pier) / self.n if self.n else 0.0
        self.pair = region.pairs.get(i, np.zeros(self.n, np.uint8))
        self.roof = min(self.house.top, self.top - (self.house.cornice if self.house.levels == 1 else 0)) - UNDER_FLOOR

    def ground(self, u):
        """Altitude of the pavement in front of a place of this wall, in metres above floor 0; Region.level() has to have been called for it."""
        return float(np.interp(u, *self.region.levels[self.i])) - self.house.ground

    def middle(self, i):
        return self.pier + (i + 0.5) * self.step

    def centre(self, i):
        """Middle of the piece in an axis, which may go over two axes."""
        return self.middle(i) + (0.0, 0.5, -0.5)[self.pair[i]] * self.step

    def room(self, i):
        """Width of its field."""
        return self.step * (2 if self.pair[i] else 1)

    def axis(self, u):
        return int(np.clip((u - self.pier) / self.step, 0, self.n - 1))

    def scale(self, i):
        """How much the piece of an axis is stretched: sideways, upwards."""
        return self.stretch(self.cells[i], self.house.h, self.pair[i])

    def stretch(self, piece, tall, pair=0):
        """stretched() in layout.js; the windows of the upper floors may be wider (wide), which nobody here needs to know"""
        return float(min(1.7, 0.92 * 2 * self.step / piece[1]) if pair else np.clip(self.step / piece[1], 0.85, 1.12)), tall / piece[2]

    def openings_top(self, u0, u1):
        """Upper edge of the highest window or door between two places."""
        if not self.n:
            return 0.0
        return max([self.lift[i] + self.cells[i][4] * self.scale(i)[1] for i in range(self.axis(u0), self.axis(u1) + 1)])

    def stands(self, u0, u1, top):
        """How far the wall stands out between two places, for each step of RELIEF from floor 0 to top: the ground floor, and what hangs down from the balconies above it."""
        out = np.zeros(max(int(top / RELIEF + 0.01), 1))
        z = (np.arange(len(out)) + 0.5) * RELIEF
        for i in range(self.axis(u0), self.axis(u1) + 1) if self.n else ():
            for piece, foot, tall, pair, middle in ((self.cells[i], self.lift[i], self.house.h, self.pair[i], self.centre(i)), (self.over[i], self.house.h, self.house.floor, 0, self.middle(i))):
                if piece[0] == "plain":
                    continue
                m, (kx, kz) = relief(piece[0]), self.stretch(piece, tall, pair)
                c0, c1 = (((u - middle) / kx + piece[1] / 2) / RELIEF for u in (u0, u1))
                part = m[:, max(int(c0), 0):max(int(np.ceil(c1)), 0)]
                row = np.floor((z - foot) / kz / RELIEF).astype(int) + HANGS
                on = (row >= 0) & (row < len(m))
                if part.shape[1]:
                    out[on] = np.maximum(out[on], part.max(1)[row[on]])
        return out

    def strip(self, u0, u1, low, least, up=0.0):
        """Where a flat sign fits above low: (lower edge, upper edge, metres that the wall stands out behind it), None if no strip is so high.  As flat as possible; in front of a keystone or a moulding where it must be.
        up: how far the shop or the door below the sign was moved up on a slope; the windows above it are left out then."""
        p = self.stands(u0, u1, self.roof + max(up, 0.0))
        k0, k1 = int(np.ceil(low / RELIEF - 0.01)), len(p)
        for most in FLAT:
            edge = np.flatnonzero(np.diff(np.concatenate([[0], (p[k0:k1] <= most).astype(int), [0]]))) + k0
            good = [(b - a, -a) for a, b in zip(edge[::2], edge[1::2]) if (b - a) * RELIEF >= least - 0.01]
            if good:
                n, a = max(good)
                return -a * RELIEF, (n - a) * RELIEF, float(p[-a:n - a].max())
        return None

    def canopy(self, i):
        """The roof over the door in an axis: (lower edge, upper edge, half its width, how far it reaches out), None if there is none.  Steps before the door reach out as far, so only what is above its leaf counts."""
        if self.cells[i][0] == "plain":                            # bare wall without a piece of the kit
            return None
        m, (kx, kz) = relief(self.cells[i][0])[HANGS:], self.scale(i)
        c = m.shape[1] // 2
        rows = np.flatnonzero(m[:, c - 4:c + 4].min(1) >= DOOR_ROOF)
        rows = rows[rows * RELIEF >= DOOR_LEAF]
        if not len(rows):
            return None
        cols = np.abs(np.flatnonzero(m[rows].max(0) >= DOOR_ROOF) + 0.5 - m.shape[1] / 2)
        return self.lift[i] + rows[0] * RELIEF * kz, self.lift[i] + (rows[-1] + 1) * RELIEF * kz, (cols.max() + 0.5) * RELIEF * kx, float(m[rows].max())

    def free(self, u, half):
        """The place nearest to u where a small plate does not hang in front of a window: a pier between two axes or an end of the wall."""
        half = min(half, self.length / 2)
        lo, hi = half + 0.03, self.length - half - 0.03
        if self.length > 1.6:
            lo = max(lo, min(half + 0.34, self.length / 2))         # the downpipe
        if lo >= hi:
            return self.length / 2
        u = float(np.clip(u, lo, hi))
        if not self.n:
            return u
        spans = []
        for i in range(self.n + 1):                                 # walls between the openings and their mouldings
            left = 0.0 if i == 0 else self.middle(i - 1) + self.cells[i - 1][3] * self.scale(i - 1)[0] + self.surround(i - 1)[0]
            right = self.length if i == self.n else self.middle(i) - self.cells[i][3] * self.scale(i)[0] - self.surround(i)[0]
            spans.append((left, right))
        best = min(spans, key=lambda s: (max(0.0, 2 * half + 0.1 - (s[1] - s[0])) * 6 + abs(u - np.clip(u, s[0] + half, max(s[1] - half, s[0] + half)))))
        m = (best[0] + best[1]) / 2
        return float(np.clip(np.clip(u, best[0] + half, best[1] - half) if best[1] - best[0] > 2 * half else m, lo, hi))

    def surround(self, i):
        """Width and depth of the moulding beside the opening of an axis."""
        return GATE_SURROUND if self.cells[i][0].startswith(("gate", "door", "grd_arch", "shop_wood")) else SURROUND

    def stands_out(self, u, half):
        """How far a plate between these places has to stand out of the wall: more in front of the moulding of a window."""
        i = self.axis(u) if self.n else 0
        return self.surround(i)[1] if self.n and self.cells[i][3] and abs(u - self.middle(i)) - half < self.cells[i][3] * self.scale(i)[0] + self.surround(i)[0] - 0.02 else 0.02

    def point(self, u, out=0.0):
        return self.a + self.t * u + self.normal * out


def grounds(points, surface):
    p = np.array(points, float).reshape(-1, 2)
    return surface.height(p[:, 0], p[:, 1]) if len(p) else np.zeros(0)


# ---------------------------------------------------------------- what pack_shops.py has decided

def read_fronts(r):
    """Shop fronts of a region: dict with "sf" as in the game and, for the signs, for each row "shop" (row in objects.pkl, -1: none), "word" and "kind" of an invented shop, "check"."""
    with np.load(FRONTS / f"r_{r[0]}_{r[1]}.npz") as d:
        return {k: d[k] for k in d.files}
