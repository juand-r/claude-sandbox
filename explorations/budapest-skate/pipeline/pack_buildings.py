"""Stage 2, buildings: buildings.pkl, walls.pkl, roofs.pkl, pack/roof_posts.pkl -> walls, roofs and the table of building parameters.

Arrays:  wl  [n, 9]  i16  x0, z0, x1, z1, bottom, top (cm above sea level, u16), building (index in the region), kind | flags << 8 (buildings_walls.py; 4 = post, roof_posts.py),
                     ground in front of its two ends against floor 0: start | end << 8 (signed, 10 cm; 0 = level).  layout.js puts doors and shops there
         rv  [n, 6]  i16  x, z, y, normal, building, kind | material << 8
         ri  [m]     u16  corners, counted from the first roof vertex of the tile
         bt  [b, 64] u8   building table (facade_table.py); behind the buildings one more row for each side of a house that looks different (facade_designs.py)
         dw, dc, bp       walls that are designed window by window: web/src/world/facade/designed.js
         meta: tiles[16] = [first wall, walls, first roof vertex, vertices, first index, indices, first building, buildings, lowest cm, highest cm]
"""
import json
import sys

import numpy as np
import shapely

import buildings_geom
import facade_crowns
import facade_designs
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


def packed_walls(walls, looks, r, level, terrain):
    """Rows of "wl" for the walls of one house.  looks: for each its row in the table of houses; level: altitude of floor 0"""
    out = []
    for look, (e0, n0, e1, n1, z0, z1, kind) in zip(looks, walls):
        top = level + z1
        bottom, tilt = level + z0, 0
        if z0 < 0.5:                                               # walls that stand on the ground reach below it
            length = np.hypot(e1 - e0, n1 - n0)
            t = np.linspace(0, 1, 3 + int(length / GROUND_STEP))
            e, n = e0 + (e1 - e0) * t, n0 + (n1 - n0) * t
            bottom = min(bottom, terrain.height(e, n).min()) - 0.4
            if kind in (facade_table.rules.STREET, facade_table.rules.OPEN) and length > 0:
                tilt = slope(e, n, ((n1 - n0) / length, (e0 - e1) / length), level, terrain)
        out.append([P.qx(e0, r[0]), P.qz(n0, r[1]), P.qx(e1, r[0]), P.qz(n1, r[1]), round(bottom * 100), round(top * 100), int(look), int(kind), tilt])
    return out


def packed_roof(m, k, material, r, level):
    """Rows of "rv" for the roof m of building k, and its triangles.  m["mat"]: for each face its own covering, or None for `material` (facade_crowns.py)"""
    mats = np.array([P.ROOF_MATS.index(x or material) for x in m.get("mat", [None] * len(m["f"]))], int)
    v, nq, kd, f = roof_vertices(m["v"].astype(float), m["f"].astype(int), m["kind"].astype(int) | mats << 8)
    y = np.round((v[:, 2] + level) * 100)
    return np.column_stack([P.qx(v[:, 0], r[0]), P.qz(v[:, 1], r[1]), y, P.pack2(nq[:, 0], -nq[:, 1]), np.full(len(v), k), kd]), f


def wrap(a):
    """Numbers up to 65535 as 16 bits with sign"""
    return np.where(a > 32767, a - 65536, a).astype(np.int16)


MOST_ROWS = 1 << 12                                                 # bits of the number of the house in a corner of the near mesh


class Designs:
    """The designed walls of one region, in the order of its walls."""

    def __init__(self, table):
        self.table, self.choice, self.sides, self.owner, self.rows, self.fields = table, facade_table.Choice(), [], [], [], []

    def add(self, design, k, walls, first):
        """design of building k with these walls, the first of which has the number `first` in the region.  -> row of the table for each wall"""
        of, rows = np.full(len(walls), k), {}

        def row(no):
            look = design.fronts[no]["look"]
            if look and no not in rows:
                rows[no] = len(self.table) + len(self.sides)
                self.sides.append(facade_table.side_row(self.table[k], look, self.choice)); self.owner.append(k)
            return self.sides[rows[no] - len(self.table)] if no in rows else self.table[k]

        for i, n, pier, cells, tints, no in facade_designs.planned(design, walls, row, self.choice):
            of[i] = rows.get(no, k)
            if n is not None:
                self.rows.append((first + i, n | pier << 8, design.storeys, facade_designs.COLOURED * (tints is not None) | facade_designs.RULED * (cells is None)))
                self.fields += [a.reshape(-1) for a in (cells, tints) if a is not None]
        return of

    def arrays(self):
        if len(self.table) + len(self.sides) > MOST_ROWS:
            raise ValueError(f"{len(self.table)} houses and {len(self.sides)} sides with a look of their own: the near mesh has room for {MOST_ROWS} rows in a region (NEAR_STRIDE in near_mesh.js)")
        words = lambda a, columns: np.array(a, np.uint16).reshape(columns).view(np.int16)
        return dict(bt=np.concatenate([self.table, np.array(self.sides, np.uint8).reshape(-1, facade_table.SIZE)]), bp=words(self.owner, (-1,)), dw=words(self.rows, (-1, 4)),
                    dc=np.concatenate(self.fields) if self.fields else np.zeros(0, np.uint8))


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
        wl, wt, rv, rt, ri, rit, designs = [], [], [], [], [], [], Designs(table)
        base = 0
        for k, b in enumerate(bs):
            design = facade_designs.designs().get(b["id"])
            mine = walls.get(b["id"], [])
            mine = (facade_designs.opened(design, mine) if design else mine) + posts.get(b["id"], [])
            looks = designs.add(design, k, mine, len(wl)) if design else np.full(len(mine), k)
            wl += packed_walls(mine, looks, r, gref[k], terrain)
            wt += [tile[k]] * len(mine)
            m = facade_crowns.added(roofs.get(b["id"]), design, mine, b["eave"]) if design else roofs.get(b["id"])
            if m is None:
                continue
            v, f = packed_roof(m, k, b["roof_mat"], r, gref[k])
            rv.append(v)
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
        np.savez(out_dir / f"r_{r[0]}_{r[1]}.npz", wl=wrap(wl), rv=wrap(rv), ri=ri.astype(np.uint16).reshape(-1), **designs.arrays(),
                 tiles=np.column_stack([tw, tv, ti * [3, 3], tb, lohi]))
        print(f"buildings {r[0]},{r[1]}: {len(bs)} buildings, {len(wl)} walls, {len(rv)} roof vertices, {len(ri)} roof triangles", flush=True)


if __name__ == "__main__":
    main()
