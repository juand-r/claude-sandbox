"""Reader for the hand-written files in facts/, measured.txt, colours.txt and division.txt.

facts/*.txt      one block per landmark, "@key" and then "field: value" lines:
  year, by, style, now, far, street, night, skate, build     one text each
  must: a | b | c                                            the details without which the building is not recognised
  dim: <metres> | <source codes> | <what>                    may repeat
  mat: <part> | <description>                                may repeat
measured.txt     heights read off a photograph, see Measure
colours.txt      key | part | picture | x % | y % | size %   (place and size of the square in the picture whose colour is taken)
division.txt     group | title | key work, key work ...
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEXTS = ("year", "by", "style", "now", "far", "street", "night", "skate", "build")
SOURCES = {"W": "Wikipedia or Wikidata", "O": "OpenStreetMap: measured on the outline, or a tag", "D": "bridge album of the Danube Commission, 2021",
           "N": "newspaper, magazine or trade journal", "L": "satellite laser (ICESat-2), measured by us",
           "E": "EUBUCCO, open data set of European building heights", "P": "estimated from a photograph", "M": "from memory, not checked"}


def lines(name):
    """Non-empty lines without comments."""
    for line in (HERE / name).read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            yield line.strip()


def cells(line):
    return [c.strip() for c in line.split("|")]


def numbers(text):
    return [float(x) for x in re.split(r"[,\s]+", text)]


def read_facts():
    out = {}
    for path in sorted((HERE / "facts").glob("*.txt")):
        for line in lines("facts/" + path.name):
            if line.startswith("@"):
                key = line[1:]
                if key in out:
                    raise ValueError("%s: second block for %s" % (path.name, key))
                block = out[key] = {"dimensions": [], "materials": [], "must": []}
                continue
            field, _, value = line.partition(":")
            value = value.strip()
            if field in TEXTS:
                if field in block:
                    raise ValueError("%s: %s twice in %s" % (path.name, field, key))
                block[field] = value
            elif field == "dim":
                metres, codes, what = cells(value)
                codes = codes.split(",")
                if set(codes) - set(SOURCES):
                    raise ValueError("%s: unknown source %s in %s" % (path.name, codes, key))
                block["dimensions"].append({"what": what, "value": (numbers(metres) if "," in metres else float(metres)), "source": codes})
            elif field == "mat":
                part, text = cells(value)
                block["materials"].append({"part": part, "text": text})
            elif field == "must":
                block["must"] = cells(value)
            else:
                raise ValueError("%s: unknown field in %s: %s" % (path.name, key, line))
    for key, block in out.items():
        lacking = [f for f in TEXTS + ("must", "materials") if not block.get(f)]
        if lacking:
            raise ValueError("%s has no %s" % (key, ", ".join(lacking)))
    return out


def read_division():
    """[{"group", "title", "keys": {key: work}}]"""
    out = []
    for line in lines("division.txt"):
        group, title, rest = cells(line)
        keys = {k: float(w) for k, w in (item.split() for item in rest.split(","))}
        out.append({"group": group, "title": title, "keys": keys})
    return out
