"""Colours of the ground outside the districts of the game, from land use and roads in OpenStreetMap (cache of the buildings step)."""
import pickle

import numpy as np
import shapely
from PIL import Image, ImageDraw

import common

LOOK = {                                                           # tag value -> (linear colour, height of trees in metres, share of ground that they cover)
    "forest": ((0.055, 0.062, 0.028), 16, 0.95), "wood": ((0.055, 0.062, 0.028), 15, 0.95), "scrub": ((0.075, 0.080, 0.036), 4, 0.6), "park": ((0.075, 0.095, 0.036), 12, 0.35),
    "grass": ((0.080, 0.100, 0.036), 0, 0), "meadow": ((0.095, 0.108, 0.042), 0, 0), "grassland": ((0.095, 0.108, 0.045), 0, 0), "farmland": ((0.165, 0.150, 0.085), 0, 0), "farmyard": ((0.15, 0.14, 0.11), 0, 0),
    "allotments": ((0.090, 0.095, 0.045), 5, 0.3), "orchard": ((0.085, 0.092, 0.040), 5, 0.5), "vineyard": ((0.10, 0.10, 0.05), 0, 0), "cemetery": ((0.10, 0.108, 0.06), 10, 0.3),
    "industrial": ((0.20, 0.19, 0.175), 0, 0), "commercial": ((0.19, 0.18, 0.165), 0, 0), "retail": ((0.17, 0.165, 0.155), 0, 0), "railway": ((0.15, 0.135, 0.118), 0, 0), "construction": ((0.24, 0.21, 0.16), 0, 0),
    "brownfield": ((0.16, 0.145, 0.10), 3, 0.2), "landfill": ((0.2, 0.18, 0.14), 0, 0), "quarry": ((0.30, 0.27, 0.22), 0, 0), "residential": ((0.115, 0.115, 0.075), 8, 0.22), "pitch": ((0.07, 0.105, 0.035), 0, 0),
    "sand": ((0.34, 0.29, 0.20), 0, 0), "bare_rock": ((0.27, 0.25, 0.215), 0, 0), "wetland": ((0.075, 0.085, 0.045), 2, 0.4), "apron": ((0.22, 0.215, 0.205), 0, 0), "runway": ((0.14, 0.138, 0.135), 0, 0), "water": ((0.03, 0.038, 0.032), 0, 0),
}
KEYS = ("natural", "landuse", "leisure", "aeroway", "waterway", "water")
WIDTH = {"motorway": 24, "motorway_link": 8, "trunk": 18, "trunk_link": 8, "primary": 16, "secondary": 12, "tertiary": 9, "residential": 8, "unclassified": 7, "living_street": 7, "service": 5}
ROAD = (0.12, 0.118, 0.115)
SUBURB = ((0.115, 0.115, 0.075), 8, 0.2)                           # where nothing is mapped: gardens
SUPER = 2


def outer_map(e0, n0, step, nx, ny):
    """-> linear colour [ny, nx, 3] and alpha [ny, nx]; row 0 in the south, cell (0, 0) from (e0, n0)."""
    with open(common.BUILD / "buildings_cache" / "osm.pkl", "rb") as f:
        d = pickle.load(f)
    W, H, k = nx * SUPER, ny * SUPER, SUPER / step
    img = [Image.new("F", (W, H), v) for v in (*SUBURB[0], SUBURB[1], SUBURB[2], 0.0)]      # r g b, height of trees, share, water
    pens = [ImageDraw.Draw(i) for i in img]
    todo = []
    for x in d["landuse"]:
        t = x["tags"]
        name = next((t[key] for key in KEYS if t.get(key) in LOOK), None)
        if name is None and t.get("waterway") in ("riverbank", "dock"):
            name = "water"
        if name:
            for p in shapely.get_parts(x["geom"]):
                if p.geom_type == "Polygon":
                    todo.append((p.area if name != "water" else p.area * 0.2, name, p))
    todo.sort(key=lambda q: -q[0])
    px = lambda c: [tuple(q) for q in (c[:, :2] - (e0, n0)) * k]
    for _, name, p in todo:
        c, h, share = LOOK[name]
        xy = px(shapely.get_coordinates(p.exterior))
        if len(xy) < 3:
            continue
        for pen, v in zip(pens, (*c, h, share, 1.0 if name == "water" else 0.0)):
            pen.polygon(xy, fill=float(v))
    for r in d["roads"]:
        w = WIDTH.get(r["class"])
        if not w or r["tags"].get("tunnel") == "yes":
            continue
        for l in shapely.get_parts(r["geom"]):
            xy = px(shapely.get_coordinates(l))
            for pen, v in zip(pens[:5], (*ROAD, 0.0, 0.0)):
                pen.line(xy, fill=float(v), width=max(1, round(w * k)))
    a = np.stack([np.asarray(i) for i in img], -1).reshape(ny, SUPER, nx, SUPER, 6).mean((1, 3))
    rng = np.random.default_rng(5)
    grove = _smooth(rng.random((ny, nx)), 1) * 0.7 + _smooth(rng.random((ny, nx)), 4) * 0.3        # trees stand in groups
    rank = grove.argsort(axis=None).argsort().reshape(ny, nx) / (nx * ny)
    tree = (rank < a[..., 4]) & (a[..., 3] > 0.5)
    c = a[..., :3] * (0.9 + 0.2 * _smooth(rng.random((ny, nx)), 2))[..., None]
    c[tree] = c[tree] * 0.35 + np.array((0.040, 0.060, 0.020)) * 0.65
    alpha = np.where(a[..., 5] > 0.5, 0, np.where(tree, 1 + a[..., 3] / 24 * 254 * (0.8 + 0.4 * rng.random((ny, nx))), 1))
    return c, np.clip(alpha, 0, 255)


def _smooth(a, r):
    from scipy.ndimage import uniform_filter
    b = uniform_filter(a, 2 * r + 1)
    return (b - b.min()) / (b.max() - b.min())


if __name__ == "__main__":
    from pack_albedo import srgb
    c, a = outer_map(-11264 - 8, -10240 - 8, 16.0, 1665, 1537)
    Image.fromarray((np.clip(srgb(c), 0, 1) * 255).astype(np.uint8)[::-1]).save("/home/user/budapest-build/preview/landuse.png")
