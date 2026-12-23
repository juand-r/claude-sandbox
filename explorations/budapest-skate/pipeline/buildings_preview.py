"""Pictures of the building model in BUILD/preview: maps of height, style and roof for the city, and close-ups of 1 km as map and as slanted view.

python buildings_preview.py [city] [close] [name=east,north ...]"""
import pickle
import sys

import cv2
import numpy as np

import common

OUT = common.BUILD / "preview"
STYLE_COLOURS = {"eclectic": "#c9803a", "secession": "#d43f9b", "baroque": "#f2d13c", "modern30": "#3d8fd1", "socreal": "#a33232", "slab60": "#8a8fd8", "panel": "#4b2d9b", "new_res": "#25b59a",
                 "new_office": "#0d6e7a", "villa": "#86c440", "house": "#cfe3a0", "industrial_brick": "#7a4a2a", "industrial_shed": "#9a9a9a", "shed": "#d8d8d8", "church": "#ff2020", "palace": "#ff9a9a",
                 "box": "#5a5a5a", "glasshouse": "#9ff0f0"}
ROOF_COLOURS = {"tile_red": "#a8543c", "tile_brown": "#7c5644", "tile_grey": "#7d7b79", "slate": "#555b66", "metal_green": "#74a893", "metal_grey": "#99a0a6", "metal_red": "#8c3f38", "bitumen": "#57575a",
                "gravel": "#a09b92", "concrete": "#b4b0a8", "glass": "#a9cbd8", "grass": "#7a9a55"}
WALL_COLOURS = {0: (222, 205, 170), 1: (200, 190, 165), 2: (170, 150, 135), 3: (215, 212, 205)}       # street, courtyard, fire wall, other
PARAPET_COLOUR = (190, 185, 178)
SUN = np.array([-0.5, -0.6, 0.75]) / np.linalg.norm([-0.5, -0.6, 0.75])
CLOSE = {"inner_city": (1250, 300), "ujlipotvaros": (1150, 2350), "obuda": (0, 4900), "rozsadomb": (-900, 2400), "castle": (-300, 500), "kelenfold": (-300, -3500), "fured_utca": (7850, 1300),
         "erzsebetvaros": (2300, 500), "kobanya": (6900, -1300), "vaci_ut": (2000, 4000), "lagymanyos": (900, -2300), "svabhegy": (-3200, 300)}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def rings(poly):
    return [np.asarray(r.coords) for r in (poly.exterior, *poly.interiors)]


class Map:
    """Plan at a fixed scale, north up."""

    def __init__(self, x0, y0, x1, y1, per_pixel, background=(250, 249, 245)):
        self.x0, self.y1, self.s = x0, y1, per_pixel
        self.a = np.full((int((y1 - y0) / per_pixel), int((x1 - x0) / per_pixel), 3), background, np.uint8)

    def px(self, xy):
        return np.round(np.column_stack([(xy[:, 0] - self.x0) / self.s, (self.y1 - xy[:, 1]) / self.s]) * 16).astype(np.int32)

    def fill(self, poly, colour, edge=None):
        r = [self.px(q) for q in rings(poly)]
        cv2.fillPoly(self.a, r, colour, cv2.LINE_AA, 4)
        if edge:
            cv2.polylines(self.a, r, True, edge, 1, cv2.LINE_AA, 4)

    def save(self, name):
        cv2.imwrite(str(OUT / name), self.a[:, :, ::-1])
        print(OUT / name, self.a.shape)


def height_colour(h):
    table = np.array([[0, 235, 235, 220], [4, 200, 225, 170], [8, 130, 200, 130], [12, 60, 170, 150], [16, 40, 120, 190], [20, 90, 70, 200], [25, 170, 40, 160], [32, 220, 40, 70], [45, 250, 150, 30], [80, 255, 240, 60]], float)
    return tuple(int(np.interp(h, table[:, 0], table[:, k])) for k in (1, 2, 3))


def city(b):
    core = common.core()
    box = core.bounds
    legend = {"height": [(height_colour(h), f"{h} m") for h in (4, 8, 12, 16, 20, 25, 32, 45, 80)], "style": [(rgb(c), k) for k, c in STYLE_COLOURS.items()], "roof": [(rgb(c), k) for k, c in ROOF_COLOURS.items()]}
    for name, pick in (("height", lambda x: height_colour(x["eave"])), ("style", lambda x: rgb(STYLE_COLOURS[x["style"]])), ("roof", lambda x: rgb(ROOF_COLOURS[x["roof_mat"]]))):
        m = Map(box[0] - 200, box[1] - 200, box[2] + 200, box[3] + 200, 10.0)
        for r in rings(core):
            cv2.polylines(m.a, [m.px(r)], True, (120, 120, 120), 1, cv2.LINE_AA, 4)
        for x in b:
            m.fill(x["poly"], pick(x))
        for k, (c, t) in enumerate(legend[name]):
            cv2.rectangle(m.a, (20, 20 + 24 * k), (44, 38 + 24 * k), c, -1)
            cv2.putText(m.a, t, (52, 35 + 24 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (30, 30, 30), 1, cv2.LINE_AA)
        m.save(f"bld_city_{name}.png")


def close(b, walls, roofs, name, e, n, size=1000):
    h = size / 2
    here = [x for x in b if abs(x["poly"].centroid.x - e) < h * 1.3 and abs(x["poly"].centroid.y - n) < h * 1.3]
    m = Map(e - h, n - h, e + h, n + h, size / 1400)
    for x in here:
        m.fill(x["poly"], rgb(STYLE_COLOURS[x["style"]]), (60, 60, 60))
    for x in here:
        if x["poly"].area > 90:
            q = m.px(np.array([[*x["poly"].representative_point().coords[0]]]))[0] // 16
            cv2.putText(m.a, str(x["levels"]), (int(q[0]) - 5, int(q[1]) + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 0, 0), 1, cv2.LINE_AA)
    m.save(f"bld_{name}_plan.png")
    slanted(here, walls, roofs, name, e, n, size)


class View:
    """Slanted view of triangles with a depth for every pixel: a surface that is missing or looks the wrong way shows as a hole."""

    def __init__(self, e, n, size, wide=1600, tilt=40.0):
        self.e, self.n, self.s = e, n, wide / size
        self.sin, self.cos = np.sin(np.radians(tilt)), np.cos(np.radians(tilt))
        self.a = np.full((int(size * self.s * self.sin) + 150, wide, 3), (205, 205, 200), np.uint8)
        self.depth = np.full(self.a.shape[:2], -np.inf)

    def triangle(self, p, colour):
        high, wide = self.depth.shape
        normal = np.cross(p[1] - p[0], p[2] - p[0])
        length = np.linalg.norm(normal)
        x = wide / 2 + (p[:, 0] - self.e) * self.s
        y = high / 2 + 50 - ((p[:, 1] - self.n) * self.sin + p[:, 2] * self.cos) * self.s
        z = p[:, 2] * self.sin - (p[:, 1] - self.n) * self.cos
        area = (x[1] - x[0]) * (y[2] - y[0]) - (y[1] - y[0]) * (x[2] - x[0])
        x0, x1, y0, y1 = max(int(x.min()), 0), min(int(x.max()) + 2, wide), max(int(y.min()), 0), min(int(y.max()) + 2, high)
        if length < 1e-6 or area >= 0 or x0 >= x1 or y0 >= y1:       # looks away, or outside the picture
            return
        px, py = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        a = ((x[1] - px) * (y[2] - py) - (y[1] - py) * (x[2] - px)) / area
        b = ((x[2] - px) * (y[0] - py) - (y[2] - py) * (x[0] - px)) / area
        d = a * z[0] + b * z[1] + (1 - a - b) * z[2]
        seen = (a >= -1e-6) & (b >= -1e-6) & (a + b <= 1 + 1e-6) & (d > self.depth[y0:y1, x0:x1])
        self.depth[y0:y1, x0:x1][seen] = d[seen]
        light = 0.45 + 0.6 * max(normal @ SUN / length, 0)
        self.a[y0:y1, x0:x1][seen] = np.clip(np.array(colour) * light, 0, 255).astype(np.uint8)


def slanted(here, walls, roofs, name, e, n, size):
    """The surfaces of walls.pkl and roofs.pkl on level ground, seen from the south."""
    view = View(e, n, size)
    for b in here:
        if b["id"] not in roofs:
            continue
        m, slope = roofs[b["id"]], rgb(b["roof_color"] or ROOF_COLOURS[b["roof_mat"]])
        for f, kind in zip(m["v"][m["f"].astype(int)].astype(float), m["kind"]):
            view.triangle(f, {1: WALL_COLOURS[2], 3: PARAPET_COLOUR}.get(int(kind), slope))
        for e0, n0, e1, n1, z0, z1, kind in walls[b["id"]]:
            p = np.array([(e0, n0, z0), (e1, n1, z0), (e1, n1, z1), (e0, n0, z1)])
            colour = rgb(b["color"]) if b["color"] and kind != 2 else WALL_COLOURS[kind]
            view.triangle(p[[0, 1, 2]], colour)
            view.triangle(p[[0, 2, 3]], colour)
    cv2.imwrite(str(OUT / f"bld_{name}_view.png"), view.a[:, :, ::-1])
    print(OUT / f"bld_{name}_view.png", view.a.shape)


if __name__ == "__main__":
    model, walls, roofs = (pickle.loads((common.BUILD / f"{name}.pkl").read_bytes()) for name in ("buildings", "walls", "roofs"))
    todo = sys.argv[1:] or ["city", "close"]
    places = CLOSE if "close" in todo else {}
    for t in todo:
        if "=" in t:
            key, at = t.split("=")
            places = {**places, key: tuple(float(v) for v in at.split(","))}
        elif t in CLOSE:
            places = {**places, t: CLOSE[t]}
    if "city" in todo:
        city(model)
    for key, (east, north) in places.items():
        close(model, walls, roofs, key, east, north)
