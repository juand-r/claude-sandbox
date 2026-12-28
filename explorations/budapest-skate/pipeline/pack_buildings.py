"""Stage 2, buildings: buildings.pkl, walls.pkl, roofs.pkl, pack/roof_posts.pkl -> walls, roofs and the table of building parameters.

Arrays:  wl  [n, 9]  i16  x0, z0, x1, z1, bottom, top (cm above sea level, u16), building (index in the region), kind | flags << 8 (buildings_walls.py; 4 = post, roof_posts.py),
                     ground in front of its two ends against floor 0: start | end << 8 (signed, 10 cm; 0 = level).  layout.js puts doors and shops there
         rv  [n, 6]  i16  x, z, y, normal, building, kind | material << 8
         ri  [m]     u16  corners, counted from the first roof vertex of the tile
         bt  [b, 64] u8   building table (facade_table.py)
         meta: tiles[16] = [first wall, walls, first roof vertex, vertices, first index, indices, first building, buildings, lowest cm, highest cm]
"""
import json
import sys

import numpy as np
import shapely

import buildings_geom
import facade_table
import landing_stages
import packlib as P


BEFORE, SLOPE_UNIT, LEVEL = 1.0, 0.1, 0.25          # the ground of a door is looked up so many metres before the wall; unit of the slope, as LIFT.unit in web/src/world/facade/layout.js; m, smaller differences are a step at the door
PAVEMENT = 0.12              # m, height of the pavement above the terrain
GROUND_STEP = 2.0            # metres along a wall between the places at which the ground is looked up; with three places in all the foot of 40 walls hung in the air


def replaced():
    """OSM ids of what something else stands for: a finished landmark model (the `replaces` of kit.export), the ready-made shelter of a stop, or a ship that the map calls a house."""
    out = buildings_geom.stop_shelters(buildings_geom.load()) | set(landing_stages.SHIPS) | landing_stages.AFLOAT
    for f in sorted((P.common.DATA / "landmarks").glob("*.json")):
        d = json.loads(f.read_text())
        if "place" in d:
            out.update(d["place"]["replaces"])
    return out


def ground_level(b, walls, terrain):
    """Altitude of floor 0: the ground in front of the street facade, else around the building."""
    street = [w for w in walls if w[6] == 0 and w[4] < 0.5]
    if street:
        s = np.array([w[:4] for w in street])
        ln = np.hypot(s[:, 2] - s[:, 0], s[:, 3] - s[:, 1])
        h = terrain.height((s[:, 0] + s[:, 2]) / 2, (s[:, 1] + s[:, 3]) / 2)
        return float((h * ln).sum() / ln.sum()) + PAVEMENT
    c = shapely.get_coordinates(b["poly"].exterior)
    return float(terrain.height(c[:, 0], c[:, 1]).mean()) + PAVEMENT


def slope(e, n, normal, level, terrain):
    """The ninth number of a wall.  e, n: places along it; normal: out of it; level: altitude of floor 0.  The straight line through the heights of the ground at these places, at both ends of the wall."""
    g = terrain.height(e + normal[0] * BEFORE, n + normal[1] * BEFORE) + PAVEMENT - level
    k, at = np.polyfit(np.linspace(0, 1, len(g)), g, 1)
    ends = np.array([at, at + k])
    if np.abs(ends).max() < LEVEL:
        return 0
    a, b = np.clip(np.round(ends / SLOPE_UNIT), -127, 127).astype(int) & 255
    return int(a | b << 8)


def roof_vertices(v, f, kind):
    """Split shared corners by face normal, so that edges stay sharp. -> positions, normals, kinds, faces"""
    p = v[f]
    nrm = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    ln = np.linalg.norm(nrm, axis=1)
    ok = ln > 1e-6
    f, kind, nrm = f[ok], kind[ok], nrm[ok] / ln[ok][:, None]
    nq = np.round(nrm * 127).astype(int)
    rec = np.column_stack([f.reshape(-1), np.repeat(nq, 3, 0), np.repeat(kind, 3)])
    u, inv = np.unique(rec, axis=0, return_inverse=True)
    return v[u[:, 0]], u[:, 1:4], u[:, 4], inv.reshape(-1, 3)


def main():
    out_dir = P.part_dir("buildings")
    terrain = P.Terrain()
    buildings, walls, roofs, posts = P.load("buildings.pkl"), P.load("walls.pkl"), P.load("roofs.pkl"), P.load("pack/roof_posts.pkl")
    gone = replaced()
    buildings = [b for b in buildings if b["zone"] == "core" and b["id"] not in gone and b["id"].split("/")[0] not in gone]
    c = np.array([[b["poly"].centroid.x, b["poly"].centroid.y] for b in buildings])
    rx, rn = P.region_of(c[:, 0], c[:, 1])
    todo = P.regions()
    if len(sys.argv) > 1:
        k, n_ = map(int, sys.argv[1].split("/"))
        todo = todo[k::n_]
    for r in todo:
        idx = np.flatnonzero((rx == r[0]) & (rn == r[1]))
        tile = P.tile_of(c[idx, 0], c[idx, 1], *r)
        idx = idx[np.argsort(tile, kind="stable")]
        tile = np.sort(tile, kind="stable")
        bs = [buildings[i] for i in idx]
        gref = np.array([ground_level(b, walls.get(b["id"], []), terrain) for b in bs])
        table = facade_table.table(bs, gref, terrain)
        wl, wt, rv, rt, ri, rit = [], [], [], [], [], []
        base = 0
        for k, b in enumerate(bs):
            for e0, n0, e1, n1, z0, z1, kind in walls.get(b["id"], []) + posts.get(b["id"], []):
                top = gref[k] + z1
                bottom, tilt = gref[k] + z0, 0
                if z0 < 0.5:                                       # walls that stand on the ground reach below it
                    length = np.hypot(e1 - e0, n1 - n0)
                    t = np.linspace(0, 1, 3 + int(length / GROUND_STEP))
                    e, n = e0 + (e1 - e0) * t, n0 + (n1 - n0) * t
                    bottom = min(bottom, terrain.height(e, n).min()) - 0.4
                    if kind in (facade_table.rules.STREET, facade_table.rules.OPEN) and length > 0:
                        tilt = slope(e, n, ((n1 - n0) / length, (e0 - e1) / length), gref[k], terrain)
                wl.append([P.qx(e0, r[0]), P.qz(n0, r[1]), P.qx(e1, r[0]), P.qz(n1, r[1]), round(bottom * 100), round(top * 100), k, int(kind), tilt])
                wt.append(tile[k])
            m = roofs.get(b["id"])
            if m is None:
                continue
            v, nq, kd, f = roof_vertices(m["v"].astype(float), m["f"].astype(int), m["kind"].astype(int))
            y = np.round((v[:, 2] + gref[k]) * 100)
            rv.append(np.column_stack([P.qx(v[:, 0], r[0]), P.qz(v[:, 1], r[1]), y, P.pack2(nq[:, 0], -nq[:, 1]), np.full(len(v), k),
                                       kd | P.ROOF_MATS.index(b["roof_mat"]) << 8]))
            rt.append(np.full(len(v), tile[k]))
            ri.append(f + base)
            rit.append(np.full(len(f), tile[k]))
            base += len(v)
        wl = np.array(wl, np.int64).reshape(-1, 9)
        wt = np.array(wt, int)
        rv = np.concatenate(rv) if rv else np.zeros((0, 6), int)
        rt = np.concatenate(rt) if rt else np.zeros(0, int)
        ri = np.concatenate(ri) if ri else np.zeros((0, 3), int)
        rit = np.concatenate(rit) if rit else np.zeros(0, int)
        P.to_i16(wl[:, :4], "wall position"); P.to_i16(rv[:, :2], "roof position"); P.to_u16(wl[:, 4:6], "wall height"); P.to_u16(rv[:, 2], "roof height")
        tw, tv, ti, tb = P.ranges(wt), P.ranges(rt), P.ranges(rit), P.ranges(tile)
        ri = ri - tv[rit, 0][:, None]
        if len(ri) and ri.max() > 65535:
            raise ValueError(f"region {r}: a tile has more than 65536 roof vertices")
        lohi = np.zeros((16, 2), int)
        for t in range(16):
            y = np.concatenate([wl[wt == t][:, 4:6].reshape(-1), rv[rt == t][:, 2]])
            lohi[t] = (y.min(), y.max()) if len(y) else (0, 0)
        wrap = lambda a: np.where(a > 32767, a - 65536, a).astype(np.int16)
        np.savez(out_dir / f"r_{r[0]}_{r[1]}.npz", wl=wrap(wl), rv=wrap(rv), ri=ri.astype(np.uint16).reshape(-1), bt=table,
                 tiles=np.column_stack([tw, tv, ti * [3, 3], tb, lohi]))
        print(f"buildings {r[0]},{r[1]}: {len(bs)} buildings, {len(wl)} walls, {len(rv)} roof vertices, {len(ri)} roof triangles", flush=True)


if __name__ == "__main__":
    main()
