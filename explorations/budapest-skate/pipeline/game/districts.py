"""The thirteen districts: outlines, names, colours, and the view for the picture from above when a district is finished.

    python game/districts.py            -> BUILD/game/districts.json, prints a table and checks the outlines

The outlines are simplified together, so that neighbours still share their border: no point of the city lies in two districts or in none.
"""
import json

import numpy as np
import shapely
from shapely.ops import unary_union

import places as P
from common import CORE_DISTRICTS, core, districts

FINE = 10.0                                                        # simplification: triangles smaller than FINE x FINE metres are cut off

# Official or usual names: https://hu.wikipedia.org/wiki/Budapest_ker%C3%BCletei.  II and XIII have no name of their own.
# The colours come from the places: castle roofs, Danube, copper domes, Zsolnay tiles, the yellow of the Szechenyi bath ...
DISTRICTS = {
    "I": ("Budavár", "#b5523b"), "II": ("II. kerület", "#7fa650"), "III": ("Óbuda-Békásmegyer", "#d08a4e"), "V": ("Belváros-Lipótváros", "#3d6f9e"),
    "VI": ("Terézváros", "#d9a441"), "VII": ("Erzsébetváros", "#8a5a9c"), "VIII": ("Józsefváros", "#c2476a"), "IX": ("Ferencváros", "#3f8f5f"),
    "X": ("Kőbánya", "#a8784f"), "XI": ("Újbuda", "#3aa0a0"), "XII": ("Hegyvidék", "#4f7f4a"), "XIII": ("XIII. kerület", "#6fa8dc"), "XIV": ("Zugló", "#e0c05a"),
}


def outlines():
    """roman -> polygon, simplified, without gaps between neighbours."""
    raw = {name.split(".")[0]: g for name, g in districts() if name.split()[0] in CORE_DISTRICTS}
    island = core().difference(unary_union(list(raw.values())))    # Margaret Island belongs to no district: it counts with XIII
    raw["XIII"] = raw["XIII"].union(island.buffer(0.5)).difference(unary_union([g for k, g in raw.items() if k != "XIII"]))
    keys = list(raw)
    g = shapely.set_precision([shapely.make_valid(raw[k]) for k in keys], 0.01)
    if not shapely.coverage_is_valid(g):                           # borders that differ by centimetres: give the strip to the first
        done = None
        for i in np.argsort([-x.area for x in g]):
            g[i] = shapely.set_precision(g[i] if done is None else g[i].difference(done), 0.01)
            done = g[i] if done is None else done.union(g[i])
    s = shapely.coverage_simplify(g, FINE)
    parts = [max(shapely.get_parts(x), key=lambda p: p.area) if x.geom_type != "Polygon" else x for x in s]
    return dict(zip(keys, parts))


def main():
    out = outlines()
    order = list(DISTRICTS)
    total = sum(out[k].area for k in order)
    both = max(out[a].intersection(out[b]).area for a in order for b in order if a < b)
    lost = core().area - total
    print(f"{total / 1e6:.2f} km2 in all, {lost / 1e6:.3f} km2 lost by simplification, largest overlap {both:.1f} m2")
    rows = []
    for k in order:
        g = out[k]
        c = shapely.maximum_inscribed_circle(g, tolerance=20).coords[0]
        rows.append({"roman": k, "name": DISTRICTS[k][0], "color": DISTRICTS[k][1], "area": round(g.area / 1e6, 2), "center": [round(c[0]), round(-c[1])],
                     "rings": [[[round(x), round(-y)] for x, y in r.coords[:-1]] for r in [g.exterior, *g.interiors]]})
        print(k, DISTRICTS[k][0], rows[-1]["area"], "km2", [len(r) for r in rows[-1]["rings"]], rows[-1]["center"])
    P.HERE.joinpath("districts.json").write_text(json.dumps(rows, ensure_ascii=False))


if __name__ == "__main__":
    main()
