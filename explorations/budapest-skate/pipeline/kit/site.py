"""The place where a model will stand: OpenStreetMap footprints and terrain in the local frame of the kit.

    from kit.site import Site
    s = Site(e=409.5, n=1032.0, front=90)              # origin of the model and compass direction in which its main facade looks
    s.list(120)                                        # what is within 120 m: id, area, tags
    p = s.outline("w22980945")                         # footprint as a polygon in local metres (x right, y into the depth)
    s.plot("site.png", 150)                            # plan with ids and a 10 m grid
    s.ground(x, y)                                     # height of the terrain there, relative to the origin
    s.decks(120)                                       # what the map knows of the surface of bridges: [(name, class, polygon)]
"""
import math
import pickle
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402


OSM = common.BUILD / "kit_cache" / "osm_buildings.pkl"             # own copy (python -m kit.site makes it from the cache of the buildings step)


def copy_osm():
    with open(common.BUILD / "buildings_cache" / "osm.pkl", "rb") as f:
        b = pickle.load(f)["buildings"]
    b = [{"id": x["id"], "kind": x["kind"], "tags": x["tags"], "wkb": shapely.to_wkb(x["geom"])} for x in b]
    OSM.parent.mkdir(exist_ok=True)
    tmp = OSM.with_suffix(".tmp")
    tmp.write_bytes(pickle.dumps(b))
    tmp.replace(OSM)
    print(f"{OSM}: {len(b)} buildings and parts")


@lru_cache(maxsize=1)
def _osm():
    b = pickle.loads(OSM.read_bytes())
    g = shapely.from_wkb([x.pop("wkb") for x in b])
    for x, y in zip(b, g):
        x["geom"] = y
    return b, shapely.STRtree(g)


@lru_cache(maxsize=1)
def _decks():
    with open(common.BUILD / "ground_cache" / "decks.pkl", "rb") as f:
        return pickle.load(f)["deck"]


@lru_cache(maxsize=1)
def _terrain():
    import packlib
    return packlib.Terrain(pads=False)                             # as measured, without what this or other models level


def axes(front):
    """Unit vectors (east, north) of the local x and y axis. front: compass degrees, 0 = the facade looks north, 90 = east."""
    a = math.radians(front)
    return np.array([-math.cos(a), math.sin(a)]), np.array([-math.sin(a), -math.cos(a)])


class Site:
    def __init__(self, e, n, front):
        self.o, self.front = np.array([e, n], float), front
        self.x, self.y = axes(front)

    def to_local(self, e, n):
        d = np.stack([np.asarray(e, float) - self.o[0], np.asarray(n, float) - self.o[1]], -1)
        return d @ self.x, d @ self.y

    def to_world(self, x, y):
        p = self.o + np.multiply.outer(np.asarray(x, float), self.x) + np.multiply.outer(np.asarray(y, float), self.y)
        return p[..., 0], p[..., 1]

    def local(self, geom):
        return shapely.transform(geom, lambda a: np.column_stack(self.to_local(a[:, 0], a[:, 1])))

    def near(self, r=100):
        """OSM buildings and building parts that touch the circle of radius r: dicts with id, kind, tags, geom (local)."""
        b, tree = _osm()
        c = shapely.Point(*self.o)
        return [{**b[i], "geom": self.local(b[i]["geom"])} for i in sorted(tree.query(c, predicate="dwithin", distance=r))]

    def list(self, r=100):
        for b in self.near(r):
            t = {k: v for k, v in b["tags"].items() if k.split(":")[0] in ("name", "building", "height", "min_height", "roof", "man_made", "historic", "start_date", "architect")}
            x0, y0, x1, y1 = b["geom"].bounds
            print(f"{b['id']:>12} {b['kind']:<8} {b['geom'].area:8.0f} m2  x {x0:6.1f}..{x1:6.1f}  y {y0:6.1f}..{y1:6.1f}  {t}")

    def outline(self, osm_id, simplify=0.05):
        """Largest polygon of one OSM object, counter-clockwise."""
        b, _ = _osm()
        for x in b:
            if x["id"] == osm_id:
                p = max(shapely.get_parts(x["geom"]), key=lambda q: q.area)
                return shapely.geometry.polygon.orient(self.local(p).simplify(simplify))
        raise KeyError(f"no building {osm_id} in OpenStreetMap")

    def facing(self, osm_id, least=3.0):
        """Compass directions in which the outer walls look, with the length of wall for each: use it to find `front` exactly."""
        c = np.array([self.to_world(x, y) for x, y in self.outline(osm_id, 0.2).exterior.coords])
        d = np.diff(c, axis=0)
        ln = np.hypot(*d.T)
        a = np.round(np.degrees(np.arctan2(d[:, 1], -d[:, 0])) % 360, 1)                # normal (dn, -de) on the right of a counter-clockwise ring
        out = {}
        for i in np.argsort(-ln):
            if ln[i] < least:
                break
            k = next((q for q in out if abs((q - a[i] + 180) % 360 - 180) < 1.5), a[i])
            out[k] = out.get(k, 0) + float(ln[i])
        return {float(k): round(v, 1) for k, v in sorted(out.items(), key=lambda q: -q[1])}

    def ground(self, x, y):
        t = _terrain()
        return t.height(*self.to_world(x, y)) - t.height(*self.o)

    def altitude(self):
        return float(_terrain().height(*self.o))

    def decks(self, r=120):
        """Surfaces of bridges within r: list of (name of the bridge, ground class such as road, sidewalk, tram_paved, stairs, polygon in the local frame)."""
        c = shapely.Point(*self.o)
        return [(d["name"], cls, self.local(g)) for d in _decks() if shapely.dwithin(d["outline"], c, r) for cls, gs in d["poly"].items() for g in gs]

    def plot(self, path, r=120):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(11, 11))
        for b in self.near(r * 1.5):
            for p in shapely.get_parts(b["geom"]):
                if p.geom_type != "Polygon":
                    continue
                ax.plot(*np.array(p.exterior.coords).T, lw=1.4 if b["kind"] == "building" else 0.7, color="black" if b["kind"] == "building" else "tab:red")
                for q in p.interiors:
                    ax.plot(*np.array(q.coords).T, lw=0.8, color="gray")
            c = b["geom"].representative_point()
            if abs(c.x) < r and abs(c.y) < r:
                ax.text(c.x, c.y, b["id"], fontsize=6, color="tab:blue" if b["kind"] == "building" else "tab:red", ha="center")
        for name, cls, g in self.decks(r):
            for p in shapely.get_parts(g):
                ax.fill(*np.array(p.exterior.coords).T, alpha=0.35, color={"road": "dimgray", "sidewalk": "tan", "tram_paved": "tab:purple", "ballast": "saddlebrown", "stairs": "tab:orange"}.get(cls, "tab:cyan"))
        ax.set_xlim(-r, r); ax.set_ylim(-r, r); ax.set_aspect("equal"); ax.set_xticks(np.arange(-r, r + 1, 10), minor=True); ax.set_yticks(np.arange(-r, r + 1, 10), minor=True)
        ax.grid(which="both", lw=0.3); ax.set_title(f"local frame: front looks towards -y (compass {self.front}); black: buildings, red: parts, filled: decks of bridges")
        fig.savefig(path, dpi=110, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    copy_osm()
