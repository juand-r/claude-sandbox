"""Last step: puts everything together into docs/landmarks.json and docs/landmarks.md, and draws a contact sheet and a plan for every landmark.

  build.py              the two files (about 20 seconds)
  build.py pictures     also RAW/ref/landmarks/<key>/sheet.jpg and plan.png, where they are missing or older than the photographs
Everything that is written by hand is in catalog.py, sites.py, facts/, measured.txt, colours.txt and division.txt; this file only calculates.
"""
import collections
import json
import pickle
import sys
import urllib.parse
from pathlib import Path

import cv2
import numpy as np
import shapely

import facts
import levels
import look
import plan
import readable
from catalog import LANDMARKS
from geometry import Frame, by_id, common, metres
from sites import SITES

OUT = common.REPO / "docs"
LASER = common.BUILD / "landmarks" / "laser.json"
ARTICLES = common.BUILD / "landmarks" / "articles"
CITY = common.BUILD / "buildings.pkl"
SITES_FILE = Path(__file__).with_name("sites.py")
WATER = 96.5               # metres above sea level, usual level of the Danube in the city: z = 0 of the bridge models
INSIDE = 0.5               # share of a city building that must lie on the footprint of the landmark
HEIGHT_WORDS = ("height", "eaves", "ridge", "top", "tip", "tall", "tower", "cornice", "roof", "above", "storey", "crown")   # a dimension that is a height
CITY_SOURCE = {"osm_height": "height tag in OpenStreetMap", "icesat2": "satellite laser", "osm_levels": "guess from the number of storeys",
               "model": "guess"}


def parent(row):
    """OSM id of the building to which a part belongs."""
    return row["id"].split("/")[0]


class City:
    """The generated city buildings, to know which of them a model has to replace and how high the city step makes them."""

    def __init__(self):
        with open(CITY, "rb") as f:
            self.rows = pickle.load(f)
        self.polys = np.array([r["poly"] for r in self.rows], object)
        self.tree = shapely.STRtree(self.polys)
        self.size = collections.Counter()
        for r in self.rows:
            self.size[parent(r)] += r["poly"].area
        self.names = set(self.size)

    def on(self, area):
        near = self.tree.query(area, "intersects")
        share = shapely.area(shapely.intersection(self.polys[near], area)) / shapely.area(self.polys[near])
        return [self.rows[i] for i in near[share > INSIDE]]

    def parents(self, area):
        """Buildings of which more than half lies on the area."""
        found = collections.Counter()
        for r in self.on(area):
            found[parent(r)] += r["poly"].area
        return {i for i, a in found.items() if a > INSIDE * self.size[i]}


def shape(item):
    return "area" if item["geom"].area else "line" if item["geom"].length else "point"


def replaced(site, area, city):
    """Ids of the OSM buildings that disappear when the model stands, and ids that are only named because the footprint is a park.

    The packer compares with the part of the id before "/", so a building goes with all its parts."""
    if site.get("keep"):
        return [], []
    covered = shapely.union_all([area] + [by_id()[i]["geom"] for i in site.get("also", [])])
    ids = sorted(city.parents(covered) | {i for i in (*site["main"], *site.get("also", [])) if i in city.names})
    return ([], ids) if site.get("park") else (ids, [])


def size(frame):
    x0, y0, x1, y1 = frame.box(frame.main)
    return {"x": round(x1 - x0, 1), "y": round(y1 - y0, 1), "area": round(frame.main.area), "outline": [x0, y0, x1, y1]}


def parts(frame):
    out = []
    for p in frame.parts():
        t = p["tags"]
        out.append({"id": p["id"], "box": frame.box(p["geom"]), "height": metres(t.get("height")), "min_height": metres(t.get("min_height")),
                    "roof": t.get("roof:shape", ""), "roof_height": metres(t.get("roof:height"))})
    return out


def extras(frame):
    out = {}
    for name, i in frame.site.get("extra", {}).items():
        item = by_id()[i]
        x, y = frame.local(shapely.get_coordinates(item["geom"].centroid))[0]
        out[name] = {"id": i, "x": round(float(x), 1), "y": round(float(y), 1)}
        if shape(item) == "area":
            out[name]["box"] = frame.box(item["geom"])
    return out


def articles(key):
    """Addresses of the Wikipedia articles that were read; articles.py writes a heading "===== hu Title" for each."""
    heads = [line.split(" ", 2)[1:] for line in (ARTICLES / (key + ".txt")).read_text().splitlines() if line.startswith("===== ")]
    return ["https://%s.wikipedia.org/wiki/%s" % (lang, urllib.parse.quote(title.strip().replace(" ", "_"), safe="/(),'")) for lang, title in heads]


def photographs(key):
    listing = json.loads((look.REF / key / "photos.json").read_text())
    return [{"file": p["file"], "view": p["view"]} for p in listing]


def city_height(area, city):
    """What the general city step would make of the largest building there: a value to compare with, not a source."""
    rows = city.on(area) if area.area else []
    if not rows:
        return None
    big = max(rows, key=lambda r: r["poly"].area)
    return {"eaves": round(big["eave"], 1), "ridge": round(big["eave"] + big["roof_h"], 1), "from": CITY_SOURCE.get(big["h_src"], big["h_src"])}


def entry(key, place, text, measured, colours, laser, city, terrain):
    tier, hu, en, _ = LANDMARKS[key]
    frame = Frame(key)
    e, n = (round(float(v), 2) for v in frame.origin)
    lon, lat = common.to_lonlat(e, n)
    ids, inside = replaced(frame.site, frame.main, city)
    out = {"hu": hu, "en": en, "tier": tier, **place, "e": e, "n": n, "front": frame.front, "lon": round(float(lon), 6), "lat": round(float(lat), 6),
           "terrain": round(float(terrain.height(e, n)), 1), "levels": levels.heights(frame, terrain)}
    out["ground"] = WATER if key.endswith("bridge") else out["levels"]["front"]
    out |= {"replaces": ids, "on_site": inside, "main": frame.site["main"], "size": size(frame), "extras": extras(frame), "parts": parts(frame),
            **{f: text[f] for f in facts.TEXTS}, "must": text["must"], "dimensions": text["dimensions"], "measured": measured.get(key, []),
            "laser": laser.get(key), "city_model": city_height(frame.main, city), "materials": text["materials"], "colours": colours.get(key, []),
            "articles": articles(key), "photos": photographs(key), "drawing": (look.REF / key / "drawing.png").exists()}
    out["gaps"] = gaps(out)
    return out


def gaps(e):
    """What is not known, in words."""
    out = []
    if not e["measured"] and not e["laser"] and not any(w in d["what"].lower() for d in e["dimensions"] for w in HEIGHT_WORDS):
        out.append("no height is known")
    if not e["colours"]:
        out.append("no colour was sampled")
    if any(d["source"] == ["M"] for d in e["dimensions"]):
        out.append("some dimensions are from memory and not checked")
    return out


def write_json(data, path):
    """One line for each short field, one line for each item of a long list: small, and easy to read and to compare."""
    def text(v, pad):
        items = v if isinstance(v, list) else []
        if len(json.dumps(v, ensure_ascii=False)) > 150 and items:
            return "[\n" + ",\n".join(pad + " " + json.dumps(i, ensure_ascii=False) for i in items) + "\n" + pad + "]"
        return json.dumps(v, ensure_ascii=False)
    lines = ["{", ' "about": ' + json.dumps(data["about"], ensure_ascii=False) + ",", ' "sources": ' + json.dumps(data["sources"], ensure_ascii=False) + ",",
             ' "groups": ' + text(data["groups"], " ") + ",", ' "landmarks": {']
    blocks = ['  "%s": {\n%s\n  }' % (k, ",\n".join('   "%s": %s' % (f, text(v, "   ")) for f, v in e.items())) for k, e in data["landmarks"].items()]
    whole = "\n".join(lines) + "\n" + ",\n".join(blocks) + "\n }\n}\n"
    json.loads(whole)
    put(path, whole)


def put(path, whole):
    """The modellers read these files while we rebuild them, so the new file takes the place of the old one in one move."""
    part = path.with_suffix(".part")
    part.write_text(whole)
    part.replace(path)


def pictures(key):
    folder = look.REF / key
    newest = max(p.stat().st_mtime for p in folder.glob("[0-9][0-9].jpg"))
    for name, draw, needs in (("sheet.jpg", look.sheet, newest), ("plan.png", plan.draw, max(newest, SITES_FILE.stat().st_mtime))):
        path = folder / name
        if not path.exists() or path.stat().st_mtime < needs:
            cv2.imwrite(str(path), draw(key))


ABOUT = ("Reference for the landmark models, made by pipeline/landmarks_ref/build.py; do not edit. e, n, front go into Site(e, n, front) of the kit; "
         "x, y, box = [x0, y0, x1, y1] are metres in that frame (main facade towards -y). front: compass direction of the main facade. "
         "ground: altitude for export(..., ground=...): the level in front of the main facade, for bridges the water; read it from here when you export, "
         "because the terrain may still change. terrain: height of the terrain at the origin; levels: 4 m outside the outline on each side. "
         "replaces: buildings for export(replaces=...); on_site: buildings in the park of the landmark, replace them only if you model them. "
         "dimensions: from sources, see their codes; measured: read off a photograph; laser: heights above "
         "the level in front from the satellite, middle, 90th percentile and top of the points over the footprint, sea: the same above sea level; city_model: what the city step would build, only to compare. "
         "colours: middle colour of a small square in the named photograph, not corrected for the light. "
         "Photographs: RAW/ref/landmarks/<key>/ with photos.json (author, licence, address), sheet.jpg (all pictures), plan.png (outline, axes, streets).")


def main():
    text, division, measured, colours = facts.read_facts(), facts.read_division(), look.measured(), look.colours()
    place = {k: {"group": int(g["group"]), "work": w} for g in division for k, w in g["keys"].items()}
    if not set(LANDMARKS) == set(text) == set(place) == set(SITES):
        raise ValueError("the hand-written files do not name the same landmarks")
    laser, city, terrain = json.loads(LASER.read_text()), City(), levels.bare()
    order = [k for g in division for k in g["keys"]]
    entries = {k: entry(k, place[k], text[k], measured, colours, laser, city, terrain) for k in order}
    groups = [{"group": int(g["group"]), "title": g["title"], "work": sum(g["keys"].values()), "keys": list(g["keys"])} for g in division]
    data = {"about": ABOUT, "sources": facts.SOURCES, "groups": groups, "landmarks": entries}
    write_json(data, OUT / "landmarks.json")
    put(OUT / "landmarks.md", readable.document(data))
    print("%d landmarks, %d dimensions, %d heights from photographs, %d colours, %d pictures, %d with gaps" % (
        len(entries), sum(len(e["dimensions"]) for e in entries.values()), sum(len(e["measured"]) for e in entries.values()),
        sum(len(e["colours"]) for e in entries.values()), sum(len(e["photos"]) for e in entries.values()), sum(bool(e["gaps"]) for e in entries.values())))
    if sys.argv[1:] == ["pictures"]:
        for k in order:
            pictures(k)


if __name__ == "__main__":
    main()
