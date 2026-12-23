"""Checks docs/landmarks.json against values that come from somewhere else, and prints tables for docs/sources/landmarks.md.

  1  outline in OpenStreetMap against the published length or width
  2  height read off a photograph against a published height or the satellite laser
  3  the frame of every entry against the kit's own Site class; buildings to be replaced against the generated city
"""
import json
import statistics

from geometry import Frame, by_id, common
from sites import SITES

# key, field of "size" (x, y), published metres, source
LENGTHS = [("parliament", "x", 268, "Wikipedia"), ("st_stephens_basilica", "y", 87.4, "Wikipedia"), ("st_stephens_basilica", "x", 55, "Wikipedia"),
           ("citadella", "x", 220, "Wikipedia"), ("military_amphitheatre", "max", 131.8, "Wikipedia"), ("military_amphitheatre", "min", 108.4, "Wikipedia")]
# key, first words of the text in measured.txt, comparison value, where it comes from
HEIGHTS = [("parliament", "tip of the dome spire", 96, "Wikipedia"), ("keleti_station", "top of the corner blocks", 43, "Wikipedia"),
           ("great_market_hall", "top of the main gable", 28, "Wikipedia"), ("parisi_udvar", "main cornice", 29, "Wikipedia"),
           ("parisi_udvar", "tips of the two towers", 40, "Wikipedia"), ("nyugati_station", "tip of the glass gable", 25, "Wikipedia"),
           ("nyugati_station", "tip of the glass gable", "top", "laser"), ("palace_of_justice", "cornice of the wings", "middle", "laser"),
           ("bme_main", "eaves of the long wings", "middle", "laser"), ("bme_main", "ridge of the middle roof", "top", "laser"),
           ("national_archives", "eaves", "middle", "laser"), ("national_archives", "ridge of the main roof", "top", "laser"),
           ("batthyany_market", "tip of the gable", "high", "laser"), ("finance_ministry", "eaves of the wings", "middle", "laser")]
SAME = 0.3               # metres


def lengths(marks):
    for key, side, published, source in LENGTHS:
        s = marks[key]["size"]
        ours = {"x": s["x"], "y": s["y"], "max": max(s["x"], s["y"]), "min": min(s["x"], s["y"])}[side]
        yield key, "length or width of the outline", ours, published, source


def heights(marks):
    for key, words, other, source in HEIGHTS:
        ours, = [m["value"] for m in marks[key]["measured"] if m["what"].startswith(words)]
        yield key, words, ours, marks[key]["laser"][other] if isinstance(other, str) else other, source


def frames(marks):
    from kit.site import Site
    from build import City
    city, wrong, compared = City(), [], 0
    for key, e in marks.items():
        frame = Frame(key)
        known = [i for i in e["main"] if {"building", "building:part"} & set(by_id()[i]["tags"])]       # the kit knows only buildings
        compared += len(known)
        for i in known:
            theirs, ours = Site(e["e"], e["n"], e["front"]).outline(i).bounds, frame.box(by_id()[i]["geom"])
            if max(abs(a - b) for a, b in zip(theirs, ours)) > SAME:
                wrong.append((key, i, "outline in the kit", [round(v, 1) for v in theirs], "here", ours))
        missing = [i for i in e["replaces"] if i not in city.names]
        left = sorted(city.parents(frame.main) - set(e["replaces"]) - set(e["on_site"])) if e["size"]["area"] else []
        if (missing or left) and not SITES[key].get("keep"):
            wrong.append((key, "not in the city: %s, still standing on the footprint: %s" % (missing, left)))
    print("%d outlines compared with the kit, %d buildings to be replaced" % (compared, sum(len(e["replaces"]) for e in marks.values())))
    return wrong


def table(rows):
    off = []
    print("| Landmark | What | Ours, m | Other, m | Difference | Other source |\n|---|---|---|---|---|---|")
    for key, what, ours, other, source in rows:
        off.append(100 * (ours - other) / other)
        print("| %s | %s | %.1f | %.1f | %+.0f %% | %s |" % (key, what, ours, other, off[-1], source))
    print("\nmiddle of the absolute differences %.1f %%, largest %.1f %%\n" % (statistics.median(map(abs, off)), max(map(abs, off))))


if __name__ == "__main__":
    data = json.loads((common.REPO / "docs" / "landmarks.json").read_text())["landmarks"]
    table(lengths(data))
    table(heights(data))
    for w in frames(data):
        print("LOOK AT", *w)
