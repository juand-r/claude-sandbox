"""Places of respect: cemeteries, places of worship, memorials to people who were killed or fell.  No tasks, no enemy, no points there.

    python game/respect.py             -> BUILD/game/respect.json

Everything comes from OpenStreetMap.  Small plaques and statues of kings and poets are left out: they stand in the middle of living streets.
"""
import json
import re

import numpy as np
import shapely

import places as P
from common import core

AROUND_HOUSE = 3.0                                                 # metres around a church: its steps belong to it, the square does not
AROUND_NODE = 7.0                                                  # radius for a memorial that is only a point on the map
WORSHIP = {"church", "synagogue", "chapel", "mosque", "cathedral", "temple"}
FALLEN = re.compile(r"áldozat|mártír|vértanú|holokauszt|gettó|deportált|hősi|katonai? temető|hőseinek|elesett|megszállás|Gulág", re.I)
NOT = re.compile(r"plaque|stolperstein|bust|relief|bench")        # on the wall of a house or in the pavement
# Things that the map has as a point, but that are larger: (name, length, width, heading of the long side in degrees)
LONG = {"Cipők a Duna-parton": (56.0, 11.0, 171.0)}
AREAS = ["Hősök emlékköve", "Nemzeti Összetartozás Emlékhelye", "Az 1956-os magyar forradalom és szabadságharc emlékműve", "Gül Baba türbéje", "Raoul Wallenberg Emlékpark",
         "Holokauszt Emlékközpont", "Szovjet hősi emlékmű", "Covid áldozatok kövei"]
NAMELESS = {"worship": "House of worship", "cemetery": "Cemetery", "memorial": "Memorial"}


def rings(g):
    g = shapely.simplify(shapely.make_valid(g), 0.7)
    out = []
    for p in shapely.get_parts(g):
        if p.geom_type == "Polygon" and p.area > 5:
            out += [[[round(x, 1), round(-y, 1)] for x, y in r.coords[:-1]] for r in [p.exterior, *(h for h in p.interiors if shapely.Polygon(h).area > 200)]]
    return out


def collect():
    o, out = P.osm(), []
    for a in o["areas"].values():
        t, g = a["tags"], a["geom"]
        name = t.get("name:hu") or t.get("name")
        if t.get("landuse") == "cemetery" or t.get("amenity") == "grave_yard":
            if g.area > 400:
                out.append(("cemetery", name, g))
        elif t.get("amenity") == "place_of_worship" or t.get("building") in WORSHIP:
            out.append(("worship", name, g.buffer(AROUND_HOUSE)))
        elif name in AREAS or t.get("memorial") == "war_memorial":
            out.append(("memorial", name, g.buffer(4.0)))
    for a in o["nodes"].values():
        t = a["tags"]
        name, kind = t.get("name:hu") or t.get("name"), t.get("memorial", "")
        p = shapely.Point(a["xy"])
        if name in LONG:
            length, width, heading = LONG[name]
            d = np.array([np.sin(np.radians(heading)), np.cos(np.radians(heading))]) * length / 2
            line = shapely.LineString([(p.x - d[0], p.y - d[1]), (p.x + d[0], p.y + d[1])])
            out.append(("memorial", name, line.buffer(width / 2, cap_style="flat")))
        elif t.get("historic") in ("memorial", "monument") and not NOT.search(kind) and (kind == "war_memorial" or FALLEN.search(name or "")):
            out.append(("memorial", name, p.buffer(AROUND_NODE, quad_segs=3)))
    return out


def main():
    inside, rows, grave = core(), [], None
    shapely.prepare(inside)
    found = [x for x in collect() if inside.intersects(x[2])]
    grave = shapely.union_all([g for k, _, g in found if k == "cemetery"])
    for kind, name, g in found:
        if kind != "cemetery" and grave.contains(g.centroid):      # the cemetery around it speaks for it
            continue
        r = rings(g)
        if r:
            rows.append({"name": name or NAMELESS[kind], "kind": kind, "rings": r})
    P.HERE.joinpath("respect.json").write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")))
    count = {k: sum(r["kind"] == k for r in rows) for k in NAMELESS}
    print(count, P.HERE.joinpath("respect.json").stat().st_size // 1024, "kB")
    print([r["name"] for r in rows if r["kind"] == "memorial"])
    print(sum(r["name"] in NAMELESS.values() for r in rows), "without a name")


if __name__ == "__main__":
    main()
