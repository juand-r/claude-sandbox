"""Pictures of the map with a task drawn on it, to see at a glance whether a route makes sense.

    look.draw(path, centre (e, n), metres, lines=[(points, colour, width)], dots=[(e, n, radius, colour, text)])
"""
import json
from functools import lru_cache

import numpy as np
import shapely
from PIL import Image, ImageDraw, ImageFont
from shapely.strtree import STRtree

import places as P


ROAD = {"primary": 14, "secondary": 12, "tertiary": 10, "residential": 7, "living_street": 6, "service": 4, "pedestrian": 6, "footway": 2, "path": 2, "cycleway": 2.5, "steps": 3, "track": 3, "unclassified": 7}


@lru_cache(maxsize=1)
def layers():
    """Trees over the areas and the ways, so that one picture takes a second."""
    a = [x for x in P.osm()["areas"].values()]
    w = [x for x in P.osm()["ways"].values() if len(x["xy"]) > 1]
    return a, STRtree([x["geom"] for x in a]), w, STRtree([shapely.LineString(x["xy"]) for x in w])


def font(size):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)


def draw(path, centre, metres, lines=(), dots=(), px=900, names=True):
    s = px / metres
    e0, n1 = centre[0] - metres / 2, centre[1] + metres / 2
    box = shapely.box(e0, n1 - metres, e0 + metres, n1)
    im = Image.new("RGB", (px, px), "#f4f1ea")
    d = ImageDraw.Draw(im, "RGBA")
    T = lambda pts: [((x - e0) * s, (n1 - y) * s) for x, y in np.asarray(pts)[:, :2]]

    def poly(g, fill, line=None):
        for p in shapely.get_parts(g):
            if p.geom_type == "Polygon":
                d.polygon(T(p.exterior.coords), fill=fill, outline=line)
                for h in p.interiors:
                    d.polygon(T(h.coords), fill="#f4f1ea")

    areas, atree, ways, wtree = layers()
    for i in sorted(atree.query(box), key=lambda i: -areas[i]["geom"].area):
        t, g = areas[i]["tags"], areas[i]["geom"]
        if t.get("natural") == "water" or t.get("waterway"):
            poly(g, "#a9cde6")
        elif t.get("leisure") in ("park", "garden", "playground") or t.get("landuse") in ("grass", "forest", "cemetery") or t.get("natural") in ("wood", "scrub"):
            poly(g, "#cfe3bd" if t.get("landuse") != "cemetery" else "#b9c9b0")
        elif t.get("highway") or t.get("place") == "square":
            poly(g, "#e6dccb")
    polys, _, tree, b = P.houses()
    for i in tree.query(box):
        poly(polys[i], "#b9b2a8", "#8f877b")
    for r in json.loads((P.HERE / "respect.json").read_text()):
        for ring in r["rings"][:1]:
            q = np.array(ring) * [1, -1]
            if shapely.Polygon(q).intersects(box):
                d.polygon(T(q), fill=(210, 40, 40, 70), outline=(180, 20, 20, 255))
    f = font(11)
    here = [ways[i] for i in sorted(wtree.query(box))]
    for w in here:
        t, xy = w["tags"], w["xy"]
        if t.get("highway") in ROAD:
            tunnel = t.get("tunnel") not in (None, "no")
            d.line(T(xy), fill="#d9a0a0" if t["highway"] == "steps" else "#dddddd" if tunnel else "#ffffff", width=max(1, round(ROAD[t["highway"]] * s)))
            if t["highway"] in ("footway", "path", "steps", "pedestrian"):
                d.line(T(xy), fill="#c05050" if t["highway"] == "steps" else "#a09a8c", width=1)
        elif t.get("railway") in ("tram", "rail", "light_rail", "narrow_gauge", "funicular", "subway"):
            d.line(T(xy), fill="#6a5acd" if t.get("tunnel") != "yes" else "#c9c3ee", width=1)
        elif t.get("barrier"):
            d.line(T(xy), fill="#d08020", width=1)
    for pts, colour, width in lines:
        d.line(T(pts), fill=colour, width=width)
    if names:
        seen = set()
        for w in here:
            t, xy = w["tags"], w["xy"]
            if t.get("highway") and t.get("name") and t["name"] not in seen:
                m = xy[len(xy) // 2]
                if box.contains(shapely.Point(m)):
                    seen.add(t["name"])
                    d.text(T([m])[0], t["name"], fill="#333333", font=f)
    for e, n, r, colour, text in dots:
        (x, y), = T([(e, n)])
        q = max(3, r * s)
        d.ellipse([x - q, y - q, x + q, y + q], outline=colour, width=2)
        if text:
            d.text((x + q + 2, y - 7), str(text), fill=colour, font=font(13))
    d.line([(10, px - 14), (10 + 100 * s, px - 14)], fill="black", width=3)
    d.text((14, px - 32), "100 m", fill="black", font=f)
    im.save(path)
