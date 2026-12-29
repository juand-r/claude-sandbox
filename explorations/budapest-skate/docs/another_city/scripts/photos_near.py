"""Free photographs whose camera stood near a place, the newest first; reads the table that commons_table.py wrote.

    python3 photos_near.py <table.tsv> <lat>,<lon> [metres=60] [since=2016] [into_game=yes] [words=igreja,church]

Each line: date, metres from the place, direction in which the camera looked and the direction from the camera to the place (when both are close, the place is probably in the picture), licence, title.
into_game=yes lists only CC0, public domain and CC BY: the licences from which something may go into the game.
"""
import csv
import math
import re
import sys

if len(sys.argv) < 3:
    sys.exit(__doc__)
table, place = sys.argv[1:3]
o = dict(a.split("=", 1) for a in sys.argv[3:])
lat, lon = map(float, place.split(","))
metres, since, words = float(o.pop("metres", 60)), o.pop("since", "0000"), [w.lower() for w in o.pop("words", "").split(",") if w]
free = o.pop("into_game", "no") == "yes"
assert not o, ("unknown words", list(o))
found = []
with open(table, encoding="utf8") as f:
    for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
        n, e = (lat - float(r["lat"])) * 111195, (lon - float(r["lon"])) * 111195 * math.cos(math.radians(lat))
        d = math.hypot(e, n)
        if d > metres or r["date"] < since or (words and not any(w in r["title"].lower() for w in words)):
            continue
        if free and not any(re.fullmatch(r"CC0|public domain.*|CC BY \d\.\d", x) for x in r["licence"].split(" or ")):
            continue
        found.append((r["date"] or "no date", f"{d:4.0f} m", f"looks {r['looks'] or '?':>3}, place at {math.degrees(math.atan2(e, n)) % 360:3.0f}", r["licence"] or "read the page", r["title"]))
found.sort(reverse=True)
for x in found:
    print(*x, sep=" | ")
print(len(found), "photographs")
