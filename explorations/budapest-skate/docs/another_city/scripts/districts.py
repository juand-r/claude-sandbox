"""Borders of the districts for pipeline/common.py, and the numbers that follow from the choice of the area.
    python districts.py borders.osm.pbf <admin_level> districts.pkl ['<pattern for the names of the districts to play in>']
districts.pkl: list of (name, outline as WKB in longitude and latitude)"""
import math, pickle, re, sys
import numpy as np, osmium, pyproj, shapely, shapely.wkb
BACKDROP, SPARE = 3000.0, 500.0                                      # m round the area: OUTER_MARGIN of common.py, and something for ways that leave it
wkb, out = osmium.geom.WKBFactory(), []


class Borders(osmium.SimpleHandler):
    def area(self, a):
        if a.tags.get("boundary") == "administrative" and a.tags.get("admin_level") == sys.argv[2]:
            out.append((a.tags.get("name", "?"), shapely.wkb.loads(wkb.create_multipolygon(a), hex=True)))


Borders().apply_file(sys.argv[1], locations=True)
with open(sys.argv[3], "wb") as f: pickle.dump([(n, g.wkb) for n, g in out], f)
print(len(out), "districts:", ", ".join(sorted(n for n, _ in out)))
if len(sys.argv) > 4:
    core = shapely.union_all([g for n, g in out if re.search(sys.argv[4], n)]); c = core.centroid
    proj = f"+proj=tmerc +lat_0={c.y:.4f} +lon_0={c.x:.4f} +k=1 +x_0=0 +y_0=0 +ellps=WGS84"
    T = pyproj.Transformer.from_crs(4326, proj, always_xy=True); m = shapely.transform(core, lambda p: np.column_stack(T.transform(p[:, 0], p[:, 1])))
    e0, n0, e1, n1 = m.bounds; r = BACKDROP + SPARE; k = 1024
    corners = [T.transform(e, n, direction="INVERSE") for e in (e0 - r, e1 + r) for n in (n0 - r, n1 + r)]
    lon, lat = zip(*corners); box = f"{math.floor(min(lon) * 200) / 200},{math.floor(min(lat) * 200) / 200},{math.ceil(max(lon) * 200) / 200},{math.ceil(max(lat) * 200) / 200}"
    regions = sum(m.intersects(shapely.box(i * k, j * k, i * k + k, j * k + k)) for i in range(int(e0 // k), int(e1 // k) + 1) for j in range(int(n0 // k), int(n1 // k) + 1))
    print(f"PROJ = \"{proj}\"\narea {m.area / 1e6:.1f} km2 in {shapely.get_num_geometries(m)} pieces with {sum(len(g.interiors) for g in shapely.get_parts(m))} holes; e {e0:.0f}..{e1:.0f}, n {n0:.0f}..{n1:.0f}; {regions} regions of 1024 m\nosmium extract -b {box}")
