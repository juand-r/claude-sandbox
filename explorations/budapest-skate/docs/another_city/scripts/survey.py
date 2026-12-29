"""What does OpenStreetMap know about this city?   python survey.py city.osm.pbf [admin_level name-pattern]
Without a pattern: the whole file.  With one: only inside the borders of that level whose names match, e.g.  9 '^(I|II|III|V|VI|VII|VIII|IX|X|XI|XII|XIII|XIV)\\.'"""
import collections, datetime, re, sys, unicodedata
import numpy as np, osmium, pyproj, shapely, shapely.wkb

FOOD = {"restaurant", "cafe", "bar", "pub", "fast_food", "ice_cream", "food_court"}
CAR = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential", "living_street"}
NODES = {("natural", "tree"): "trees, single", ("highway", "street_lamp"): "street lamps", ("highway", "traffic_signals"): "traffic signals", ("highway", "crossing"): "crossings",
         ("highway", "bus_stop"): "bus stops", ("railway", "tram_stop"): "tram stops", ("amenity", "bench"): "benches", ("amenity", "waste_basket"): "waste baskets", ("barrier", "bollard"): "bollards"}
LINES = {("railway", "tram"): "tram track", ("railway", "rail"): "railway track", ("natural", "tree_row"): "tree rows", ("barrier", "kerb"): "kerb lines", ("barrier", "wall"): "walls",
         ("barrier", "retaining_wall"): "retaining walls", ("barrier", "fence"): "fences", ("barrier", "hedge"): "hedges", ("natural", "coastline"): "coastline", ("man_made", "embankment"): "embankments", ("natural", "cliff"): "cliffs"}
wkb = osmium.geom.WKBFactory(); house, part, points, lines, flat, border = [], [], [], [], [], []
script = lambda s: next((unicodedata.name(c, "?").split()[0] for c in s if c.isalpha()), "none")


class Read(osmium.SimpleHandler):
    def node(self, n):
        t = n.tags
        if not len(t) or not n.location.valid(): return
        at = (n.location.lon, n.location.lat)
        for (k, v), what in NODES.items():
            if t.get(k) == v:
                points.append((*at, what))
                if v == "tree" and ("species" in t or "genus" in t): points.append((*at, "trees with a species"))
        self.place(t, at)

    def place(self, t, at):
        if "shop" in t: points.append((*at, "shops"))
        if t.get("amenity") in FOOD: points.append((*at, "food and drink"))
        if "addr:housenumber" in t: points.append((*at, "addresses"))
        if "wikidata" in t: points.append((*at, "things with a Wikidata number"))

    def way(self, w):
        t = w.tags
        h, what = t.get("highway"), [n for (k, v), n in LINES.items() if t.get(k) == v]
        if h in CAR: what += ["streets"] + ["streets with " + k for k in ("surface", "lanes", "width", "maxspeed", "lit", "name") if k in t] + ["streets with sidewalk"] * any(k.startswith("sidewalk") for k, _ in t) + ["streets with parking"] * any(k.startswith("parking:") for k, _ in t)
        elif h in ("footway", "path", "pedestrian", "cycleway", "steps", "service", "track"): what.append("ways: " + h)
        if not what: return
        try: xy = np.array([(n.lon, n.lat) for n in w.nodes if n.location.valid()])
        except osmium.InvalidLocationError: return
        if len(xy) > 1: lines.append((xy, what, script(t["name"]) if h in CAR and "name" in t else None))

    def area(self, a):
        t = a.tags
        kind = "house" if "building" in t else "part" if "building:part" in t else None
        flats = [n for n, y in (("water", t.get("natural") == "water" or t.get("waterway") == "riverbank"), ("forest", t.get("landuse") == "forest" or t.get("natural") == "wood"), ("street surfaces (area:highway)", "area:highway" in t)) if y]
        edge = t.get("boundary") == "administrative"
        if not (kind or flats or edge or "shop" in t or "amenity" in t or "addr:housenumber" in t): return
        try: g = shapely.wkb.loads(wkb.create_multipolygon(a), hex=True)
        except RuntimeError: return                                      # an outline that does not close
        c = g.representative_point() if kind or not edge else g.centroid
        if kind: (house if kind == "house" else part).append((c.x, c.y, g, dict(t), a.timestamp))
        for f in flats: flat.append((g, f))
        if edge: border.append((t.get("admin_level", "?"), t.get("name", "?"), g))
        if a.from_way(): self.place(t, (c.x, c.y))


Read().apply_file(sys.argv[1], locations=True)
mid = np.median([[h[0], h[1]] for h in house], 0)
T = pyproj.Transformer.from_crs(4326, f"+proj=tmerc +lat_0={mid[1]} +lon_0={mid[0]} +ellps=WGS84", always_xy=True)
metres = lambda g: shapely.transform(g, lambda p: np.column_stack(T.transform(p[:, 0], p[:, 1])))
for level, n in sorted(collections.Counter(b[0] for b in border).items()):
    print(f"borders of level {level}: {n}, for example {', '.join(sorted(b[1] for b in border if b[0] == level)[:4])}")
if len(sys.argv) > 3: zone = shapely.union_all([g for l, n, g in border if l == sys.argv[2] and re.search(sys.argv[3], n)])
else: zone = shapely.MultiPoint([(h[0], h[1]) for h in house]).envelope
if zone.is_empty: sys.exit("no border of this level has such a name; run without a pattern to see the levels and names")
shapely.prepare(zone); inside = lambda x, y: shapely.contains_xy(zone, x, y); km2 = metres(zone).area / 1e6
print(f"area {km2:.1f} km2, middle {mid[0]:.4f} {mid[1]:.4f}")

H = [h for h, y in zip(house, inside([h[0] for h in house], [h[1] for h in house])) if y]
size = shapely.area(metres(np.array([h[2] for h in H], object))); big = size >= 200
print(f"houses {len(H)} ({len(H) / km2:.0f} for each km2), {big.sum()} of 200 m2 and more; built over {size.sum() / 1e6:.1f} km2 ({size.sum() / km2 / 1e4:.0f} %); building parts {sum(inside([p[0] for p in part], [p[1] for p in part])) if part else 0}")
for name, test in (("building:levels", lambda t: "building:levels" in t), ("height", lambda t: "height" in t), ("levels or height", lambda t: "building:levels" in t or "height" in t), ("roof:shape", lambda t: "roof:shape" in t), ("roof colour or material", lambda t: "roof:colour" in t or "roof:material" in t),
                   ("building:colour", lambda t: "building:colour" in t), ("start_date", lambda t: "start_date" in t), ("street and number", lambda t: "addr:housenumber" in t), ("kind (not only yes)", lambda t: t["building"] != "yes"), ("name", lambda t: "name" in t), ("wikidata", lambda t: "wikidata" in t)):
    has = np.array([test(h[3]) for h in H]); print(f"  with {name:<26}{has.sum():>8}{100 * has.mean():>7.1f} %   of the big ones {100 * has[big].mean():5.1f} %")
tall = collections.Counter(int(float(h[3]["building:levels"])) for h in H if re.fullmatch(r"\d+(\.\d+)?", h[3].get("building:levels", ""))); print("  storeys", {k: tall[k] for k in sorted(tall)[:14]}, "highest", max(tall, default=0))
when = np.quantile([h[4].timestamp() for h in H], [.25, .5, .75]); print("  last edit, quarter, half, three quarters:", *[f"{datetime.datetime.fromtimestamp(x, datetime.UTC):%Y-%m}" for x in when])
print("  years", sorted(collections.Counter(int(m[0]) // 20 * 20 for h in H if (m := re.search(r"1[0-9]{3}|20[0-9]{2}", h[3].get("start_date", "")))).items())[-14:])
P = np.array([(p[0], p[1]) for p in points]).reshape(-1, 2); ok = inside(P[:, 0], P[:, 1])
for what, n in collections.Counter(p[2] for p, y in zip(points, ok) if y).most_common(): print(f"{what:<34}{n:>8}{n / km2:>9.1f} for each km2")
km, letters = collections.Counter(), collections.Counter()
seg = [(np.column_stack(T.transform(xy[:, 0], xy[:, 1])), xy) for xy, _, _ in lines]
for (m, xy), (_, what, abc) in zip(seg, lines):
    long = np.hypot(*np.diff(m, axis=0).T)[inside(*((xy[1:] + xy[:-1]) / 2).T)].sum() / 1000
    for w in what: km[w] += long
    if abc: letters[abc] += long
for w, v in sorted(km.items()): print(f"{w:<34}{v:>8.1f} km" + (f"{100 * v / max(km['streets'], 1e-9):>7.1f} % of the streets" if w.startswith("streets with") else ""))
print("letters of the street names, km:", {k: round(float(v)) for k, v in letters.most_common(4)})
for f in sorted({f for _, f in flat}): print(f"{f:<34}{sum(metres(shapely.intersection(g, zone)).area for g, k in flat if k == f and shapely.intersects(g, zone)) / 1e6:>8.2f} km2")
