"""A street of invented houses, packed like the real city, to look at facades without the city.

    python test_street.py <folder> '<json list of houses>'          (called by tools/facade.mjs)

The street runs from west to east through the middle of region 0,0 (e 512, n 512), 16 m wide between the houses.  Houses are listed from west to east, first the
north side (it looks south, into the sun), then after {"side": "south"} the other one.  A house: {"style": "eclectic", "width": 18, "levels": 4, "year": 1890,
"look": {...}}; everything may be left out.  look: fields of facade_table.FIELDS by name, pieces by their name, colours as "#rrggbb".
"""
import json
import os
import pickle
import subprocess
import sys
from pathlib import Path

import numpy as np
import shapely

OUT = Path(sys.argv[1]).resolve()
BUILD, DATA = OUT / "build", OUT / "data"
os.environ["BUDAPEST_BUILD"], os.environ["BUDAPEST_REGIONS"] = str(BUILD), "0,0"
import common  # noqa: E402
common.DATA = DATA
import pack_ground  # noqa: E402
# this street only borrows the place of region 0,0: no pontoons, edges of quays and stairs into the river of the real map.  Before the others are loaded, because they take load_part over by name
pack_ground.load_part, pack_ground.by_the_river = pack_ground._part, lambda at: np.zeros(len(at), bool)
import pack  # noqa: E402
import pack_buildings  # noqa: E402
import facade_table  # noqa: E402
import objects_places  # noqa: E402
import pack_pieces  # noqa: E402
import pack_shops  # noqa: E402
import pack_sky  # noqa: E402
from facade_designs import COLOURED, RULED  # noqa: E402
from modules import base  # noqa: E402

CE, CN, HALF, DEPTH = 512.0, 512.0, 8.0, 13.0
HEIGHTS = {"eclectic": (4.6, 4.0), "secession": (4.5, 3.8), "baroque": (3.6, 3.3), "palace": (5.5, 5.0), "villa": (3.6, 3.5), "house": (3.0, 2.8), "church": (6, 6)}


def house(k, side, e, h):
    style, levels, w = h.get("style", "eclectic"), int(h.get("levels", 4)), float(h.get("width", 18))
    g, f = HEIGHTS.get(style, (3.2, 2.9))
    eave = h.get("eave") or g + f * (levels - 1) + 0.6
    flat = style in ("modern30", "slab60", "panel", "new_res", "new_office", "industrial_shed", "box")
    roof = 0.0 if flat else 4.0
    s = 1 if side == "north" else -1
    front, back = CN + s * HALF, CN + s * (HALF + DEPTH)
    b = {"id": h.get("id", f"t{k}"), "poly": shapely.box(e, min(front, back), e + w, max(front, back)), "zone": "core", "eave": eave, "min_h": 0, "h_src": "test", "levels": levels,
         "roof": "flat" if flat else "gabled", "roof_h": roof, "roof_mat": "bitumen" if flat else "tile_red", "style": style, "year": h.get("year"), "color": h.get("color"),
         "roof_color": None, "use": h.get("use", "apartments"), "name": None, "street": "Test utca", "number": str(k), "landmark": None, "look": h.get("look", {}), "quarter": h.get("quarter")}
    a, z = (e, e + w) if s > 0 else (e + w, e)                      # so that the street lies on the right of p0 -> p1
    walls = [(a, front, z, front, 0, eave, 0), (z, back, a, back, 0, eave, 1), (z, front, z, back, 0, eave, 2), (a, back, a, front, 0, eave, 2)]
    mid, o = (front + back) / 2, 0.4 * s
    if flat:
        v = [(e, front, eave), (e + w, front, eave), (e + w, back, eave), (e, back, eave)]
        faces, kind = [(0, 1, 2), (0, 2, 3)], [2, 2]
    else:
        v = [(e, front - o, eave - 0.1), (e + w, front - o, eave - 0.1), (e, mid, eave + roof), (e + w, mid, eave + roof), (e, back + o, eave - 0.1), (e + w, back + o, eave - 0.1)]
        faces, kind = [(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4), (0, 2, 4), (1, 5, 3)], [0, 0, 0, 0, 1, 1]
    if s < 0:
        faces = [f_[::-1] for f_ in faces]
    return b, walls, {"v": np.array(v, np.float32), "f": np.array(faces, np.uint16), "kind": np.array(kind, np.uint8)}, w


def main():
    houses = json.loads(sys.argv[2])
    side, rows = "north", {"north": [], "south": []}
    for h in houses:
        if "side" in h:
            side = h["side"]
        else:
            rows[side].append(h)
    if not rows["south"]:
        rows["south"] = [{"style": "eclectic", "width": 20, "id": f"o{i}"} for i in range(5)]
    buildings, walls, roofs, k = [], {}, {}, 0
    for side, hs in rows.items():
        e = CE - sum(float(h.get("width", 18)) for h in hs) / 2
        for h in hs:
            b, wl, rf, w = house(k, side, e, h)
            buildings.append(b); walls[b["id"]] = wl; roofs[b["id"]] = rf
            e += w; k += 1
    BUILD.mkdir(parents=True, exist_ok=True)
    for f in (common.SHARED / "bin", *common.SHARED.glob("*_cache")):          # compiled helpers, and what the map says of the river, the shelters of stops ...; the ground of the street is its own
        if f.name != "ground_cache" and not (BUILD / f.name).exists():
            (BUILD / f.name).symlink_to(f)
    built = shapely.union_all([b["poly"] for b in buildings])
    road, street = shapely.box(0, CN - 4.5, 1024, CN + 4.5), shapely.box(0, CN - HALF, 1024, CN + HALF)
    poly = {"road": [road], "sidewalk": list(shapely.get_parts(street - road)), "yard": list(shapely.get_parts(shapely.box(0, 0, 1024, 1024) - street - built))}
    attr = {"road": [("asphalt", 0.0)], "sidewalk": [("asphalt", 0.12)] * len(poly["sidewalk"]), "yard": [("unknown", 0.12)] * len(poly["yard"])}
    kerb = [{"line": np.array([[0.0, CN + s * 4.5], [1024.0, CN + s * 4.5]]), "h": np.array([0.12, 0.12]), "kind": "kerb"} for s in (-1, 1)]
    (BUILD / "ground_cache/part").mkdir(parents=True, exist_ok=True)
    for name, v in (("buildings", buildings), ("walls", walls), ("roofs", roofs), ("ground_cache/part/0_0", {"poly": poly, "attr": attr, "kerb": kerb})):
        with open(BUILD / f"{name}.pkl", "wb") as f:
            pickle.dump(v, f)
    np.savez(BUILD / "terrain.npz", h=np.full((1420, 1550), 105.0, np.float32), water=np.full((1420, 1550), np.nan, np.float32))
    argv, sys.argv = sys.argv, ["pack"]
    (BUILD / "pack").mkdir(exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    if not (DATA / "tex").exists():
        (DATA / "tex").symlink_to(common.REPO / "web/data/tex")
    with open(BUILD / "pack/pillars.pkl", "wb") as f:              # and no pillars under them
        pickle.dump(np.zeros((0, 7)), f)
    with open(BUILD / "pack/roof_posts.pkl", "wb") as f:           # no roofs without walls
        pickle.dump({}, f)
    with open(BUILD / "pack/decks.pkl", "wb") as f:                # no bridges
        pickle.dump([], f)
    with open(BUILD / "objects.pkl", "wb") as f:                   # the map knows no shops and doors here: all shop fronts are invented ones
        pickle.dump({"shop": np.zeros(0, objects_places.SHOP), "door": np.zeros(0, objects_places.DOOR), "meta": {"codes": {"shop": {"kind": dict(enumerate(objects_places.KINDS))}}}}, f)
    for m in (pack_sky, pack_ground, pack_buildings):
        m.main()
    # its own library with the pieces that stand in this street, so that several people can work at the same time
    packed = np.load(BUILD / "pack/buildings/r_0_0.npz")
    used = set(packed["bt"][:, [facade_table.FIELDS[p][0] for p in facade_table.PIECES]].reshape(-1).tolist())
    at = 0
    for _, axes, storeys, flags in packed["dw"]:                   # a house with the id of a designed one brings its own pieces (web/src/world/facade/designed.js)
        n = (axes & 255) * storeys
        used |= set(packed["dc"][at:at + n].tolist()) if not flags & RULED else set()
        at += n * (2 if flags & COLOURED else 1)
    made = {m.name: m for m in base.load()}
    names = {n for n, k in pack_pieces.layers().items() if k in used}
    if names - set(made):
        print("not made yet, drawn as a plain wall: " + ", ".join(sorted(names - set(made))))
    for n in sorted(names & set(made)):
        base.bake(made[n])
    pack_pieces.main(DATA / "pieces", names & set(made))
    pack_shops.main()                                              # needs the sizes of the pieces
    sys.argv = ["pack", "all", str(DATA / "city")]
    pack.main()
    sys.argv = argv


if __name__ == "__main__":
    main()
