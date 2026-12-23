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
# The colours come from the places: castle roofs, the hill of roses, Roman clay, the Danube, the gold of the Opera, the green of Ferencváros, forest, the bath in the park ...
DISTRICTS = {
    "I": ("Budavár", "#b0402c"), "II": ("II. kerület", "#dd8fa6"), "III": ("Óbuda-Békásmegyer", "#c97b45"), "V": ("Belváros-Lipótváros", "#3d6f9e"),
    "VI": ("Terézváros", "#d39a2b"), "VII": ("Erzsébetváros", "#7b589c"), "VIII": ("Józsefváros", "#97304f"), "IX": ("Ferencváros", "#3f8f5f"),
    "X": ("Kőbánya", "#8c6a4a"), "XI": ("Újbuda", "#2f9c9c"), "XII": ("Hegyvidék", "#66803a"), "XIII": ("XIII. kerület", "#6fa8dc"), "XIV": ("Zugló", "#eadb5c"),
}
# The picture from above when a district is finished: the point looked at and the place of the camera, (e, n, metres above the ground there).
VIEWS = {
    "I": ((-440, 430, 14), (-150, 640, 95)),                       # Matthias Church and Fisherman's Bastion from the river
    "II": ((-420, 2200, 25), (330, 1760, 75)),                     # the hill of roses over Margaret Bridge
    "III": ((370, 4850, 5), (215, 4690, 65)),                      # Fő tér of Óbuda
    "V": ((420, 1020, 28), (-20, 985, 52)),                        # Parliament from the water
    "VI": ((1372, 527, 16), (1480, 392, 74)),                      # Opera and Andrássy út
    "VII": ((1540, -215, 20), (1432, -335, 74)),                   # Dohány utca synagogue, its two towers
    "VIII": ((1695, -748, 12), (1500, -790, 62)),                  # National Museum, the portico
    "IX": ((1378, -1222, 14), (1228, -1085, 66)),                  # the great market hall and its roof
    "X": ((6915, -1193, 34), (6790, -1400, 84)),                   # St. Ladislaus church of Kőbánya
    "XI": ((880, -1520, 18), (1190, -1610, 80)),                   # Gellért bath and hill
    "XII": ((-6093, 2262, 16), (-5950, 2100, 62)),                 # the lookout on János-hegy
    "XIII": ((746, 3595, 28), (560, 3430, 62)),                    # the water tower on Margaret Island
    "XIV": ((3175, 1945, 14), (3040, 2065, 60)),                   # Vajdahunyad castle over the lake
}
BLOCKED = 4.0                                                      # metres that the line of sight must stay above every roof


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


def view(roman):
    """{look, from} in world coordinates; an error when a house stands in the way."""
    place = lambda e, n, up: [round(e, 1), round(float(P.height(e, n)) + up, 1), round(-n, 1)]
    look, eye = (place(*p) for p in VIEWS[roman])
    for t in np.linspace(0, 0.75, 40):                             # the last quarter belongs to the thing itself
        x, y, z = (a + (b - a) * t for a, b in zip(eye, look))
        roof = P.in_house(x, -z)
        if roof and P.height(x, -z) + roof > y - BLOCKED:
            raise ValueError(f"view of {roman}: a house of {roof:.0f} m stands in the way at {t:.0%}, ({x:.0f}, {-z:.0f})")
    return {"from": eye, "look": look}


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
