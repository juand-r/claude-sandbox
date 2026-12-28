"""Where to stand to see the front of a house in the game: a list for tools/shot.mjs.

    cd <game>/pipeline; /home/user/budapest-raw/venv/bin/python $S/bin/front_cam.py out.json "Wesselényi utca 4" w123456 "name=Váci utca 11/a" ...

Each argument is an address (street and number as in the map), an id of the map, or name=<either>, @<degrees> behind it chooses the side
(compass direction in which that side looks), ~<metres> the distance.  The camera stands 1.7 m above the ground before the longest side at a street, as far away as the
street allows (at most 45 m), and looks at the middle of the wall.
"""
import json, math, re, sys
sys.path.insert(0, ".")
import numpy as np, shapely
from shapely.geometry import LineString, Point
import packlib as P

out, args = sys.argv[1], sys.argv[2:]
bs = [b for b in P.load("buildings.pkl") if b["zone"] == "core"]
walls = P.load("walls.pkl")
by_id = {b["id"]: b for b in bs}
where = {}
for b in bs:
    if b["street"] and b["number"]:
        for n in re.split(r"[;,]", str(b["number"])):
            where.setdefault((b["street"].lower() + " " + n.strip().lower()), []).append(b)
        m = re.match(r"^(\d+)\s*[-–]\s*(\d+)$", str(b["number"]))
        if m:
            for n in range(int(m[1]), int(m[2]) + 1):
                where.setdefault(f"{b['street'].lower()} {n}", []).append(b)
polys = np.array([b["poly"] for b in bs], dtype=object)
tree = shapely.STRtree(polys)


def find(key):
    if key in by_id:
        return by_id[key]
    c = where.get(key.lower())
    if not c:
        p = [k for k in where if k.startswith(key.lower())][:6]
        print(f"nothing at {key!r}; near: {p}")
        return None
    return max(c, key=lambda b: b["poly"].area)


def camera(b, side=None, far=None):
    rows = [w for w in walls.get(b["id"], []) if w[6] == 0] or [w for w in walls.get(b["id"], []) if w[6] == 3] or list(walls.get(b["id"], []))
    if not rows:                                       # a landmark or a part: the outline
        c = list(b["poly"].exterior.coords)
        rows = [(*p, *q, 0, b["eave"], 0) for p, q in zip(c[1:], c)] if b["poly"].exterior.is_ccw else [(*p, *q, 0, b["eave"], 0) for p, q in zip(c, c[1:])]
    look = lambda w: math.degrees(math.atan2(w[3] - w[1], -(w[2] - w[0]))) % 360        # direction in which a wall looks: outside is on the right of the way from the first to the second point
    look = lambda w: (math.degrees(math.atan2(w[2] - w[0], w[3] - w[1])) + 90) % 360
    size = lambda w: math.hypot(w[2] - w[0], w[3] - w[1])
    turn = lambda a, d: abs((a - d + 180) % 360 - 180)
    score = {}
    for w in rows:
        d = look(w)
        score[round(d)] = sum(size(v) * (turn(look(v), d) < 12) for v in rows) - (0 if side is None else 1000 * (turn(d, side) > 40))
    d = max(score, key=score.get)
    mine = [w for w in rows if turn(look(w), d) < 12]
    r = math.radians(d); nx, ny = math.sin(r), math.cos(r)
    pts = np.array([p for w in mine for p in ((w[0], w[1]), (w[2], w[3]))])
    t = pts @ [ny, -nx]; o = (pts @ [nx, ny]).max()
    mid = (t.min() + t.max()) / 2; wide = t.max() - t.min()
    e, n = mid * ny + o * nx, -mid * nx + o * ny
    ray = LineString([(e + nx * 0.5, n + ny * 0.5), (e + nx * 60, n + ny * 60)])
    free = min([60.0] + [polys[k].distance(Point(e + nx * 0.5, n + ny * 0.5)) for k in tree.query(ray, predicate="intersects") if bs[k]["id"] != b["id"]])
    h = b["eave"] + b["roof_h"] * 0.6
    dist = far or min(max(6.0, free - 1.2), 45.0, max(14.0, 0.75 * max(wide, h * 1.25)))
    fov = min(95.0, max(42.0, 2 * math.degrees(math.atan(max(wide * 0.62 * 0.78, h * 0.62) / dist))))
    pitch = math.degrees(math.atan2(h * 0.5 - 1.7, dist))
    return dict(at=f"{e + nx * dist:.1f},+1.7,{-(n + ny * dist):.1f}", look=f"{(d + 180) % 360:.0f},{pitch:.0f}", fov=round(fov)), dict(id=b["id"], wide=round(wide, 1), eave=round(b["eave"], 1), style=b["style"], levels=b["levels"], looks=round(d), free=round(free, 1), dist=round(dist, 1))


rows = []
for a in args:
    name, _, key = a.rpartition("=")
    m = re.match(r"^(.*?)(?:@(\d+))?(?:~(\d+))?$", key)
    b = find(m[1].strip())
    if b is None:
        continue
    cam, info = camera(b, float(m[2]) if m[2] else None, float(m[3]) if m[3] else None)
    name = name or re.sub(r"[^\w-]+", "_", m[1].strip())
    rows.append(dict(name=name, **cam, hour=13, day=172, weather="fair"))
    print(name, info, cam)
json.dump(rows, open(out, "w"), indent=0, ensure_ascii=False)
