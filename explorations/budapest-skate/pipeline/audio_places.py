"""What the sound of the city needs to know about places: how loud the traffic is and how green it is in every cell of 128 m,
the churches whose bells carry far, and the banks of the Danube.  Writes web/src/audio/places.js (about 40 KB).

  python pipeline/audio_places.py            (needs RAW/bp.osm.pbf, RAW/ground/ndvi.npz and RAW/terrain/glo30_window.tif)

Traffic noise: every street is a line of sound whose strength follows its class; distance and the houses between weaken it.
The strengths are usual planning values for noise beside streets (day level at 10 m), not measurements of these streets.
"""
import base64
import json

import numpy as np
import osmium
import rasterio
import shapely
import shapely.wkb
from scipy.signal import fftconvolve

from common import OSM, RAW, REPO, core, geom_to_local, to_lonlat

CELL, FINE = 128.0, 32.0
STREET_DB = {"motorway": 76, "motorway_link": 71, "trunk": 75, "trunk_link": 70, "primary": 73, "primary_link": 68, "secondary": 69.5, "secondary_link": 65,
             "tertiary": 65, "tertiary_link": 61, "unclassified": 58, "residential": 55, "living_street": 50, "service": 44}
LOW_DB, STEP_DB = 30.0, 2.5                                      # the 16 levels of the noise map: 30 .. 67.5 dB


def read():
    """Streets, churches and the river, in local metres."""
    wkb, streets, churches, river = osmium.geom.WKBFactory(), [], {}, []
    for o in osmium.FileProcessor(str(OSM)).with_locations().with_areas().with_filter(osmium.filter.KeyFilter("highway", "amenity", "building", "natural", "waterway", "water")):
        t = o.tags
        if o.is_way() and t.get("highway") in STREET_DB and len(o.nodes) > 1 and t.get("tunnel") != "yes":
            streets.append((STREET_DB[t["highway"]] - (3 if t.get("oneway") == "yes" else 0), shapely.wkb.loads(wkb.create_linestring(o), hex=True)))
        elif o.is_area():
            christian = t.get("religion", "christian") == "christian"
            if christian and (t.get("building") in ("church", "cathedral", "basilica") or t.get("amenity") == "place_of_worship" and "building" in t):
                churches[o.orig_id()] = (t.get("name:hu", t.get("name", "")), t.get("height", ""), shapely.wkb.loads(wkb.create_multipolygon(o), hex=True))
            elif t.get("natural") == "water" and (t.get("water") == "river" or "Duna" in t.get("name", "")):
                river.append(shapely.wkb.loads(wkb.create_multipolygon(o), hex=True))
    return [(db, geom_to_local(g)) for db, g in streets], [(n, h, geom_to_local(g)) for n, h, g in churches.values()], [geom_to_local(g) for g in river]


def noise(streets, e0, n0, nx, ny):
    """Level in dB on the fine grid: power of the streets spread over distance."""
    power = np.zeros((ny, nx))
    for db, g in streets:
        m = max(1, int(g.length // 8))
        p = shapely.get_coordinates(shapely.line_interpolate_point(g, (np.arange(m) + 0.5) * g.length / m))
        i, j = ((p[:, 0] - e0) // FINE).astype(int), ((p[:, 1] - n0) // FINE).astype(int)
        ok = (i >= 0) & (i < nx) & (j >= 0) & (j < ny)
        np.add.at(power, (j[ok], i[ok]), 10 ** (db / 10) * g.length / m)
    k = np.arange(-40, 41) * FINE
    r = np.hypot(*np.meshgrid(k, k))
    kernel = 10 / np.pi / (r ** 2 + 14 ** 2) * np.exp(-r / 220)     # an endless straight street gives its own level at 10 m
    return 10 * np.log10(np.maximum(fftconvolve(power, kernel, mode="same"), 1))


def main():
    streets, churches, river = read()
    area = core().buffer(400)
    shapely.prepare(area)
    x0, y0, x1, y1 = area.bounds
    e0, n0 = np.floor(x0 / CELL) * CELL, np.floor(y0 / CELL) * CELL
    w, h, s = int(np.ceil((x1 - e0) / CELL)), int(np.ceil((y1 - n0) / CELL)), int(CELL // FINE)
    fine = noise(streets, e0, n0, w * s, h * s)
    level = 10 * np.log10((10 ** (fine / 10)).reshape(h, s, w, s).mean(axis=(1, 3)))
    loud = np.clip(np.round((level - LOW_DB) / STEP_DB), 0, 15).astype(np.uint8)
    v = np.load(RAW / "ground" / "ndvi.npz")
    ej, nj = e0 + (np.arange(w * 8) + 0.5) * CELL / 8, n0 + (np.arange(h * 8) + 0.5) * CELL / 8
    i, j = np.clip(((ej - v["e0"]) / v["cell"]).astype(int), 0, v["leaf_on"].shape[1] - 1), np.clip(((nj - v["n0"]) / v["cell"]).astype(int), 0, v["leaf_on"].shape[0] - 1)
    green = np.clip((v["leaf_on"][np.ix_(j, i)] - 0.2) / 0.55, 0, 1).reshape(h, 8, w, 8).mean(axis=(1, 3))
    cells = (loud << 4 | np.round(np.nan_to_num(green) * 15).astype(np.uint8)).astype(np.uint8)
    print(f"noise map {w} x {h}; levels {np.percentile(level, [5, 50, 95]).round(1)} dB; green {np.percentile(green, [5, 50, 95]).round(2)}")

    with rasterio.open(RAW / "terrain" / "glo30_window.tif") as f:  # a surface model is good enough for the direction of a bell
        surface, inverse = f.read(1), ~f.transform
    def ground(e, n):
        c, r = inverse * to_lonlat(e, n)
        return float(surface[int(r), int(c)])
    big = []
    for name, tall, g in churches:
        c = g.centroid
        if g.area < 420 or not any(k in name for k in ("templom", "bazilika", "székesegyház")) or not area.contains(c):   # prayer houses have no bells
            continue
        try:
            tall = float(tall)
        except ValueError:                                         # most churches have no height in the map: guess it from the size
            tall = min(75, 24 + 0.9 * np.sqrt(g.area))
        big.append([name, round(c.x), round(-c.y), round(ground(c.x, c.y) + 0.62 * tall), round(g.area)])
    big.sort(key=lambda b: -b[4])
    keep = []
    for b in big:                                                  # parts and neighbours of the same church: keep the largest within 60 m
        if all((b[1] - k[1]) ** 2 + (b[2] - k[2]) ** 2 > 60 ** 2 for k in keep):
            keep.append(b)
    keep = keep[:60]

    water = shapely.union_all([g.buffer(2) for g in river]).intersection(shapely.box(x0 - 500, y0 - 500, x1 + 500, y1 + 500)).simplify(12)
    frame = shapely.box(x0 - 490, y0 - 490, x1 + 490, y1 + 490)
    banks = []
    for p in shapely.get_parts(water):
        if p.area < 2e5:
            continue
        for ring in [p.exterior, *p.interiors]:
            if ring.length < 600:
                continue
            c = np.round(shapely.get_coordinates(ring)).astype(int)
            banks.append([[int(a), int(-b)] for a, b in c])
    print(f"{len(keep)} churches, {sum(len(b) for b in banks)} points on the banks")

    out = REPO / "web" / "src" / "audio" / "places.js"
    lines = ["// Made by pipeline/audio_places.py from OpenStreetMap (ODbL, (c) OpenStreetMap contributors) and Sentinel-2; do not edit.",
             "// CELLS: one byte per cell of `cell` metres, rows from south to north: high half traffic noise (30 dB + 2.5 dB steps), low half green (0..15).",
             f"export const MAP = {{ x0: {e0:.0f}, z0: {-n0:.0f}, cell: {CELL:.0f}, w: {w}, h: {h}, low: {LOW_DB}, step: {STEP_DB} }};",
             f"export const CELLS = '{base64.b64encode(cells.tobytes()).decode()}';",
             "// Churches: name, x, z, height of the bells above the sea, size of the building in square metres.",
             "export const CHURCHES = [\n" + "\n".join("  " + json.dumps(b, ensure_ascii=False) + "," for b in keep) + "\n];",
             "// Closed lines along the banks of the Danube: [x, z].",
             "export const BANKS = [\n" + "\n".join("  " + json.dumps(b, separators=(",", ":")) + "," for b in banks) + "\n];", ""]
    out.write_text("\n".join(lines))
    print(out, out.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
