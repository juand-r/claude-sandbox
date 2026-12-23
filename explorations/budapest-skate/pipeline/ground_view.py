"""Plain pictures of the ground from the eyes of a skater, to judge kerbs, widths and markings.

Usage: ground_view.py name lat,lon heading_degrees [name lat,lon heading ...]     -> BUILD/preview/ground/view_<name>.png
Houses are grey boxes with their real eaves. The ground is flat here; only the kerb heights are real.
"""
import pickle
import sys

import cv2
import numpy as np
import shapely

import ground
from common import BUILD, to_local
from ground_preview import COLOUR, MARK_COLOUR, OUT, regions_in

SIZE, FOV, EYE, FAR, NEAR = (1280, 720), 80.0, 1.6, 220.0, 0.25
SKY, HORIZON = (208, 178, 148), (232, 222, 210)


class View:
    def __init__(self, e, n, heading):
        a = np.radians(heading)
        self.c, self.f = np.array([e, n]), np.array([np.sin(a), np.cos(a)])
        self.r = np.array([self.f[1], -self.f[0]])
        self.k = SIZE[0] / 2 / np.tan(np.radians(FOV / 2))
        w = np.tan(np.radians(FOV / 2)) * 1.15
        self.wedge = shapely.polygons([self.c + self.f * d + self.r * d * s * w for d, s in
                                       ((NEAR, -1), (FAR, -1), (FAR, 1), (NEAR, 1))])
        t = np.linspace(0, 1, SIZE[1])[:, None, None]
        self.img = np.broadcast_to(np.array(SKY) * (1 - t) + np.array(HORIZON) * t, (SIZE[1], SIZE[0], 3)).astype(np.uint8).copy()

    def px(self, c, z):
        d = c - self.c
        far = np.maximum(d @ self.f, NEAR * 0.9)
        x = SIZE[0] / 2 + self.k * (d @ self.r) / far
        y = SIZE[1] * 0.45 - self.k * (z - EYE) / far
        return np.round(np.clip(np.column_stack((x, y)), -4e4, 4e4) * 16).astype(np.int32)

    def flat(self, g, z, rgb):
        for p in shapely.get_parts(shapely.intersection(g, self.wedge)):
            if p.geom_type == "Polygon" and p.area > 1e-3:
                cv2.fillPoly(self.img, [self.px(shapely.get_coordinates(r), z) for r in shapely.get_rings(p)],
                             self.fog(rgb, shapely.distance(p, shapely.Point(self.c))), cv2.LINE_AA, 4)

    def fog(self, rgb, d):
        m = min(d / FAR, 1) ** 1.5 * 0.7
        return tuple(float(v) for v in (np.array(rgb[::-1]) * (1 - m) + np.array(HORIZON) * m))

    def wall(self, a, b, z0, z1, rgb):
        g = shapely.intersection(shapely.linestrings([a, b]), self.wedge)
        c = shapely.get_coordinates(g)
        if len(c) >= 2:
            q = np.vstack((self.px(c[[0, -1]], np.broadcast_to(z0, 2)), self.px(c[[-1, 0]], np.broadcast_to(z1, 2)[::-1])))
            cv2.fillPoly(self.img, [q], self.fog(rgb, np.hypot(*(c.mean(0) - self.c))), cv2.LINE_AA, 4)


def draw(name, e, n, heading, houses, eaves, tree):
    v = View(e, n, heading)
    region = [ground.region(*r) for r in regions_in(v.wedge)]
    rng = np.random.default_rng(1)
    flats = []
    for r in region:
        for part in ("poly", "poly_outside"):
            for cls, polys in r[part].items():
                g = np.array(polys, object)
                for i in np.flatnonzero(shapely.intersects(g, v.wedge)):
                    flats.append((r[part.replace("poly", "attr")][cls][i][1], g[i], cls))
    for lift, g, cls in sorted(flats, key=lambda x: x[0]):
        if lift < 0.05:
            v.flat(g, lift, COLOUR[cls])
    for r in region:
        for m in r["marking"]:
            g = shapely.polygons(m["poly"])
            if shapely.intersects(g, v.wedge):
                v.flat(g, 0.0, MARK_COLOUR[m["color"]])
    kerb = []
    for r in region:
        for k in r["kerb"]:
            c, h = k["line"], k["h"]
            near = np.hypot(*(c - v.c).T) < 90
            for i in np.flatnonzero(near[:-1] | near[1:]):
                kerb.append((np.hypot(*((c[i] + c[i + 1]) / 2 - v.c)), c[i], c[i + 1], h[i], h[i + 1]))
    for lift, g, cls in sorted(flats, key=lambda x: x[0]):
        if lift >= 0.05:
            v.flat(g, lift, COLOUR[cls])
    for d, a, b, h0, h1 in sorted(kerb, key=lambda x: -x[0]):
        v.wall(a, b, 0.0, np.array([h0, h1]), (150, 146, 140))
    things = []
    for i in tree.query(v.wedge, predicate="intersects"):
        c = shapely.get_coordinates(shapely.get_exterior_ring(shapely.orient_polygons(houses[i])))
        shade = 150 + 50 * rng.random()
        for a, b in zip(c[:-1], c[1:]):
            normal = np.array([b[1] - a[1], a[0] - b[0]])
            if normal @ (v.c - a) > 0:
                light = 0.75 + 0.25 * abs(normal @ np.array([0.6, 0.8])) / max(np.hypot(*normal), 1e-6)
                things.append((np.hypot(*((a + b) / 2 - v.c)), a, b, eaves[i], (shade * light, shade * light * .96, shade * light * .9)))
    for r in region:
        for kind, rgb in (("fence", (70, 100, 70)), ("wall", (150, 130, 110)), ("railing", (60, 70, 90))):
            for k in r[kind]:
                c = k["line"]
                for a, b in zip(c[:-1], c[1:]):
                    if np.hypot(*((a + b) / 2 - v.c)) < 120:
                        things.append((np.hypot(*((a + b) / 2 - v.c)), a, b, k["h"], rgb))
    for d, a, b, h, rgb in sorted(things, key=lambda x: -x[0]):
        v.wall(a, b, 0.0, h, rgb)
    cv2.imwrite(str(OUT / f"view_{name}.png"), v.img)
    print(OUT / f"view_{name}.png")


if __name__ == "__main__":
    with open(BUILD / "buildings.pkl", "rb") as f:
        b_ = [(x["poly"], x["eave"]) for x in pickle.load(f) if x["min_h"] < 0.5]
    houses_, eaves_ = np.array([x[0] for x in b_], object), [x[1] for x in b_]
    tree_ = shapely.STRtree(houses_)
    for name_, at, head in zip(sys.argv[1::3], sys.argv[2::3], sys.argv[3::3]):
        lat, lon = map(float, at.split(","))
        draw(name_, *to_local(lon, lat), float(head), houses_, eaves_, tree_)
