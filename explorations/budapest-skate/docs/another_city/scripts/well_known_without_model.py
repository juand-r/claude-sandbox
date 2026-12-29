"""Large buildings with a name that have no model of their own yet, the nearest to a point first: the list from which the next models are chosen.

    cd <game>/pipeline; <venv>/bin/python ../docs/another_city/scripts/well_known_without_model.py <east> <north> <radius in metres> [words of the language, with | between them]
    example:  ... 1050 10 3300 "templom|színház|palota|múzeum|egyetem|áruház|szálló|hotel|fürdő"

East and north are metres from the origin of the map.  Without words every building with a name is listed.  Needs BUILD/buildings.pkl (buildings.py assemble).
"""
import math
import re
import sys

sys.path.insert(0, ".")
import packlib as P

if len(sys.argv) < 4:
    sys.exit(__doc__)
e, n, radius = map(float, sys.argv[1:4])
words = re.compile(sys.argv[4], re.I) if len(sys.argv) > 4 else None
found = []
for b in P.load("buildings.pkl"):
    if b["zone"] != "core" or b["landmark"] or not b["name"] or b["poly"].area < 180 or (words and not words.search(b["name"])):
        continue
    c = b["poly"].centroid
    d = math.hypot(c.x - e, c.y - n)
    if d < radius:
        found.append((d, b))
found.sort(key=lambda x: x[0])
print(len(found), "buildings; metres from the point, name, style, storeys, square metres, address, id of the map")
for d, b in found:
    print(f"{d:5.0f}  {b['name'][:60]}  [{b['style']}, {b['levels']}, {b['poly'].area:.0f} m2]  {b['street']} {b['number']}  {b['id']}")
