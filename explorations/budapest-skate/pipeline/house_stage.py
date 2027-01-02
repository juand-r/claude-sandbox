"""Pictures of single houses as the game has them, seconds after their design was changed, without packing the city and without a browser.

    python house_stage.py prepare [ids or lists.json ...]         keeps what these houses need (walls, roofs, neighbours, heights) in BUILD/house_stage or $HOUSE_STAGE; about two minutes for 2,000 houses
    python house_stage.py tell [--list f.json] [ids ...]           only what `beside` prints: sides, axes, look
    python house_stage.py beside <out folder> [--size 720] [--sheet 4] [--list f.json] [--from 0 --count 4] [ids ...]
                                                                  photograph at the left, game at the right: called by tools/house_beside.mjs, which explains it

The houses are divided by layout.js and built by near_mesh.js of the game (house_mesh.mjs) and drawn by the small ray tracer of the landmark kit.  The shops on the ground floor are invented here.
"""
import argparse
import hashlib
import json
import math
import os
import pickle
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFont, ImageOps

import common
import container
import facade_crowns
import facade_designs
import facade_rules as rules
import facade_table as T
import pack_buildings as B
import packlib as P
from facade_designs import GATE_HERE, SECOND_HERE, SHOP_HERE

HERE = Path(__file__).resolve().parent
TRACER = HERE / "kit" / "meshtool.cpp"                              # compiled into STAGE by tracer()
STAGE = Path(os.environ.get("HOUSE_STAGE", P.BUILD / "house_stage"))
SAME = 0.4                                                          # m: a wall that ends so near to the eave ends there
NEIGHBOURS = 6.0                                                    # metres round a house in which the others are drawn too
EYE = 1.7
SKY_RAYS = 4                                                        # of the tracer: fewer are quicker and more grainy
SIDE_LIGHT, SUN = 38.0, 47.0                                        # the sun stands so many degrees to the left of the front, and so high: both show the relief
NEAREST, FARTHEST, VIEW = 14.0, 60.0, 62.0                          # metres, metres, degrees: the camera stands where the front fills this angle; houses opposite are not drawn, so they are not in the way
GATE = 8                                                            # flag of a front, as FRONT in layout.js


def path_of(id_):
    return STAGE / f"{id_.replace('/', '_')}.pkl"


def ids_in(args):
    """Ids from the command line: as they are, or the "id" of each entry of a list"""
    out = []
    for a in args:
        out += [h["id"] for h in json.loads(Path(a).read_text())] if a.endswith(".json") else [a]
    return list(dict.fromkeys(out))


def prepare(ids):
    """Cuts the houses out of the city."""
    every, walls, roofs, posts, terrain = P.load("buildings.pkl"), P.load("walls.pkl"), P.load("roofs.pkl"), P.load("pack/roof_posts.pkl"), P.Terrain()
    bs, sites = rules.sites(every, walls, P.load("objects.pkl")["shop"])
    number, tree = {b["id"]: k for k, b in enumerate(bs)}, shapely.STRtree([b["poly"] for b in bs])
    lost = [i for i in ids if i not in number]
    if lost:
        raise SystemExit(f"not in the city: {', '.join(lost)}")
    STAGE.mkdir(parents=True, exist_ok=True)
    for i in ids:
        b, s = bs[number[i]], sites[number[i]]
        near = [int(k) for k in tree.query(b["poly"], predicate="dwithin", distance=NEIGHBOURS) if bs[k]["id"] != i]
        r = tuple(int(v) for v in P.region_of(b["poly"].centroid.x, b["poly"].centroid.y))
        s.neighbours = []
        d = dict(b=b, site=s, region=r, walls=walls.get(i, []), posts=posts.get(i, []), roof=roofs.get(i), near=[])
        d["level"] = B.ground_level(b, d["walls"], terrain)
        d["rows"] = B.packed_walls(d["walls"] + d["posts"], [0] * (len(d["walls"]) + len(d["posts"])), r, d["level"], terrain)
        for k in near:
            q = bs[k]
            d["near"].append(dict(b={n: q[n] for n in ("id", "eave", "roof_mat", "color", "roof_color")}, level=B.ground_level(q, walls.get(q["id"], []), terrain), walls=walls.get(q["id"], []), roof=roofs.get(q["id"])))
        part = path_of(i).with_suffix(f".{os.getpid()}")
        part.write_bytes(pickle.dumps(d, protocol=5))
        part.replace(path_of(i))
    print(f"{len(ids)} houses in {STAGE}")


def house(id_):
    """What prepare() kept, with the height and the street sides of the design"""
    if not path_of(id_).exists():
        prepare([id_])
    h, design = pickle.loads(path_of(id_).read_bytes()), facade_designs.designs().get(id_)
    if design:
        eave, levels = facade_designs.raised(design, h["b"])
        up = eave - h["b"]["eave"]
        higher = lambda w: (*w[:5], w[5] + up if abs(w[5] - h["b"]["eave"]) < SAME else min(w[5], eave), w[6])          # as buildings_walls.py will cut them, but for the walls that the neighbours cover
        h["rows"] = [[*r[:5], r[5] + round((higher(w)[5] - w[5]) * 100), r[6], k[6], r[8]] for r, w, k in zip(h["rows"], h["walls"] + h["posts"], facade_designs.opened(design, h["walls"]) + h["posts"])]
        h["walls"] = facade_designs.opened(design, [higher(w) for w in h["walls"]])
        if h["roof"]:
            h["roof"] = {**h["roof"], "v": h["roof"]["v"] + [0, 0, up]}
        h["b"] = {**h["b"], "eave": eave, "levels": levels, "map": (h["b"]["levels"], h["b"]["eave"], h["b"]["h_src"])}
    return h


# ---------------------------------------------------------------- one house as the arrays of a region file

def shops(wl, bt, arrays):
    """Invented shop fronts for the ground floors that have some, as array "sf": one for each axis."""
    import names_walls as W
    region = W.Region.of(wl, bt, arrays)
    out = []
    for i in range(len(wl)):
        n, gate, row = int(region.cells[i, 0]), int(region.cells[i, 2]), region.bt[region.src[i, 6]]
        if not n or region.src[i, 7] & 255 not in (rules.STREET, rules.OPEN) or not int(W.field(row, "flags")) & T.FLAG_SHOPS:
            continue
        plan = region.plans.get(i)
        if plan is None:
            if region.src[i, 7] & 255 != rules.STREET:
                continue
            want = round(float(W.field(row, "shopShare")) * n)
            out += [(i, a, 1 + a % 30 | (W.SECOND if a % 3 == 2 else 0) << 8) for a in range(n) if a != gate][:want]
        else:
            out += [(i, a, 1 + a % 30 | (W.SECOND if plan[a] == SECOND_HERE else 0) << 8) for a in np.flatnonzero((plan == SHOP_HERE) | (plan == SECOND_HERE))] + [(i, a, GATE << 8) for a in np.flatnonzero(plan == GATE_HERE)]
    return np.array(sorted((i, int(a), v) for i, a, v in out), np.uint16).reshape(-1, 3).view(np.int16)


def arrays_of(h):
    """wl, bt, dw, dc, bp, sf, rv, ri of one house by the rules and the designs of this moment"""
    b, design = h["b"], facade_designs.designs().get(h["b"]["id"])
    h["site"].bay = facade_designs.axes_of(design, h["walls"]) if design else None
    table, fronts = T.rows_of([b], [h["site"]])
    T.put(table[0], "ground", h["level"] * 100)
    d = B.Designs(table)
    looks = d.add(design, 0, h["walls"] + h["posts"], 0) if design else np.zeros(len(h["rows"]), int)
    wl = np.array(h["rows"], np.int64).reshape(-1, 9)
    wl[:, 6] = looks
    out = dict(wl=B.wrap(wl), **d.arrays())
    roof = facade_crowns.added(h["roof"], design, h["walls"], b["eave"]) if design else h["roof"]
    v, f = B.packed_roof(roof, 0, b["roof_mat"], h["region"], h["level"]) if roof else (np.zeros((0, 6), int), np.zeros((0, 3), int))
    out.update(rv=B.wrap(v), ri=f.astype(np.uint16).reshape(-1))
    out["sf"] = shops(out["wl"], out["bt"], [out[k] for k in ("dw", "dc", "bp")])
    return out, fronts[0]


def around(h):
    """Neighbours as plain bodies: walls, roofs, colours of wall and roof"""
    cw, cr, ci, cc, base = [], [], [], [], 0
    for k, q in enumerate(h["near"]):
        look = facade_designs.designs().get(q["b"]["id"])
        wall = look.look.get("wall") if look else q["b"]["color"]
        cc.append([*T.hex_rgb(wall or "#c4b79f"), *T.hex_rgb(q["b"]["roof_color"] or "#8a6a58")])
        r, level = h["region"], q["level"]
        cw += [[P.qx(e0, r[0]), P.qz(n0, r[1]), P.qx(e1, r[0]), P.qz(n1, r[1]), round((level + (z0 if z0 > 0.5 and kind != rules.FIRE else -1.0)) * 100), round((level + z1) * 100), k, 0, 0] for e0, n0, e1, n1, z0, z1, kind in q["walls"]]
        if q["roof"]:
            v, f = B.packed_roof(q["roof"], k, q["b"]["roof_mat"], r, level)
            cr.append(v); ci.append(f + base); base += len(v)
    return dict(cw=B.wrap(np.array(cw, int).reshape(-1, 9)), cr=B.wrap(np.concatenate(cr)) if cr else np.zeros((0, 6), np.int16), ci=np.concatenate(ci).astype(np.uint32).reshape(-1) if ci else np.zeros(0, np.uint32),
                cc=np.array(cc, np.uint8).reshape(-1, 6))


# ---------------------------------------------------------------- camera

def clear(h, a, b):
    """Is there no wall of a neighbour, nor one of the house itself, between two places?"""
    w = np.array([w[:4] for walls in (h["walls"], *(q["walls"] for q in h["near"])) for w in walls], float)
    side = lambda p, q, r: (q[..., 0] - p[..., 0]) * (r[..., 1] - p[..., 1]) - (q[..., 1] - p[..., 1]) * (r[..., 0] - p[..., 0])
    return not ((side(a, b, w[:, :2]) * side(a, b, w[:, 2:]) < 0) & (side(w[:, :2], w[:, 2:], a) * side(w[:, :2], w[:, 2:], b) < 0)).any()


def camera(h, wish, shot, size):
    """Where the picture of a house is taken from: dict(eye (east, north, metres above the pavement), at, fov, side).
    wish: {"side", "far", "along", "up", "wide"} of the design, all optional; shot: where the photographer stood (east, north), or None."""
    b, sides = h["b"], facade_designs.sides(h["walls"])
    if not sides:
        raise ValueError(f"{b['id']}: no wall at a street or in the open")
    middle = lambda ks: np.mean([[h["walls"][k][0] + h["walls"][k][2], h["walls"][k][1] + h["walls"][k][3]] for k in ks], 0) / 2
    if "side" in wish:
        side = min(sides, key=lambda s: facade_designs.turned(s[0], wish["side"]))
    elif shot is not None:                                          # the side that he had before him
        seen = lambda s: max(a * math.cos(math.radians(facade_designs.turned(s[0], math.degrees(math.atan2(*(np.array(shot) - middle(ks)))) % 360))) for a, ks in s[2])
        side = max(sides, key=seen)
    else:
        side = sides[0]
    d = math.radians(side[0])
    out, right = np.array([math.sin(d), math.cos(d)]), np.array([-math.cos(d), math.sin(d)])
    pts = np.array([p for _, ks in side[2] for k in ks for p in (h["walls"][k][:2], h["walls"][k][2:4])], float)
    t, o = pts @ right, (pts @ out).max()
    mid, wide, high = (t.min() + t.max()) / 2, t.max() - t.min(), b["eave"] + 0.7 * b["roof_h"]
    along, far = wish.get("along"), wish.get("far")
    if shot is not None and along is None and far is None and "side" not in wish:
        a, f = np.array(shot) @ right - mid, np.array(shot) @ out - o
        if 5 < f < FARTHEST and abs(a) < 1.2 * f + wide / 2:
            along, far = a, f
    along = 0.25 * min(wide, 20) if along is None else along
    place = lambda f: right * (mid + along) + out * (o + f)
    if far is None:
        far = min(FARTHEST, max(NEAREST, max(wide * size[1] / size[0], high) / 2 / math.tan(math.radians(VIEW / 2))))
    while far > 6 and not clear(h, right * mid + out * (o + 0.5), place(far)):
        far *= 0.85                                                 # a narrow street or a courtyard: nearer, before the house that stands in the way
    eye = np.array([*place(far), EYE + wish.get("up", 0.0)])
    corners = np.array([[*(right * s + out * o), z] for s in (t.min(), t.max()) for z in (0.0, high)])
    look = np.array([*(right * mid + out * o), high * 0.5])
    for _ in range(4):                                              # the middle of the picture between the outermost corners
        f = (look - eye) / np.linalg.norm(look - eye)
        r_ = np.cross(f, [0, 0, 1]); r_ /= np.linalg.norm(r_); u = np.cross(r_, f)
        q = corners - eye
        x, y = q @ r_ / (q @ f), q @ u / (q @ f)
        look = eye + f + r_ * (x.min() + x.max()) / 2 + u * (y.min() + y.max()) / 2
    half = max((y.max() - y.min()) / 2, (x.max() - x.min()) / 2 * size[1] / size[0]) * 1.1 * wish.get("wide", 1.0)
    return dict(eye=eye, at=look, fov=min(115.0, 2 * math.degrees(math.atan(half))), side=side[0], far=float(far), along=float(along))


# ---------------------------------------------------------------- pictures

def describe(h, arrays, front):
    """What the designer wants to know about a house: its sides with the axes they have now, and the look"""
    b, lines = h["b"], []
    import names_walls as W
    region = W.Region.of(arrays["wl"], arrays["bt"], [arrays[k] for k in ("dw", "dc", "bp")])
    for d, length, parts in facade_designs.sides(h["walls"]):
        lines.append(f"side {d}: " + ", ".join(f"{a:.1f} m / {int(region.cells[ks[0], 0])} axes" for a, ks in parts))
    keys = ("floorH", "groundH", "bay", "pier", "mod1", "mod1b", "mod2", "modTop", "modTopB", "modGround", "door", "shop", "balcony", "balconyShare", "balconyFloors", "corniceKind", "cornice", "courses", "quoins", "rustic", "parapet", "plinth",
            "plaster", "baseMat", "wall", "trim", "base", "frame", "roof", "dirt")
    say = lambda v: f"{v:.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)
    lines.append(f"{front['style']}, {front['levels']} storeys (map {'{} with eave {:.1f} m from {}'.format(*b.get('map', (b['levels'], b['eave'], b['h_src'])))}), eave {b['eave']:.1f} m, roof {b['roof_h']:.1f} m {b['roof']} {b['roof_mat']}; " + ", ".join(f"{k} {say(front.get(k))}" for k in keys if front.get(k) is not None))
    return lines


def tracer():
    """The program that draws, compiled anew when its source has changed"""
    path = STAGE / f"meshtool_{hashlib.sha256(TRACER.read_bytes()).hexdigest()[:12]}"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        fresh = path.with_suffix(f".{os.getpid()}")
        subprocess.run(["g++", "-O2", "-march=native", "-std=c++17", str(TRACER), "-o", str(fresh), "-lpthread"], check=True)
        fresh.replace(path)                                         # in one step: several designers may start at the same time
    return str(path)


def draw(out, size, jobs):
    """jobs: [{"id", "shot": [e, n] or None}].  Writes <id>.png and <id>.json"""
    houses, arrays, heads = [house(j["id"]) for j in jobs], {}, []
    with tempfile.TemporaryDirectory() as t:
        for k, (h, j) in enumerate(zip(houses, jobs)):
            a, front = arrays_of(h)
            design = facade_designs.designs().get(j["id"])
            cam = camera(h, {**(design.view() if design else {}), **j.get("camera", {})}, j.get("shot"), size)
            arrays.update({f"{n}_{k}": v for n, v in {**a, **around(h)}.items()})
            cx, cn = (h["region"][0] + 0.5) * P.REGION, (h["region"][1] + 0.5) * P.REGION
            local = lambda p: [float(p[0] - cx), float(p[1] - cn), float(p[2])]
            j.update(name=f"h{k}", eye_=local(cam["eye"]), at_=local(cam["at"]), cam=cam, lines=describe(h, a, front), design=design)
            heads.append(dict(name=f"h{k}", eye=[j["eye_"][0], -j["eye_"][1]], level=h["level"] - B.PAVEMENT))
        container.write(f"{t}/in.bin", dict(fields=T.FIELDS, styles=P.STYLES, roofMats=P.ROOF_MATS, pieces=str(common.DATA / "pieces"), houses=heads), arrays)
        subprocess.run(["node", str(HERE / "house_mesh.mjs"), f"{t}/in.bin", t], check=True)

        program = tracer()

        def one(j):
            sun = (j["cam"]["side"] + SIDE_LIGHT) % 360
            subprocess.run([program, "render", f"{t}/{j['name']}.mesh", f"{t}/{j['name']}.ppm", *map(str, size), *map(str, j["eye_"]), *map(str, j["at_"]), str(j["cam"]["fov"]), str(sun), str(SUN), "0", "2", str(SKY_RAYS)], check=True)
            stem = Path(out) / j["id"].replace("/", "_")
            Image.open(f"{t}/{j['name']}.ppm").save(f"{stem}.png")
            cam = {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in j["cam"].items()}
            stem.with_suffix(".json").write_text(json.dumps(dict(id=j["id"], camera=cam, lines=j["lines"], designed=bool(j["design"]))))
        with ThreadPoolExecutor(2) as pool:
            list(pool.map(one, jobs))


def pair(out, entry, size, font):
    """Photograph and game side by side, with a line of text.  The other photographs of the house stand small in the corner of the first."""
    W, H, bar = *size, 26
    im = Image.new("RGB", (2 * W, H + bar), (24, 24, 24))
    photos = [p for p in entry.get("photos", []) if Path(p["file"]).exists()]
    for k, p in enumerate(photos[:3]):
        q = ImageOps.exif_transpose(Image.open(p["file"])).convert("RGB")
        q = ImageOps.contain(q, (W, H) if k == 0 else (W // 4, H // 4))
        im.paste(q, ((W - q.width) // 2, (H - q.height) // 2) if k == 0 else ((k - 1) * (W // 4 + 4), H - q.height))
    im.paste(Image.open(Path(out) / f"{entry['id'].replace('/', '_')}.png"), (W, 0))
    first = photos[0] if photos else {"year": "no photograph", "title": "", "maker": "", "licence": ""}
    ImageDraw.Draw(im).text((6, H + 4), f"{entry['id']}  {entry.get('address', '')}  |  photograph {first['year']}: {first['title'][:60]}, {first['maker'][:24]}, {first['licence']}", fill=(235, 235, 235), font=font)
    return im


def beside(out, size, per_sheet, entries):
    """Draws these houses"""
    Path(out).mkdir(parents=True, exist_ok=True)
    t = time.time()
    shot = lambda e: next(([p["camera"][0], -p["camera"][1]] for p in e.get("photos", [])[:1] if p.get("camera")), None)
    draw(out, size, [dict(id=e["id"], shot=shot(e)) for e in entries])
    sheets(out, size, per_sheet, entries)
    print(f"\n{len(entries)} houses in {time.time() - t:.0f} s: {out}/<id>_beside.png, sheet_<n>.png")


def sheets(out, size, per_sheet, entries):
    """Writes <id>_beside.png for each house and sheet_<n>.png for every `per_sheet` of them; prints what the designer needs to know."""
    font = ImageFont.truetype("DejaVuSans.ttf", 14)
    pairs = []
    for e in entries:
        im = pair(out, e, size, font)
        im.save(Path(out) / f"{e['id'].replace('/', '_')}_beside.png")
        pairs.append(im)
        info = json.loads((Path(out) / f"{e['id'].replace('/', '_')}.json").read_text())
        print(f"\n{e['id']}  {e.get('address', '')}  {'designed' if info['designed'] else 'by the rules'}; camera before side {info['camera']['side']}, far {info['camera']['far']:.0f}, along {info['camera']['along']:.0f}")
        print("\n".join("  " + line for line in info["lines"]))
    for n in range(0, len(pairs), per_sheet):
        part = pairs[n:n + per_sheet]
        columns = 1 if len(part) < 3 else 2
        w, h = part[0].size
        sheet = Image.new("RGB", (columns * w, -(-len(part) // columns) * h))
        for k, im in enumerate(part):
            sheet.paste(im, (k % columns * w, k // columns * h))
        sheet.save(Path(out) / f"sheet_{n // per_sheet + 1}.png")


def wanted(args):
    """Entries of the lists: those named by id, or --from .. --count of the first list.  Designed houses that stand in no list have the photographs of their design only as titles."""
    a = argparse.ArgumentParser(prog="house_beside.mjs")
    a.add_argument("out"); a.add_argument("ids", nargs="*"); a.add_argument("--list", action="append", default=[]); a.add_argument("--from", type=int, default=0, dest="first"); a.add_argument("--count", type=int, default=4)
    a.add_argument("--size", type=int, default=720); a.add_argument("--sheet", type=int, default=4); a.add_argument("--designed", help="all houses of this file of facades_ref/designed")
    a = a.parse_args(args)
    entries = [e for f in a.list for e in json.loads(Path(f).read_text())]
    ids = a.ids + ([h["id"] for h in json.loads((facade_designs.FOLDER / f"{a.designed}.json").read_text())["houses"]] if a.designed else [])
    by_id = {e["id"]: e for e in entries}
    return a.out, (a.size, a.size), a.sheet, [by_id.get(i, {"id": i}) for i in ids] or entries[a.first:a.first + a.count]


def tell(entries):
    """The sides and the look of houses, without a picture"""
    for e in entries:
        h = house(e["id"])
        a, front = arrays_of(h)
        print(e["id"], e.get("address", ""), "\n  " + "\n  ".join(describe(h, a, front)))


if __name__ == "__main__":
    if sys.argv[1:2] == ["prepare"]:
        prepare(ids_in(sys.argv[2:]))
    elif sys.argv[1:2] == ["beside"]:
        beside(*wanted(sys.argv[2:]))
    elif sys.argv[1:2] == ["tell"]:
        tell(wanted(["", *sys.argv[2:]])[3])
    elif sys.argv[1:2] == ["sheets"]:                               # once more with the pictures that are there now
        sheets(*wanted(sys.argv[2:]))
    else:
        raise SystemExit(__doc__)
