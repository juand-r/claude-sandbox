"""Checks of BUILD/objects.pkl: counts of things that stand where they must not, comparison with outside numbers, pictures.

Usage: objects_check.py                    counts and comparisons
       objects_check.py pictures [names]   top views into BUILD/preview/obj_<name>.png
"""
import csv
import io
import pickle
import sys
import zipfile

import numpy as np
import shapely
from scipy.spatial import cKDTree

import common as C
import objects_draw as D
import objects_osm as O
import objects_parking as P
import objects_streets as T

OBJECTS = C.BUILD / "objects.pkl"
TIMETABLE = C.RAW / "bkk_gtfs.zip"

# Not single things that stand somewhere; entrances of the underground may lie in houses and have a flag for it.
NOT_THINGS = {"forest", "street_name", "place_name", "meta", "span", "metro_door"}
ON_WALL = ("shop", "door", "address", "nameplate")     # these lie on the outline of a house, so inside or outside says nothing
WALL_NEAR = 0.6            # metres
POSTS = ("tree", "lamp", "signal", "sign", "stop", "mast", "bin", "column", "bollard", "hydrant", "bench", "statue", "cabinet", "power_pole")

# name: longitude, latitude, half width of the picture in metres
PLACES = {
    "oktogon": (19.0636, 47.5054, 110), "varosliget": (19.0836, 47.5155, 160), "margitsziget": (19.0470, 47.5270, 160),
    "var": (19.0330, 47.5015, 150), "villa": (18.9990, 47.5200, 110), "blaha": (19.0700, 47.4965, 110),
    "moricz": (19.0475, 47.4775, 110), "belvaros": (19.0530, 47.4950, 110), "erzsebetvaros": (19.0720, 47.5010, 90),
    "lakotelep": (19.0405, 47.5440, 150), "zuglo": (19.1130, 47.5180, 110), "kossuth_ter": (19.0465, 47.5070, 130),
    "duna_korzo": (19.0495, 47.4950, 130), "hosok_tere": (19.0777, 47.5149, 130), "raday": (19.0660, 47.4860, 90),
    "keleti": (19.0830, 47.5005, 130), "parking_lot": (19.0480, 47.4660, 130),
}
LAMP_COLORS = {0: (0, 0, 200), 1: (0, 0, 255), 2: (200, 0, 200), 3: (255, 0, 120), 4: (180, 0, 90), 5: (0, 140, 255), 6: (0, 130, 0),
               7: (200, 100, 0), 8: (80, 80, 80), 9: (0, 0, 0), 10: (120, 120, 120)}
CAR_COLORS = ((255, 255, 255), (30, 30, 30), (120, 120, 120), (190, 190, 190), (200, 120, 40), (40, 40, 210), (110, 50, 20), (60, 120, 50),
              (170, 200, 215), (40, 70, 110), (0, 215, 255), (0, 130, 255))


def rectangle(e, n, angle, length, width):
    """Corners of a box whose long side runs along `angle`."""
    u = np.array([np.cos(angle), np.sin(angle)])
    v = np.array([-u[1], u[0]])
    c = np.array([e, n], float)
    return shapely.Polygon([c + u * length / 2 + v * width / 2, c - u * length / 2 + v * width / 2, c - u * length / 2 - v * width / 2,
                            c + u * length / 2 - v * width / 2])


def radians(d):
    """The same data with `dir` as angle counter-clockwise from east, for drawing."""
    out = {}
    for k, v in d.items():
        if isinstance(v, np.ndarray) and "dir" in v.dtype.names:
            v = v.copy()
            v["dir"] = np.radians(90.0 - v["dir"].astype(float))
        out[k] = v
    return out


def picture(name, d, layers, scale=None):
    lon, lat, half = PLACES[name]
    e, n = (float(v) for v in C.to_local(lon, lat))
    scale = scale or 1400 / (2 * half)
    cv = D.Canvas(e - half, n - half, e + half, n + half, scale)
    D.base_map(cv, layers["road"].parts[layers["road"].index.query(cv.box)])
    for g in layers["track"].parts[layers["track"].index.query(cv.box)]:
        cv.polygon(g, (205, 205, 222), (170, 170, 200))
    near = lambda a: a[(np.abs(a["e"] - e) < half + 15) & (np.abs(a["n"] - n) < half + 15)]
    arrow = lambda x, ln, c, w=1: cv.line([(x["e"], x["n"]), (x["e"] + ln * np.cos(x["dir"]), x["n"] + ln * np.sin(x["dir"]))], c, w)
    for f in d["forest"]:
        if f["poly"].intersects(cv.box):
            cv.polygon(f["poly"], (150, 205, 160), (60, 140, 70))
    for x in near(d["crossing"]):
        cv.line([x["a"], x["b"]], {0: (0, 200, 235), 1: (190, 190, 190), 2: (210, 150, 210)}[int(x["kind"])], x["width"] * scale * 0.5)
    for x in near(d["hump"]) if "hump" in d else ():
        cv.polygon(rectangle(x["e"], x["n"], x["dir"], 1.2, x["size"]), (60, 60, 160))
    for x in near(d["parked_car"]):
        ln, wd, _ = P.SIZE[x["kind"]]
        cv.polygon(rectangle(x["e"], x["n"], x["dir"], ln, wd), CAR_COLORS[x["color"]], (60, 60, 60))
        cv.line([(x["e"] + ln * 0.2 * np.cos(x["dir"]), x["n"] + ln * 0.2 * np.sin(x["dir"])),
                 (x["e"] + ln * 0.45 * np.cos(x["dir"]), x["n"] + ln * 0.45 * np.sin(x["dir"]))], (0, 0, 255), 1)
    for x in near(d["shelter"]):
        cv.polygon(rectangle(x["e"], x["n"], x["dir"], x["width"], x["length"]), (220, 90, 90), (90, 0, 0))
        arrow(x, 2.5, (90, 0, 0))
    trees = near(d["tree"])
    over = cv.img.copy()
    for x in trees:
        c = cv.px([(x["e"], x["n"])])[0]
        D.cv2.circle(over, (int(c[0]), int(c[1])), int(x["r"] * scale * 16), D.species_color(int(x["species"])), -1, D.cv2.LINE_AA, 4)
    cv.img = D.cv2.addWeighted(over, 0.3, cv.img, 0.7, 0)
    for x in trees:
        cv.disc(x["e"], x["n"], 0.35, (20, 80, 20))
    for x in d["span"]:
        if abs(x["a"][0] - e) < half + 30 and abs(x["a"][1] - n) < half + 30:
            cv.line([x["a"], x["b"]], (150, 110, 60), 1)
    for x in near(d["mast"]):
        cv.polygon(rectangle(x["e"], x["n"], 0, 0.8, 0.8), (120, 60, 0))
        arrow(x, 2.0, (120, 60, 0))
    for x in near(d["lamp"]):
        c = LAMP_COLORS[int(x["kind"])]
        if x["kind"] == 5:
            cv.line([x["a"], x["b"]], (120, 170, 230), 1)
        else:
            arrow(x, 2.0, c)
        cv.disc(x["e"], x["n"], 0.5, c)
    for x in near(d["signal"]):
        c = [(0, 0, 230), (0, 150, 0)][int(x["phase"])]
        arrow(x, 3.0 if x["kind"] != 2 else 1.6, c, 2)
        cv.disc(x["e"], x["n"], 0.4, c)
    for x in near(d["sign"]):
        arrow(x, 1.4, (200, 60, 0))
    for x in near(d["stop"]):
        arrow(x, 2.0, (0, 0, 0), 2)
        cv.disc(x["e"], x["n"], 0.6, (0, 0, 0))
    marks = {"bench": (20, 60, 140), "bin": (90, 90, 0), "bollard": (0, 0, 0), "bike_stand": (200, 0, 100), "bike_share": (0, 170, 80),
             "post_box": (0, 0, 255), "drinking_fountain": (255, 80, 0), "fountain": (255, 150, 0), "playground": (0, 120, 255),
             "flag": (0, 0, 120), "atm": (0, 90, 0), "machine": (120, 0, 120), "column": (0, 80, 160), "phone": (180, 0, 180),
             "parcel_locker": (0, 60, 220), "container": (0, 140, 60), "hydrant": (60, 60, 255), "cabinet": (100, 100, 100),
             "info": (150, 80, 0), "toilet": (150, 0, 0), "barrier": (0, 0, 160), "power_pole": (90, 60, 30), "kiosk": (0, 100, 200)}
    for k, c in marks.items():
        if k not in d:
            continue
        for x in near(d[k]):
            if k == "bench":
                cv.polygon(rectangle(x["e"], x["n"], x["dir"], 0.6, x["size"]), c)
                arrow(x, 1.0, c)
            elif k == "fountain":
                cv.disc(x["e"], x["n"], x["size"] / 2, c, False)
            else:
                cv.disc(x["e"], x["n"], 0.28 if k == "bollard" else 0.45, c)
    for x in near(d["statue"]):
        cv.disc(x["e"], x["n"], 0.8 if x["kind"] not in (3, 7) else 0.35, (160, 0, 160))
        arrow(x, 1.5, (160, 0, 160))
    if "shop" in d:
        for x in near(d["shop"]):
            u = np.array([np.sin(x["dir"]), -np.cos(x["dir"])]) * x["width"] / 2
            c = np.array([x["e"], x["n"]])
            cv.line([c - u, c + u], (0, 0, 220), 3)
        for x in near(d["door"]):
            cv.disc(x["e"], x["n"], 0.5, (160, 90, 0))
    if "nameplate" in d:
        for x in near(d["nameplate"]):
            arrow(x, 1.5, (0, 150, 0), 2)
    cv.save(f"obj_{name}.png")


def load():
    with open(OBJECTS, "rb") as f:
        return pickle.load(f)


def standing(d):
    """Name -> things that stand on the ground on their own. Hung on wires or walls, lying in the road or on a bridge is left out,
    because roads, tracks and water pass under these. The second value says how many were left out."""
    out = {}
    for k, v in d.items():
        if k in NOT_THINGS or k in ON_WALL:
            continue
        free = np.ones(len(v), bool)
        if "deck" in v.dtype.names:
            free &= v["deck"] == 0
        if k == "lamp":
            free &= ~np.isin(v["kind"], (4, 5, 8))              # wall lantern, wire, wall
        elif k == "hydrant":
            free &= v["kind"] == 0                              # not the covers in the ground
        elif k == "crossing":
            free[:] = False
        elif k == "statue":
            free &= ~np.isin(v["kind"], (3, 5, 12))             # plaques, reliefs and murals hang on walls
        out[k] = v[free], int((~free).sum())
    return out


def collisions(d, layers, index):
    """How many things of every kind stand in a house, on a carriageway, on a track or in water. index: search index of the houses."""
    total = np.zeros(4, int)
    print(f"{'':18}{'tested':>8}{'house':>7}{'road':>7}{'track':>7}{'water':>7}   not tested (on bridges, wires, walls or flat on the ground)")
    for k, (v, left) in standing(d).items():
        if len(v) == 0:
            continue
        xy = np.column_stack([v["e"], v["n"]]).astype(float)
        hit = np.zeros(len(v), bool)
        hit[np.unique(index.query(shapely.points(xy), predicate="within")[0])] = True
        off = np.ones(len(v), bool)
        if k == "parked_car":       # cars in the lane belong there, those half on the kerb have their middle at the kerb
            off = np.isin(v["stands"], (P.STANDS["pavement"], P.STANDS["lot"]))
        n = [int(hit.sum()), int((layers["road"].inside(xy) & off).sum()), int(layers["track"].inside(xy).sum()), int(layers["water"].inside(xy).sum())]
        total += n
        print(f"{k:18}{len(v):8}" + "".join(f"{x:7}" for x in n) + f"   {left}")
    print(f"{'all':18}{'':8}" + "".join(f"{x:7}" for x in total))


def on_walls(d, index):
    """Distance of signs, doors and plates from the outline of the nearest house, and whether they look away from it."""
    rings = shapely.STRtree(shapely.boundary(index.geometries))
    for k in ON_WALL:
        v = d[k]
        if k == "address":
            v = v[v["wall"] == 1]
        elif k == "nameplate":
            v = v[v["mount"] == 0]
        xy = np.column_stack([v["e"], v["n"]]).astype(float)
        _, far = rings.query_nearest(shapely.points(xy), return_distance=True, all_matches=False)
        a = np.radians(90.0 - v["dir"].astype(float))
        front = xy + 0.8 * np.column_stack([np.cos(a), np.sin(a)])
        blocked = len(np.unique(index.query(shapely.points(front), predicate="within")[0]))
        print(f"{k}: {len(v)} on walls, {int((far > WALL_NEAR).sum())} farther than {WALL_NEAR} m from a wall, {blocked} look into a house")


def origin(d):
    """How many things of every kind are mapped and how many are set by rule."""
    names = {"tree": ("mapped", "avenue by rule", "row on a mapped line", "seen in the canopy map"),
             "parked_car": ("in mapped parking lanes or painted bays", "by guess", "on mapped lots", "at mapped taxi stands")}
    for k, v in d.items():
        if isinstance(v, np.ndarray) and "source" in v.dtype.names:
            n = np.bincount(v["source"], minlength=2)
            text = names.get(k, ("mapped", "by rule"))
            print(f"  {k:18}{len(v):8}  " + ", ".join(f"{text[i]} {c}" for i, c in enumerate(n) if c))


def cars(d, index):
    a = radians({"c": d["parked_car"]})["c"]
    body = shapely.polygons(P.outlines(a))
    i, _ = index.query(body, predicate="intersects")
    j, k = shapely.STRtree(body).query(body, predicate="intersects")
    t = d["tree"]
    m, _ = shapely.STRtree(shapely.points(t["e"], t["n"])).query(body, predicate="contains")
    print(f"cars: {len(np.unique(i))} touch a house, {int((j < k).sum())} pairs touch each other, {len(np.unique(m))} stand on a trunk")


def crowded(d):
    """Pairs of trunks and posts closer than half a metre."""
    xy, kind = [], []
    for i, k in enumerate(POSTS):
        v = d[k] if k != "lamp" else d[k][~np.isin(d[k]["kind"], (4, 5, 8))]
        xy.append(np.column_stack([v["e"], v["n"]])); kind.append(np.full(len(v), i))
    xy, kind = np.concatenate(xy).astype(float), np.concatenate(kind)
    pair = cKDTree(xy).query_pairs(0.5, output_type="ndarray")
    names, n = np.unique(np.sort(kind[pair], 1), axis=0, return_counts=True)
    print(f"{len(pair)} pairs of posts closer than 0.5 m:", {f"{POSTS[a]}+{POSTS[b]}": int(c) for (a, b), c in sorted(zip(names, n), key=lambda x: -x[1])[:12]})


def timetable(d):
    """Share of the stops in the timetable of BKK that have a stop post near them."""
    with zipfile.ZipFile(TIMETABLE) as z:
        rows = list(csv.DictReader(io.TextIOWrapper(z.open("stops.txt"), "utf-8-sig")))
    rows = [r for r in rows if r.get("location_type", "") in ("", "0")]
    xy = np.column_stack(C.to_local(np.array([float(r["stop_lon"]) for r in rows]), np.array([float(r["stop_lat"]) for r in rows])))
    inside = shapely.contains_xy(O.playable(), xy[:, 0], xy[:, 1])
    s = d["stop"]
    far = cKDTree(np.column_stack([s["e"], s["n"]])).query(xy[inside])[0]
    print(f"stops: {int(inside.sum())} stops of the timetable in the core; a post stands within 10 m of {(far < 10).mean():.1%}, within 25 m of {(far < 25).mean():.1%}")
    lost = [(rows[i]["stop_name"], round(f)) for i, f in zip(np.flatnonzero(inside), far) if f > 40]
    print(f"  farther than 40 m: {len(lost)}, for example {lost[:12]}")


def light(d):
    """Share of the streets that have a lamp near."""
    l = d["lamp"]
    tree = cKDTree(np.column_stack([l["e"], l["n"]]))
    for group in (("primary", "secondary", "tertiary"), ("residential", "living_street", "unclassified"), ("pedestrian",)):
        p = np.concatenate([T.along(w[1], 10.0, 5.0)[0] for w in O.load("lines") if T.road_class(w[3]) in group and not T.is_underground(w[3])])
        p = p[shapely.contains_xy(O.playable(), p[:, 0], p[:, 1])]
        far = tree.query(p)[0]
        print(f"light: {'/'.join(group)}: {(far < 25).mean():.1%} of {len(p) / 100:.0f} km have a lamp within 25 m, {(far > 45).mean():.1%} none within 45 m")


if __name__ == "__main__":
    data = load()
    layer, made_from = T.load()
    if sys.argv[1:2] == ["pictures"]:
        data = radians(data)
        for key in sys.argv[2:] or PLACES:
            picture(key, data, layer)
    else:
        print("ground and houses from", made_from)
        house = shapely.STRtree(T.houses())      # straight from buildings.pkl, not from the layers that placed the things
        collisions(data, layer, house)
        on_walls(data, house)
        cars(data, house)
        crowded(data)
        timetable(data)
        light(data)
        origin(data)
