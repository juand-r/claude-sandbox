"""Everything on the map whose name matches: kind, id, place in the coordinates of the game, tags.

    cd <game>/pipeline; <venv>/bin/python ../docs/another_city/scripts/find_in_map.py "dohány|zsinag"          (about a minute for an extract of 100 MB)
"""
import re
import sys

import osmium

sys.path.insert(0, ".")
import common

if len(sys.argv) != 2:
    sys.exit(__doc__)
pattern = re.compile(sys.argv[1], re.I)
for o in osmium.FileProcessor(str(common.OSM)).with_locations().with_filter(osmium.filter.KeyFilter("name")):
    if not pattern.search(o.tags.get("name", "")):
        continue
    places = [o.location] if o.is_node() else [q.location for q in o.nodes if q.location.valid()] if o.is_way() else []
    at = ""
    if places:
        en = [common.to_local(p.lon, p.lat) for p in places]
        at = f"x {sum(p[0] for p in en) / len(en):.1f} z {-sum(p[1] for p in en) / len(en):.1f}"
    print(o.type_str(), o.id, at, {t.k: t.v for t in o.tags if not t.k.startswith("name:")})
