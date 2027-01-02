"""Stage 2: copies of street furniture and parked cars for the near files (web/src/world/props.js), from BUILD/objects.pkl and prop_kinds.py.

Array "pp", 8 words of 16 bits for each copy: x, z (2 cm from the centre of the region), y (cm above the sea), kind | variant << 8, yaw (65536 = 360 degrees),
pitch | roll << 8 (half degrees, signed), tint | sky << 8, scale (128 = 1) | flags << 8.  "props" in the header: [first, count] for each of the 16 tiles.

    python pack_props.py [k/n]            after pack_shops.py: memorial plaques hang beside the windows that it has given to the houses;
                                          after pack_game.py: no car is parked where a task begins or has a gate or a blot
"""
import json
import re
import sys
from collections import Counter

import numpy as np
import shapely
from scipy.spatial import cKDTree

import bridge_lamps
import common
import in_landmarks
import packlib as P
import prop_kinds as K
import roof_posts
import stairs_places
import transit_room
from landmark_solids import Solids
from lane_places import at_places, in_the_way
from masts_places import onto_pavement
from pack_buildings import replaced
from pack_wires import Net, masts_in_use
from plaque_places import beside_windows
from props_tidy import MARGIN, Tidy
from surface import Surface

LAWN = ("grass", "forest", "scrub", "garden")                      # no car stands there with all four wheels
SEATS, ROUND_SEAT, TOO_STEEP = ("bench", "table", "picnic", "chess", "bin"), 0.8, 25.0     # kinds that begin so; metres round each and degrees: where the ground is steeper there is none
GROUND_CAR = 3.8                                                   # degrees by which a car leans that stands with two wheels on the kerb
TIPPED = (17.0, 8.5)                                              # degrees: where the ground is steeper lengthways or sideways nobody parks; there a wall is missing on the map
TASK_ROOM = 1.0                                                    # metres round the start, a gate or a blot of a task without a parked car: he is 0.84 m wide and turns there
OVAL = ("Vörösmarty tér",)                                         # stations whose stairs have a parapet of pale stone with oval openings (photograph of 3 June 2026)
BARRED = ("Astoria",)                                             # stations whose stairs have a railing of bars round them and not a parapet of granite (photographs of 2023 to 2025, docs/sources/known_city.md)
CONTAINER = {"glass": "glass_green", "plastic": "plastic_yellow", "paper": "paper_blue"}


def seeded(e, n, salt):
    """Number 0..1 that depends only on the place."""
    a = np.sin(np.round(np.asarray(e) * 10) * 12.9898 + np.round(np.asarray(n) * 10) * 78.233 + salt * 37.719) * 43758.5453
    return a - np.floor(a)


class Copies:
    """Collects copies: e, n, compass direction, kind, tint, scale, on a bridge or not, stands (0 upright, 1 on wheels, 2 on wheels half on the kerb)."""

    def __init__(self):
        self.rows = []

    def add(self, kind, e, n, direction, tint="none", scale=1.0, deck=0, stands=0, variant=0):
        e = np.atleast_1d(np.asarray(e, float))
        k = np.broadcast_to(np.asarray([K.NUMBER[kind]] if isinstance(kind, str) else kind), e.shape)
        t = np.broadcast_to(np.asarray([K.TINT[tint]] if isinstance(tint, str) else tint), e.shape)
        self.rows.append(np.column_stack([e, np.atleast_1d(np.asarray(n, float)), np.broadcast_to(direction, e.shape), k, t, np.broadcast_to(scale, e.shape), np.broadcast_to(deck, e.shape), np.broadcast_to(stands, e.shape), np.broadcast_to(variant, e.shape)]))

    def all(self):
        return np.concatenate(self.rows)


def names(codes, array):
    c = codes[array]["kind"]
    out = {}
    for k, v in (c.items() if isinstance(c, dict) else enumerate(c)):
        out[len(out) if isinstance(k, tuple) else int(k)] = v
    return out


def collect(o):
    c, codes = Copies(), o["meta"]["codes"]
    unknown = {}
    special = {"mast", "shelter", "bike_stand", "bike_share", "container", "parcel_locker", "table", "kiosk", "metro_door", "nameplate", "parked_car", "lamp", "fountain", "span", "crossing"}
    for array in sorted({a for a, _ in K.FROM} | {"container", "parcel_locker"}):
        x, label = o[array], names(codes, array)
        for k in np.unique(x["kind"]):
            word = label[int(k)]
            m = x[x["kind"] == k]
            deck = m["deck"] if "deck" in m.dtype.names else 0
            if (array, word) in K.LEFT_OUT:
                continue
            if array in ("container", "parcel_locker"):
                if array == "container":
                    c.add("container_dome" if word in CONTAINER else "container_box", m["e"], m["n"], m["dir"], CONTAINER.get(word, "clothes" if word == "clothes" else "none"), deck=deck)
                else:
                    c.add("locker", m["e"], m["n"], m["dir"], word if word in K.TINT else "other", deck=deck)
                continue
            if (array, word) not in K.FROM:
                if array not in special:
                    unknown[array, word] = len(m)
                continue
            if not K.FROM[array, word]:                            # jets out of the pavement: no basin and no bowl stands there
                continue
            choice = np.array([K.NUMBER[n] for n in K.FROM[array, word]])
            kind = choice[(seeded(m["e"], m["n"], 1) * len(choice)).astype(int)]
            tint, scale, stands = 0, 1.0, 0
            if array == "lamp":
                tint = np.array([K.TINT[t] for t in ("sodium", "led_warm", "led_neutral")])[m["tint"]]
                estate = (seeded(np.floor(m["e"] / 400) * 400, np.floor(m["n"] / 400) * 400, 7) < 0.45) & (word == "park")                                   # the same kind of lamp in a whole park
                kind = np.where(estate, K.NUMBER["lamp_park_globe"], kind)
            elif array == "parked_car":
                colour = codes["parked_car"]["color"]
                tint = np.array([K.TINT[colour[i]] for i in range(len(colour))])[m["color"]]
                stands = np.where(m["stands"] == 1, 2, 1)
            elif array == "statue" and word in ("statue", "equestrian", "obelisk", "cross", "bust", "sculpture"):
                scale = np.clip(np.where(m["h"] > 0, m["h"] / {"statue": 4.2, "equestrian": 6.0, "obelisk": 4.0, "cross": 3.2, "bust": 2.2, "sculpture": 3.0}[word], 1.0), 0.6, 1.8)
            elif array == "fountain":
                big = m["size"] > 8
                kind = np.where(big, K.NUMBER["fountain_large"], K.NUMBER["fountain_small"])
                scale = np.clip(m["size"] / np.where(big, 11.0, 5.0), 0.4, 1.95)
            elif array == "shelter":
                kind = np.where(m["length"] > 6, K.NUMBER["shelter_long"], K.NUMBER["shelter"])
            c.add(kind, m["e"], m["n"], m["dir"], tint, scale, deck, stands)
    bicycles(c, o, names(codes, "bike_stand"), names(codes, "bike_share"))
    tables(c, o)
    others(c, o, names(codes, "metro_door"), names(codes, "nameplate") if "kind" in codes["nameplate"] else codes["nameplate"]["mount"])
    masts(c)
    if unknown:
        print("no kind of prop for:", unknown)
    return c.all()


def row(m, count, step, across=0.0):
    """Places side by side: -> e, n, dir, index of the row.  Side by side means at right angles to dir."""
    i = np.repeat(np.arange(len(m)), count)
    j = np.concatenate([np.arange(c) - (c - 1) / 2 for c in count]) if len(m) else np.zeros(0)
    a = np.radians(m["dir"][i])
    return m["e"][i] + np.cos(a) * j * step + np.sin(a) * across, m["n"][i] - np.sin(a) * j * step + np.cos(a) * across, m["dir"][i], i


def bicycles(c, o, stand, share):
    m = o["bike_stand"]
    hoops = m[np.isin(m["kind"], [k for k, v in stand.items() if v in ("hoops", "rack", "shed")])]
    e, n, d, i = row(hoops, np.clip(hoops["count"], 1, 30), 0.8)
    c.add("bike_hoop", e, n, d, deck=hoops["deck"][i])
    loops = m[np.isin(m["kind"], [k for k, v in stand.items() if v == "wall_loops"])]
    e2, n2, d2, i2 = row(loops, np.clip(loops["count"], 1, 20), 0.6)
    c.add("bike_wall_loop", e2, n2, d2)
    colours = np.array([K.TINT[t] for t in ("black", "blue", "red", "white", "green", "silver", "grey", "orange")])
    take = seeded(e, n, 3) < 0.42
    side = np.where(seeded(e, n, 4) < 0.5, 0, 180)
    a = np.radians(d[take])
    c.add("bike", e[take] + np.cos(a) * 0.17, n[take] - np.sin(a) * 0.17, d[take] + side[take] + (seeded(e, n, 5)[take] - 0.5) * 8, colours[(seeded(e, n, 6)[take] * len(colours)).astype(int)], deck=hoops["deck"][i][take])
    s = o["bike_share"]
    count = np.clip((s["count"] * (0.25 + 0.55 * seeded(s["e"], s["n"], 8))).astype(int), 3, 16)
    e, n, d, i = row(s, count, 0.62)
    c.add("bubi", e, n, d + (seeded(e, n, 9) - 0.5) * 7, deck=s["deck"][i])
    st = s[np.isin(s["kind"], [k for k, v in share.items() if v == "station"])]
    a = np.radians(st["dir"])
    half = np.clip(st["count"], 6, 30) * 0.31 + 0.8
    c.add("bubi_sign", st["e"] + np.cos(a) * half, st["n"] - np.sin(a) * half, st["dir"], deck=st["deck"])


def tables(c, o):
    t = o["table"]
    t = t.copy()                                                   # guests and waiters push them about: no two stand in line exactly
    e, n = t["e"].copy(), t["n"].copy()
    t["e"], t["n"], t["dir"] = e + (seeded(e, n, 21) - 0.5) * 0.24, n + (seeded(e, n, 22) - 0.5) * 0.24, (t["dir"] + (seeded(e, n, 23) - 0.5) * 18) % 360
    c.add(np.where(t["seats"] > 2, K.NUMBER["table_four"], K.NUMBER["table_two"]), t["e"], t["n"], t["dir"])
    colour = o["meta"]["codes"]["table"]["color"]
    m = t[t["umbrella"] > 0]
    c.add("parasol", m["e"], m["n"], m["dir"], np.array([K.TINT[colour[i]] for i in range(len(colour))])[m["color"]])


def others(c, o, metro, mount):
    k = o["kiosk"]
    c.add(np.where(k["width"] < 3.0, K.NUMBER["kiosk_green"], K.NUMBER["kiosk_modern"]), k["e"], k["n"], k["dir"])
    d = o["metro_door"]
    s = d[np.isin(d["kind"], [i for i, v in metro.items() if v == "stairs"]) & (d["building"] == 0)]
    way = np.where(np.isfinite(s["dir"]), s["dir"], 0)              # dir: the way down; the model leads down towards +y
    e, n, way, there = stairs_places.fit(s["e"], s["n"], way)
    kind = np.select([np.isin(s["station"], BARRED), np.isin(s["station"], OVAL)], [K.NUMBER["metro_stairs_bars"], K.NUMBER["metro_stairs_oval"]], K.NUMBER["metro_stairs"])
    c.add(kind[there], e[there], n[there], (way[there] + 180) % 360)
    a = np.radians(way)
    post = onto_pavement(np.column_stack([e - np.sin(a) * 0.6 + np.cos(a) * 2.0, n - np.cos(a) * 0.6 - np.sin(a) * 2.0]), np.full(len(e), 8.0))
    c.add("metro_sign", post[:, 0], post[:, 1], (way + 180) % 360)
    p = o["nameplate"]
    posts = p[np.isin(p["mount"], [i for i, v in (mount.items() if isinstance(mount, dict) else enumerate(mount)) if v == "post"])]
    c.add("sign_street_name", posts["e"], posts["n"], posts["dir"])


def masts(c):
    """Masts of trams, trolleybuses and railways: from the data of the rails, whose wires end at them (objects.pkl has other places)."""
    net = Net()
    use, tall = masts_in_use(net)
    m, kinds, on_bridge, tall = net.masts[use > 0], net.kinds, use[use > 0] == 2, tall[use > 0]
    kind = np.where(m["kind"] == kinds.index("trolley"), K.NUMBER["mast_trolley"], np.where(np.isin(m["kind"], [kinds.index("rail"), kinds.index("hev")]), K.NUMBER["mast_rail"], K.NUMBER["mast_tram"]))
    old = (kind == K.NUMBER["mast_tram"]) & (np.hypot(m["e"] - 900, m["n"] - 300) < 2600)                                        # the boulevards, Andrassy ut and the quays keep ornamental ones
    kind = np.where(old, K.NUMBER["mast_tram_arm"], kind)
    height = np.array([float(re.search(r"mast[^0-9]*([0-9.]+)", d).group(1)) if n.startswith("mast_") else 1.0 for n, (_, _, d) in K.KINDS.items()])
    c.add(kind, m["e"], m["n"], (90 - np.degrees(m["direction"])) % 360, 0, tall / height[kind], on_bridge)


def taken():
    """Areas in which the models of the landmarks bring their own floor or their own statues."""
    cut, box = P.landmark_ground("cut"), []
    for x in (json.loads(f.read_text()) for f in sorted((common.DATA / "landmarks").glob("*.json"))):
        p, (x0, _, z0), (x1, _, z1) = x["place"], x["min"], x["max"]
        if np.hypot(x1 - x0, z1 - z0) < 250:
            a = np.radians(p["yaw"])                                # turn about y: x' = x cos + z sin, z' = -x sin + z cos
            box.append(shapely.Polygon([(p["x"] + u * np.cos(a) + w * np.sin(a), -(p["z"] - u * np.sin(a) + w * np.cos(a))) for u, w in ((x0, z0), (x1, z0), (x1, z1), (x0, z1))]))
    return cut, box


def under_masts(c):
    """Parked cars in which a mast of the rails or the trolleybuses stands: the two come from different sources."""
    kinds = list(K.KINDS)
    cars = np.flatnonzero(np.isin(c[:, 3], [i for i, k in enumerate(kinds) if K.KINDS[k][0] == "cars"]))
    posts = c[np.isin(c[:, 3], [i for i, k in enumerate(kinds) if k.startswith("mast_")]), :2]
    out = np.zeros(len(c), bool)
    if len(cars) and len(posts):
        for i, near in zip(cars, cKDTree(posts).query_ball_point(c[cars, :2], 3.0)):
            v, a = posts[near] - c[i, :2], np.radians(c[i, 2])
            out[i] = ((np.abs(v @ [np.sin(a), np.cos(a)]) < 2.5) & (np.abs(v @ [np.cos(a), -np.sin(a)]) < 1.05)).any()
    return out


def task_places():
    """(e, n) of every start, gate and blot of the tasks.  They were chosen on the map, which knows no parked cars."""
    tasks = json.loads((common.DATA / "game" / "missions.json").read_text(encoding="utf8"))
    marks = [m for t in tasks for m in [t["start"], *(p for s in t["steps"] for p in [*s.get("gates", []), *s.get("spots", [])])]]
    return np.array([(x, -z) for x, _, z, *_ in marks])


def under_roofs(c):
    """Shelters below a roof that the map has drawn as well: the hall of a bus station, the long roof of a tram stop.  That roof is the shelter."""
    gone = replaced()
    roofs = [b["poly"] for b in P.load("buildings.pkl") if b["zone"] == "core" and b["min_h"] >= roof_posts.LOW and b["id"] not in gone and b["id"].split("/")[0] not in gone]
    shelter = np.flatnonzero(np.isin(c[:, 3], [K.NUMBER["shelter"], K.NUMBER["shelter_long"]]))
    out = np.zeros(len(c), bool)
    out[shelter[shapely.STRtree(roofs).query(shapely.points(c[shelter, 0], c[shelter, 1]), predicate="intersects")[0]]] = True
    return out


def on_lawn(s, c):
    """Cars that the map parks on the pavement where our ground has a lawn behind a kerb (Clark Ádám tér).  One with two wheels on the verge stays: so they park in the suburbs."""
    k = s.ground(c[:, 0], c[:, 1])
    green = np.zeros(len(c), bool)
    green[k >= 0] = np.isin(s.cls[k[k >= 0]], LAWN)
    return green & (c[:, 7] == 1)


def on_steep(s, c):
    """Benches, tables and bins on a bank on which nobody can sit: a wall is missing on the map there, and they hung in the air, people and all (below the Habsburg gate)"""
    seat = np.flatnonzero(np.any([np.char.startswith(list(K.KINDS), k) for k in SEATS], 0)[c[:, 3].astype(int)] & (c[:, 6] == 0))
    out = np.zeros(len(c), bool)
    out[seat] = (np.abs(s.tilt(c[seat, 0], c[seat, 1], c[seat, 2], ROUND_SEAT)) > TOO_STEEP).any(0)
    return out


def altitude(s, c):
    """Altitudes of the feet of copies in the region of s, on bridges those of the deck."""
    h, on = s.height(c[:, 0], c[:, 1]), np.flatnonzero(c[:, 6] > 0)
    if len(on):
        z = s.on_deck(c[on, 0], c[on, 1])
        h[on] = np.where(np.isfinite(z), z, h[on])
    return h


def main():
    todo = P.regions()
    if len(sys.argv) > 1:
        k, n = map(int, sys.argv[1].split("/"))
        todo = todo[k::n]
    objects = P.load("objects.pkl")
    c, neat = transit_room.clear(collect(objects)), Tidy(objects)  # nothing stands where a tram or a bus drives
    cut, box = taken()
    pts = shapely.points(c[:, 0], c[:, 1])
    drop = np.zeros(len(c), bool)
    if cut:
        drop[shapely.STRtree(cut).query(pts, predicate="intersects")[0]] = True
    if box:
        figures = np.isin(c[:, 3], [i for i, (f, _, _) in enumerate(K.KINDS.values()) if f == "figures"])
        inside = np.zeros(len(c), bool)
        inside[shapely.STRtree(box).query(pts, predicate="intersects")[0]] = True
        drop |= figures & inside
    print(f"{len(c)} copies, {drop.sum()} of them left to the models of the landmarks")
    c = c[~drop]
    lamp = np.isin(c[:, 3], [K.NUMBER[k] for (array, _), kinds in K.FROM.items() if array == "lamp" for k in kinds]) & (c[:, 6] > 0)
    double = np.zeros(len(c), bool)
    double[shapely.STRtree(bridge_lamps.lamps()[1]).query(shapely.points(c[:, 0], c[:, 1]), predicate="dwithin", distance=2.0)[0]] = True
    print(f"{(double & lamp).sum()} lamps left out on bridges whose models have their own")
    c = c[~(double & lamp)]
    twice = under_roofs(c)
    print(f"{twice.sum()} shelters left out below a roof of the map")
    c = c[~twice]
    crowded = under_masts(c)
    print(f"{crowded.sum()} parked cars left out because a mast stands there")
    c = c[~crowded]
    cars = np.flatnonzero(np.char.startswith(list(K.KINDS), "car_")[c[:, 3].astype(int)] & (c[:, 6] == 0))
    driven = cars[in_the_way(c[cars])]
    print(f"{len(driven)} of {len(cars)} parked cars left out because the cars of the game drive there")
    c = np.delete(c, driven, axis=0)
    cars = np.flatnonzero(np.char.startswith(list(K.KINDS), "car_")[c[:, 3].astype(int)])
    marked = cars[at_places(c[cars], task_places(), TASK_ROOM)]
    print(f"{len(marked)} of {len(cars)} parked cars left out because a task has a mark there")
    c = np.delete(c, marked, axis=0)
    rx, rn = P.region_of(c[:, 0], c[:, 1])
    out = P.part_dir("props")
    tall = np.array([json.loads((common.DATA / "props" / f"{k}.json").read_text())["max"][1] for k in K.KINDS])
    holds_wire = np.array([k.startswith("mast_") for k in K.KINDS])      # they stay in any case: their wires would hang in the air
    total, buried, tipped, lawn, hanging, solids, brought, kinds = 0, 0, 0, 0, 0, Solids(), Counter(), list(K.KINDS)
    for x, y in todo:
        near = (c[:, 0] > x * P.REGION - MARGIN) & (c[:, 0] < (x + 1) * P.REGION + MARGIN) & (c[:, 1] > y * P.REGION - MARGIN) & (c[:, 1] < (y + 1) * P.REGION + MARGIN)
        own = ((rx == x) & (rn == y))[near]
        pp, tiles, m = np.zeros((0, 8), np.uint16), [[0, 0]] * 16, c[:0]
        if own.any():
            s = Surface(x, y)
            q = c[near]
            there = solids.brought(q, altitude(s, q))
            brought.update(str(kinds[k]) for k in q[there & own, 3].astype(int))
            m = neat.region(q[~there], own[~there], s.ground)
            plate = np.flatnonzero(m[:, 3] == K.NUMBER["plaque"])
            if len(plate):
                m[plate, 0], m[plate, 1], over = beside_windows(m[plate, 0], m[plate, 1], m[plate, 2], (x, y))
                m = np.delete(m, plate[over[:, 1]], 0)                # a wall of glass has no room for a plate
        e, n, d = m[:, 0], m[:, 1], m[:, 2]
        if len(m):
            h = altitude(s, m)
            free = holds_wire[m[:, 3].astype(int)] | ~in_landmarks.inside(e, n, h, h + tall[m[:, 3].astype(int)] * m[:, 5])
            buried += (~free).sum()
            m, e, n, d, h = m[free], e[free], n[free], d[free], h[free]
            wheels = m[:, 7] > 0
            green, steep = on_lawn(s, m), on_steep(s, m)
            lawn, hanging = lawn + green.sum(), hanging + steep.sum()
            level = ~green & ~steep
            wheels &= level
            level[wheels] = (np.abs(s.tilt(e[wheels], n[wheels], d[wheels])) < np.array(TIPPED)[:, None]).all(0)
            tipped += (~level & ~green & ~steep).sum()
            m, e, n, d, h, wheels = m[level], e[level], n[level], d[level], h[level], wheels[level]
            pitch, roll = np.zeros(len(m)), np.zeros(len(m))
            if wheels.any():
                half = m[:, 7] == 2
                a, r = s.tilt(e[wheels], n[wheels], d[wheels])
                pitch[wheels], roll[wheels] = a, r
                h[half] = s.terrain.height(e[half], n[half]) + 0.06
                roll[half] += GROUND_CAR                           # its right side is higher: cars stand at the right-hand kerb
            with np.load(P.PACK / "sky" / f"r_{x}_{y}.npz") as f:
                sky = f["sky"].reshape(256, 256)
            i, j = np.clip(((e - x * P.REGION) / 4).astype(int), 0, 255), np.clip((((y + 1) * P.REGION - n) / 4).astype(int), 0, 255)
            tile = P.tile_of(e, n, x, y)
            # the nose looks to +z of the game: turning about x lowers it, turning about z lifts the side of +x, the driver's left
            byte = lambda v: np.clip(np.round(v * 2), -127, 127).astype(int) & 255
            pp = np.column_stack([P.to_i16(P.qx(e, x), "props").view(np.uint16), P.to_i16(P.qz(n, y), "props").view(np.uint16), P.to_u16(P.qy(h), "props"), m[:, 3].astype(int) | m[:, 8].astype(int) << 8,
                                  np.round(((180 - d) % 360) / 360 * 65536).astype(int) & 65535, byte(-pitch) | byte(-roll) << 8, m[:, 4].astype(int) | sky[j, i].astype(int) << 8, np.clip(np.round(m[:, 5] * 128), 1, 255).astype(int)]).astype(np.uint16)
            order = np.lexsort((pp[:, 0], m[:, 3], tile))
            pp, tile = pp[order], tile[order]
            tiles = [[int(np.searchsorted(tile, t)), int((tile == t).sum())] for t in range(16)]
        np.savez(out / f"r_{x}_{y}.npz", pp=pp, tiles=np.array(tiles, np.int32))
        total += len(pp)
        print(f"props {x},{y}: {len(pp)}", flush=True)
    print(f"{sum(brought.values())} things left out that a landmark brings itself or that stood in one: " + ", ".join(f"{n} {k}" for k, n in brought.most_common(20)))
    neat.report()
    print(f"props: {total} copies in {len(todo)} regions, {buried} more left out because they would stand inside a landmark, {tipped} cars because the ground is too steep to park, {lawn} because they stood on a lawn, {hanging} benches, tables and bins that hung on a wall")


if __name__ == "__main__":
    main()
