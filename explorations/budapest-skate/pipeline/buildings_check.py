"""Checks BUILD/buildings.pkl against docs/CONTRACT.md.  python buildings_check.py

Ends with an error if a rule of the contract is broken."""
import collections
import pickle
import re
import sys

import numpy as np
import shapely
from shapely import STRtree

import buildings_height
import common

ROOFS = set("flat gabled hipped half-hipped mansard pyramidal skillion dome onion saw round".split())
MATERIALS = set("tile_red tile_brown tile_grey slate metal_green metal_grey metal_red bitumen gravel concrete glass grass".split())
STYLES = set("eclectic secession baroque modern30 socreal slab60 panel new_res new_office villa house industrial_brick industrial_shed shed church palace box glasshouse".split())
USES = set("apartments house office retail public church industrial garage hotel transport sport other".split())
HEX = re.compile(r"^#[0-9a-f]{6}$")
OVERLAP = 0.3            # m, two buildings may not overlap by more than this
LINE = 0.05              # m, no corner closer to the line of its neighbours


def corners_on_line(poly):
    """Smallest distance of a corner from the line through the corners beside it."""
    best = np.inf
    for ring in (poly.exterior, *poly.interiors):
        p = np.asarray(ring.coords)[:-1]
        a, c = np.roll(p, 1, 0), np.roll(p, -1, 0)
        d = c - a
        best = min(best, (np.abs(d[:, 0] * (p - a)[:, 1] - d[:, 1] * (p - a)[:, 0]) / np.maximum(np.hypot(*d.T), 1e-9)).min())
    return best


def main():
    with open(common.BUILD / "buildings.pkl", "rb") as f:
        b = pickle.load(f)
    bad = 0

    def rule(name, broken, detail=lambda x: x["id"]):
        nonlocal bad
        broken = list(broken)
        print(f"{'ok  ' if not broken else 'FAIL'} {name}" + (f": {len(broken)}, e.g. {[detail(x) for x in broken[:4]]}" if broken else ""))
        bad += bool(broken)

    text = lambda v: v is None or isinstance(v, str) and v
    rule("ids are unique", [i for i, c in collections.Counter(x["id"] for x in b).items() if c > 1], str)
    rule("polygons are valid", (x for x in b if x["poly"].geom_type != "Polygon" or not x["poly"].is_valid))
    rule("outer rings run counter-clockwise, holes clockwise", (x for x in b if not x["poly"].exterior.is_ccw or any(r.is_ccw for r in x["poly"].interiors)))
    rule("no corner within 5 cm of the line of its neighbours", (x for x in b if corners_on_line(x["poly"]) < LINE - 0.011), lambda x: (x["id"], round(corners_on_line(x["poly"]), 3)))
    core = common.packed()
    shapely.prepare(core)
    rule("zone is right", (x for x in b if x["zone"] != ("core" if core.contains(x["poly"].centroid) else "outer")))
    rule("values are allowed", (x for x in b if x["roof"] not in ROOFS or x["roof_mat"] not in MATERIALS or x["style"] not in STYLES or x["use"] not in USES))
    rule("colours are #rrggbb or None", (x for x in b if any(x[k] is not None and not HEX.match(x[k]) for k in ("color", "roof_color"))))
    rule("texts are strings or None", (x for x in b if not all(text(x[k]) for k in ("name", "street", "number", "landmark", "mast", "h_src"))))
    rule("numbers are plain numbers", (x for x in b if not all(type(x[k]) is float and np.isfinite(x[k]) for k in ("eave", "min_h", "roof_h")) or type(x["levels"]) is not int))
    rule("levels are at least 1", (x for x in b if x["levels"] < 1))
    rule("years are sensible", (x for x in b if x["year"] is not None and not (type(x["year"]) is int and 1000 <= x["year"] <= 2030)), lambda x: (x["id"], x["year"]))
    rule("eave is above the bottom", (x for x in b if x["eave"] - x["min_h"] < 0.2 or x["eave"] < buildings_height.LOWEST))
    rule("flat roofs have no height, others have", (x for x in b if (x["roof"] == "flat") != (x["roof_h"] == 0)), lambda x: (x["id"], x["roof"], x["roof_h"]))
    rule("only masts are higher than 130 m", (x for x in b if x["eave"] + x["roof_h"] > 130 and not x["mast"]), lambda x: (x["id"], x["eave"], x["roof_h"]))
    per = [(x["eave"] / x["levels"], x) for x in b if x["zone"] == "core" and x["levels"] > 1 and not x["min_h"]]
    rule("storeys of at least 2.2 m, and at most 7.5 m where the height is not from OSM", (x for h, x in per if h < 2.2 or h > 7.5 and x["h_src"] != "osm_height" and x["style"] != "church"),
         lambda x: (x["id"], x["eave"], x["levels"], x["h_src"], x["style"]))
    p = np.array([x["poly"] for x in b], dtype=object)
    i, j = STRtree(p).query(p, predicate="overlaps")
    k = i < j
    i, j = i[k], j[k]
    thick = ~shapely.is_empty(shapely.buffer(shapely.intersection(p[i], p[j]), -OVERLAP / 2))
    rule("buildings do not overlap", [(b[x]["id"], b[y]["id"]) for x, y in zip(i[thick], j[thick])], str)

    print(f"{len(b)} buildings, {sum(x['zone'] == 'core' for x in b)} in the core, {len({x['landmark'] for x in b}) - 1} landmarks")
    if bad:
        sys.exit(f"{bad} rules broken")


if __name__ == "__main__":
    main()
