"""Parts of ships: hull, deck houses, railings, lamps, furniture.   Frame: bow at y = 0 looking to -y, x across, z = 0 the surface of the water."""
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from vehicles import road_parts as parts  # noqa: E402  (also sets the baking of the light through glass)
from vehicles.road_shell import Shell  # noqa: E402

DEEP = -0.7                                                        # the hull ends this far below the water


def materials(k, hull="#e9e9e6", stripe="#1d4f8f", foot="#20262b", house="#efeeea", deck="#8a7a66", roof="#d9d9d6", accent="#1d4f8f", seat="#3a4658"):
    """One list for all ships, so that all levels agree."""
    k.material("hull", hull, rough=0.35, vary=0.05)
    k.material("stripe", stripe, rough=0.35, vary=0.04)
    k.material("foot", foot, rough=0.6, vary=0.08)
    k.material("house", house, rough=0.4, vary=0.04)
    k.material("accent", accent, rough=0.35, vary=0.03)
    k.material("deck", deck, rough=0.85, pattern="planks", size=(2.4, 0.14), line=0.01, vary=0.1)
    k.material("steel", "#7d8386", rough=0.7, pattern="paving", size=(2.0, 1.2), line=0.01, vary=0.1)
    k.material("roof", roof, rough=0.5, vary=0.04)
    k.material("white", "#eeeeea", rough=0.4, vary=0.02)
    k.material("rail", "#c9ccce", rough=0.35, metal=0.4, vary=0.0)
    parts.glass(k, "glass", color="#141c22", share=0.42)
    k.material("glassfar", "#25201a", rough=0.06, kind="light", lit=0.9, vary=0.0)
    k.material("glassdark", "#12181c", rough=0.05, kind="glass", vary=0.0)
    k.material("black", "#0f1112", rough=0.4, vary=0.02)
    k.material("rubber", "#17181a", rough=0.8, vary=0.03)
    k.material("floor", "#6a5846", rough=0.6, vary=0.05)
    k.material("lining", "#cdbfa6", rough=0.6, vary=0.03)
    k.material("seat", seat, rough=0.9, vary=0.08)
    k.material("cloth", "#e8e4da", rough=0.8, vary=0.02)
    k.material("skin", "#c49a80", rough=0.7, vary=0.0)
    k.material("hair", "#2c211a", rough=0.9, vary=0.0)
    k.material("cloth1", "#2b3140", rough=0.95, vary=0.05)
    k.material("cloth2", "#7a4038", rough=0.95, vary=0.05)
    k.material("cloth3", "#8d8f88", rough=0.95, vary=0.05)
    k.material("lamp", "#ffe2b8", rough=0.3, kind="light", lit=3.0, vary=0.0)
    k.material("lampwhite", "#f4f6ff", rough=0.3, kind="light", lit=3.0, vary=0.0)
    k.material("lampblue", "#2f62d8", rough=0.2, kind="light", lit=3.0, vary=0.0)
    k.material("lampred", "#c01818", rough=0.3, kind="light", lit=2.5, vary=0.0)
    k.material("lampgreen", "#149a48", rough=0.3, kind="light", lit=2.5, vary=0.0)
    k.material("red", "#b3262a", rough=0.6, vary=0.03)
    k.material("green", "#2e7a4a", rough=0.6, vary=0.03)
    k.material("gravel", "#a59a83", rough=1.0, vary=0.25)
    k.material("sign", "#1b56a8", rough=0.4, vary=0.0)


class Hull:
    """A hull from its deck line. beam(u), sheer(u) with u = 0 at the bow and 1 at the stern; flare: how much narrower it is at the water."""
    def __init__(self, length, beam, bow=0.22, stern=0.06, sheer=(1.6, 1.0, 1.1), flare=0.12, blunt=0.0, square=0.86, rake=0.05):
        self.L, self.B, self.bow, self.stern, self.sheer_, self.flare, self.blunt, self.square, self.rake = length, beam, bow, stern, sheer, flare, blunt, square, rake

    def half(self, u):
        """Half the width of the deck."""
        u = np.asarray(u, float)
        a = np.clip(u / self.bow, 0, 1)
        f = self.blunt + (1 - self.blunt) * np.sqrt(np.clip(1 - (1 - a) ** 2.2, 0, 1))
        b = np.clip((1 - u) / self.stern, 0, 1)
        return self.B / 2 * f * (self.square + (1 - self.square) * np.sqrt(np.clip(1 - (1 - b) ** 2, 0, 1)))

    def sheer(self, u):
        a, m, b = self.sheer_
        u = np.asarray(u, float)
        return np.where(u < 0.4, m + (a - m) * (1 - u / 0.4) ** 2, m + (b - m) * np.clip((u - 0.6) / 0.4, 0, 1) ** 2)

    def stations(self, k):
        n = [22, 9, 5][k.lod]
        return np.unique(np.concatenate([self.bow * np.linspace(0, 1, n // 2 + 1) ** 1.6, np.linspace(self.bow, 1 - self.stern, max(2, n // 4)), 1 - self.stern * np.linspace(1, 0, max(2, n // 4))]))

    def outline(self, k, inset=0.0, z=None):
        """Corners of the deck, counter-clockwise."""
        u = self.stations(k)
        x, y = np.maximum(self.half(u) - inset, 0.0), u * (self.L - 2 * inset) + inset
        right = np.column_stack([x, y])
        left = np.column_stack([-x, y])[::-1]
        return np.concatenate([right, left[left[:, 0] < -1e-6]])

    def build(self, k, levels, deck="deck", bulwark=0.0, cap="rail"):
        """levels: [(lower edge as a share of the freeboard or a height below 1, material), ...] from the bottom; the deck lies `bulwark` below the edge."""
        u = self.stations(k)
        L = self.L
        hx, sz = self.half(u), self.sheer(u)
        def row(h):                                                  # the skin at the heights h of the stations
            t = np.clip((h - DEEP) / (sz - DEEP), 0, 1)              # 0 at the keel, 1 at the edge
            lean = 1 - self.flare * (1 - t) - (0.45 * (1 - t) * np.clip(1 - u / self.bow, 0, 1))
            y = u * L + self.rake * L * (1 - t) * np.clip(1 - u / self.bow, 0, 1) ** 2 - 0.02 * L * (1 - t) * np.clip((u - 0.9) / 0.1, 0, 1)
            return np.column_stack([hx * np.clip(lean, 0, 1), y, h])

        rows = [row(np.minimum(np.full(len(u), z), sz)) for z in [DEEP] + [z for z, _ in levels[1:]]] + [row(sz)]
        for (lo, hi, (_, mat)) in zip(rows[:-1], rows[1:], levels):
            for s in (1, -1):
                a, b = lo * [s, 1, 1], hi * [s, 1, 1]
                n = len(u)
                v = np.concatenate([a, b])
                j = np.arange(n - 1)
                f = np.concatenate([np.column_stack([j, j + 1, j + n + 1]), np.column_stack([j, j + n + 1, j + n])])
                if s < 0:
                    f = f[:, ::-1]
                p = v[f]
                fn = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
                nn = np.zeros_like(v)
                for i in range(3):
                    np.add.at(nn, f[:, i], fn)
                ln = np.linalg.norm(nn, axis=1)
                nn[ln < 1e-9] = (s, 0, 0)
                nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]
                with k.use(mat):
                    k.mesh(v, f, np.column_stack([np.tile(u * L, 2), v[:, 2]]), nn)
            with k.use(mat):                                         # transom
                a, b = lo[-1], hi[-1]
                if a[0] > 0.02:
                    k.face([(a[0], a[1], a[2]), (-a[0], a[1], a[2]), (-b[0], b[1], b[2]), (b[0], b[1], b[2])])
        edge = np.column_stack([hx, u * L, sz])
        if bulwark:                                                  # inner side of the bulwark
            t = 0.07
            inner = np.column_stack([np.maximum(hx - t, 0), u * L, sz])
            low = row(sz - bulwark)
            low[:, 0] = np.maximum(low[:, 0] - t, 0)
            with k.use(levels[-1][1]):
                for s in (1, -1):
                    for i in range(len(u) - 1):
                        q = [low[i], low[i + 1], inner[i + 1], inner[i]]
                        k.face([tuple(p * [s, 1, 1]) for p in (q[::-1] if s > 0 else q)])
                a, c = low[-1], inner[-1]                            # and of the transom
                k.face([(-a[0], a[1] - t, a[2]), (a[0], a[1] - t, a[2]), (c[0], c[1] - t, c[2]), (-c[0], c[1] - t, c[2])])
            with k.use(cap):
                k.face([(-c[0], c[1] - t, c[2]), (c[0], c[1] - t, c[2]), (c[0], c[1], c[2]), (-c[0], c[1], c[2])])
                for s in (1, -1):
                    for i in range(len(u) - 1):
                        q = [inner[i], edge[i], edge[i + 1], inner[i + 1]]
                        k.face([tuple(p * [s, 1, 1]) for p in (q if s > 0 else q[::-1])])
        floor = low if bulwark else edge
        with k.use(deck):                                            # strips from side to side
            for i in range(len(u) - 1):
                a, b = floor[i], floor[i + 1]
                k.face([tuple(q) for q in ((-a[0], a[1], a[2]), (a[0], a[1], a[2]), (b[0], b[1], b[2]), (-b[0], b[1], b[2]))] if a[0] > 1e-3 else [(0, a[1], a[2]), tuple(b), (-b[0], b[1], b[2])])


def railing(k, path, h=1.0, z=0.0, step=1.6, bars=2, mat="rail", closed=False, panel=None):
    """Posts and thin bars; path: [(x, y) or (x, y, z), ...]. Coarser levels keep the handrail and one bar."""
    if k.lod == 2:
        return
    P = np.array([[*p, *([z] if len(p) == 2 else [])] for p in path], float)
    if closed:
        P = np.concatenate([P, P[:1]])
    with k.use(mat), k.nocollide():
        for a, b in zip(P[:-1], P[1:]):
            L = np.linalg.norm(b - a)
            if L < 1e-3:
                continue
            for i in range(bars + 1):
                hh = h * (1 - i / (bars + 1))
                if k.lod and i:
                    continue
                w = 0.045 if i == 0 else 0.018
                k.beam(a + [0, 0, hh], b + [0, 0, hh], w, w, caps=False) if k.lod == 0 else k.beam(a + [0, 0, hh], b + [0, 0, hh], 0.06, 0.06, caps=False)
            n = max(1, int(round(L / (step if k.lod == 0 else step * 3))))
            for i in range(n + 1 if not closed else n):
                p = a + (b - a) * i / n
                k.beam(p, p + [0, 0, h], 0.035, 0.035, caps=False)
    if panel:
        with k.use(panel), k.nocollide():
            for a, b in zip(P[:-1], P[1:]):
                q = [a + [0, 0, 0.1], b + [0, 0, 0.1], b + [0, 0, h - 0.1], a + [0, 0, h - 0.1]]
                k.face([tuple(v) for v in q]); k.face([tuple(v) for v in q[::-1]])


class House:
    """A deck house: a Shell on a deck, z counted from the deck."""
    def __init__(self, k, y0, length, width, z, h, front=0.6, rear=0.2, corner=0.35, bulge=0.3, tumble=0.12, inset=0.15, mat="house", see=None, roof="roof", edge=0.25):
        self.k, self.y0, self.z, self.h, self.L, self.W, self.roof, self.lean = k, y0, z, h, length, width, roof, tumble
        self.sh = Shell(width, length, [(0, width / 2), (h, width / 2 - tumble)], [(0, 0), (h, front)], [(0, 0), (h, rear)], z0=0.0, eave=h - edge, top=h, inset=inset, rf=corner, rr=corner * 0.7, bulge=bulge,
                        rbulge=0.03, detail=min(2, k.lod + 1), edges=4 if k.lod == 0 and inset > 0.3 else None)
        self.see = see or ("glass" if k.lod == 0 else "glassfar")
        self.sh.paint(mat, self.sh.all())

    def panes(self, side, y0, y1, z0, z1, pitch, gap=0.08, pick=None):
        """A row of panes along a side (-1, 1) or both (0). Beyond level 0 a long band without gaps, but with the dark and the lit panes of `pick`: at night a ship is no bar of light."""
        n = max(1, int(round((y1 - y0) / pitch)))
        p = (y1 - y0) / n
        fine = self.k.lod == 0
        for s in (side,) if side else (-1, 1):
            see = [pick(i, s) for i in range(n)] if pick else [self.see if fine else "glassfar"] * n
            first = [i for i in range(n) if fine or i == 0 or see[i] != see[i - 1]]
            for i, end in zip(first, [*first[1:], n]):
                cut = gap / 2 if fine else 0.0
                self.sh.paint(see[i], self.sh.side(s, y0 + i * p + cut, y0 + end * p - cut, z0, z1))

    def front(self, x, z0, z1, n=1, gap=0.08, see=None):
        """Panes across the front, from -x to x along the skin."""
        if self.k.lod:
            n = 1
        for i in range(n):
            a = -x + 2 * x * i / n
            self.sh.paint(see or self.see, box(a + gap / 2, z0, a + 2 * x / n - gap / 2, z1))

    def back(self, x, z0, z1, see=None):
        self.back_panes([(-x, x)], z0, z1, see)

    def back_panes(self, spans, z0, z1, see=None):
        """Panes across the back: [(x from, x to), ...]"""
        for x0, x1 in spans:
            self.sh.paint(see or self.see, self.sh.back(box(x0, z0, x1, z1)))

    def build(self, floor=None, lining=None):
        k, sh = self.k, self.sh
        with k.at(0, self.y0, self.z):
            sh.build(k)
            with k.use(self.roof):
                k.flat(Polygon(sh.ring(self.h)).buffer(0), self.h)
            if k.lod == 0 and lining:                                # what one sees of the inside
                from shapely.ops import unary_union
                clear = unary_union([a for m, a in sh.regions() if m == "glass"])
                S = np.unique([-sh.T, -sh.s_back, -sh.s_side, -sh.s_corner, 0, sh.s_corner, sh.s_side, sh.s_back, sh.T])
                with k.nocollide():
                    with k.use(lining):
                        sh.lift(k, sh.all(0.01, self.h - 0.05).difference(clear), inside=0.06, cuts=(S, np.array([0, self.h])))
                        k.flat(Polygon(sh.ring(self.h - 0.06, 0.06)).buffer(0), self.h - 0.06, up=False)
                    with k.use(floor or "floor"):
                        k.flat(Polygon(sh.ring(0.02, 0.05)).buffer(0), 0.02)


def table(k, x, y, z, chairs=True, cloth="cloth", w=0.8, d=0.8):
    with k.at(x, y, z), k.nocollide():
        with k.use(cloth):
            k.box(d, w, 0.34 if cloth == "cloth" else 0.05, 0, 0, 0.42 if cloth == "cloth" else 0.7, bottom=False)
        if chairs:
            for s in (-1, 1):
                with k.at(s * 0.62, 0, 0, yaw=-90 * s), k.use("seat"):
                    k.box(0.44, 0.42, 0.46, 0, 0, 0)
                    k.box(0.44, 0.06, 0.45, 0, 0.2, 0.46)


def lifebuoy(k, x, y, z, side):
    if k.lod:
        return
    with k.at(x, y, z, roll=-90 * side), k.nocollide(), k.use("red"):
        k.lathe([(0.24, -0.03), (0.37, -0.03), (0.37, 0.05), (0.24, 0.05), (0.24, -0.03)], 12)


def string_lights(k, a, b, sag=0.5, step=1.0, mat="lamp", r=0.05):
    """A chain of small lamps between two points."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(2, int(np.linalg.norm(b - a) / (step if k.lod == 0 else step * 3)))
    with k.nocollide(), k.use(mat):
        for i in range(n + 1):
            t = i / n
            p = a + (b - a) * t - [0, 0, sag * 4 * t * (1 - t)]
            if k.lod == 0:
                k.box(2 * r, 2 * r, 2 * r, *p, bottom=True)
            elif k.lod == 1:
                k.box(0.16, 0.16, 0.16, *p, bottom=True)


def nav_lights(k, x, y, z, mast=None):
    """Red to port (left), green to starboard (right): the bow looks to -y, so port is x > 0."""
    if k.lod == 2:
        return
    with k.nocollide():
        with k.use("lampred"):
            k.box(0.14, 0.2, 0.18, x, y, z, bottom=True)
        with k.use("lampgreen"):
            k.box(0.14, 0.2, 0.18, -x, y, z, bottom=True)
        if mast:
            with k.use("rail"):
                k.tube([(0, mast[0], mast[1]), (0, mast[0], mast[2])], 0.04, 5)
            with k.use("lampwhite"):
                k.box(0.12, 0.12, 0.16, 0, mast[0], mast[2], bottom=True)


def flagstaff(k, y, z, h=1.8):
    """Hungarian flag at the stern: red, white, green."""
    if k.lod:
        return
    with k.nocollide():
        with k.use("rail"):
            k.tube([(0, y, z), (0, y + 0.5, z + h)], 0.02, 4)
        for m, i in (("red", 0), ("white", 1), ("green", 2)):
            zz = z + h - 0.12 - 0.17 * i
            yy = y + 0.5 - 0.05 * i
            q = [(0.0, yy, zz), (0.02, yy + 0.75, zz - 0.14), (0.02, yy + 0.72, zz - 0.31), (0.0, yy - 0.05, zz - 0.17)]
            with k.use(m):
                k.face(q); k.face(q[::-1])
