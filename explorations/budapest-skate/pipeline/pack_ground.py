"""Stage 2, ground: ground.pkl + terrain.npz -> a triangle mesh for each region.

One constrained triangulation holds all surfaces of a region, so there are no cracks between them; where two surfaces
lie at different heights (kerb, quay wall) a vertical face joins them.

Arrays:  gv  [n, 6] i16  x, z, y, normal (east, -north as signed bytes), class | attribute << 8, parameter
         gi  [m]    u16  corners of the triangles, counted from the first vertex of the tile
         meta: tiles[16] = [first vertex, vertices, first index, indices]
"""
import struct
import subprocess
import sys

import numpy as np
import shapely

import common
import packlib as P

TOL = 0.045                                                        # metres between mesh and terrain on open ground
UNIT = P.XY_UNIT


def segments(polys, rx, rn):
    """Noded outline segments in units of 2 cm from the region's corner."""
    e0, n0 = rx * P.REGION, rn * P.REGION
    side = int(P.REGION / UNIT)
    step = int(8 / UNIT)
    lines = shapely.boundary(polys)
    lines = shapely.intersection(lines, shapely.box(e0, n0, e0 + P.REGION, n0 + P.REGION))
    lines = shapely.transform(lines, lambda a: np.round((a - [e0, n0]) / UNIT))
    t = np.arange(0, side + 1, step)
    grid = []
    for k in range(P.TILES + 1):                                   # tile borders, with a point every 8 m
        c = np.full(len(t), k * int(P.TILE / UNIT))
        grid += [shapely.LineString(np.column_stack([t, c])), shapely.LineString(np.column_stack([c, t]))]
    # unary_union on a grid cuts all lines where they meet and moves the cuts to whole units
    u = shapely.union_all(np.concatenate([lines[~shapely.is_empty(lines)], grid]), grid_size=1.0)
    parts = shapely.get_parts(u)
    parts = parts[shapely.get_type_id(parts) == 1]
    c, idx = shapely.get_coordinates(parts, return_index=True)
    c = np.round(c).astype(np.int32)
    same = idx[1:] == idx[:-1]
    s = np.column_stack([c[:-1][same], c[1:][same]])
    return s[(s[:, 0] != s[:, 2]) | (s[:, 1] != s[:, 3])]


def label(rep, tree, codes, attrs):
    """Class of each enclosed area from a point inside it; -1 for buildings and other holes."""
    n = len(rep)
    code, attr = np.full(n, -1), np.zeros((n, 2), int)
    pts = shapely.points(rep[:, 0], rep[:, 1])
    a, b = tree.query(pts, predicate="intersects")
    code[a], attr[a] = codes[b], attrs[b]
    small = np.flatnonzero((code < 0) & (rep[:, 2] < 0.6))         # slivers between two outlines: take the neighbour
    if len(small):
        a, b = tree.query_nearest(pts[small], max_distance=0.6, all_matches=False)
        code[small[a]], attr[small[a]] = codes[b], attrs[b]
    return code, attr


def build(rx, rn, v, h, f, comp, code, attr, terrain):
    e0, n0 = rx * P.REGION, rn * P.REGION
    level = np.array(list(P.GROUND.values()))
    fc = code[comp]
    e, n = e0 + v[:, 0] * UNIT, n0 + v[:, 1] * UNIT
    keep = fc >= 0
    # neighbours across every edge, before faces are dropped
    m = len(f)
    he = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    own = np.tile(np.arange(m), 3)
    key = np.minimum(he[:, 0], he[:, 1]).astype(np.int64) * len(v) + np.maximum(he[:, 0], he[:, 1])
    order = np.argsort(key, kind="stable")
    k = key[order]
    pair = np.flatnonzero(k[1:] == k[:-1])
    a, b = own[order[pair]], own[order[pair + 1]]
    edge = he[order[pair]]                                         # direction as in face a (counter-clockwise: a lies on the left)
    both = (fc[a] >= 0) & (fc[b] >= 0)
    a, b, edge = a[both], b[both], edge[both]
    la, lb = level[fc[a]], level[fc[b]]
    diff = np.abs(la - lb) > 0.004

    ne, nn = terrain.normal(e, n)
    # surface: one vertex for each (corner, class, attributes)
    ff, cc = f[keep], comp[keep]
    vc = np.repeat(fc[keep], 3)
    at = np.repeat(attr[cc], 3, axis=0)
    corner = ff.reshape(-1)
    ce = (e[ff].mean(1), n[ff].mean(1))
    tile = np.repeat(P.tile_of(*ce, rx, rn), 3)
    rec = np.column_stack([tile, corner, vc, at])
    uniq, inv = np.unique(rec, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    c, kl = uniq[:, 1], uniq[:, 2]
    y = h[c] + level[kl]
    surf = np.column_stack([P.qx(e[c], rx), P.qz(n[c], rn), P.qy(y), P.pack2(np.round(ne[c] * 127), np.round(-nn[c] * 127)),
                            P.pack2(kl, uniq[:, 3]), uniq[:, 4] & 65535])
    s_tile, s_idx = uniq[:, 0], inv.reshape(-1, 3)
    f_tile = tile[::3]

    # vertical faces: from the lower surface up to the higher one, seen from the lower side
    a, b, edge, la, lb = a[diff], b[diff], edge[diff], la[diff], lb[diff]
    swap = la > lb                                                 # let a be the lower side
    p, q = np.where(swap, edge[:, 1], edge[:, 0]), np.where(swap, edge[:, 0], edge[:, 1])
    lo, hi = np.minimum(la, lb), np.maximum(la, lb)
    kind = np.where(lo < -0.5, P.GROUND_CODE["quay"], P.GROUND_CODE["kerb"])
    d = np.column_stack([e[q] - e[p], n[q] - n[p]])
    d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]
    nx, nn2 = -d[:, 1], d[:, 0]                                     # the low side lies to the left of p -> q
    wt = P.tile_of((e[p] + e[q]) / 2, (n[p] + n[q]) / 2, rx, rn)
    nrm = P.pack2(np.round(nx * 127), np.round(-nn2 * 127))
    # attribute 1 marks a vertical face; the parameter is the height above the lower surface in cm
    vs = []
    for corner_, lev, up in ((p, lo, 0), (q, lo, 0), (q, hi, 1), (p, hi, 1)):
        vs.append(np.column_stack([P.qx(e[corner_], rx), P.qz(n[corner_], rn), P.qy(h[corner_] + lev), nrm, P.pack2(kind, np.ones(len(kind))),
                                   np.round((hi - lo) * 100 * up)]))
    wall = np.stack(vs, 1).reshape(-1, 6) if len(p) else np.zeros((0, 6), int)
    w_tile = np.repeat(wt, 4)
    q0 = np.arange(len(p)) * 4
    # the outside (low side) is on the left of p -> q, so the front face runs q, p, p', q'
    w_idx = np.column_stack([q0 + 1, q0, q0 + 3, q0 + 1, q0 + 3, q0 + 2]).reshape(-1, 3)

    vert = np.concatenate([surf, wall])
    vtile = np.concatenate([s_tile, w_tile])
    idx = np.concatenate([s_idx, w_idx + len(surf)])
    itile = np.concatenate([f_tile, np.repeat(wt, 2)])
    order = np.lexsort((np.arange(len(vert)), vtile))
    back = np.empty(len(vert), int)
    back[order] = np.arange(len(vert))
    vert, vtile = vert[order], vtile[order]
    io = np.argsort(itile, kind="stable")
    idx, itile = back[idx[io]], itile[io]
    vr, ir = P.ranges(vtile), P.ranges(itile)
    idx = idx - vr[itile, 0][:, None]
    if len(idx) and idx.max() > 65535:
        raise ValueError(f"region {rx},{rn}: a tile has more than 65536 ground vertices")
    # triangles that share corners next to each other compress and draw better
    for t in range(16):
        s, k2 = ir[t]
        part = idx[s:s + k2]
        idx[s:s + k2] = part[np.argsort(part.min(1), kind="stable")]
    vert[:, 0:2] = P.to_i16(vert[:, 0:2], "ground position")
    out = vert.astype(np.int64)
    out = np.where(out > 32767, out - 65536, out).astype(np.int16)
    # the triangulation is counter-clockwise in (e, n) seen from above, which stays counter-clockwise in (x, y, z) with z = -n
    tiles = np.column_stack([vr, ir * 3])
    return out, idx.astype(np.uint16).reshape(-1), tiles


def main():
    out_dir = P.part_dir("ground")
    terrain = P.Terrain()
    g = P.load("ground.pkl")
    polys, codes, attrs = [], [], []
    for cls, items in g.items():
        if cls not in P.GROUND_CODE:
            continue
        for it in items:
            poly, attr = it if isinstance(it, tuple) else (it, {})
            polys.append(poly)
            codes.append(P.GROUND_CODE[cls])
            attrs.append((attr.get("attr", 0), attr.get("param", 0)))
    polys, codes, attrs = np.array(polys, object), np.array(codes), np.array(attrs)
    tree = shapely.STRtree(polys)
    raw = P.BUILD / "pack" / "terrain.f32"
    terrain.h.astype("<f4").tofile(raw)
    ny, nx = terrain.h.shape
    todo = P.regions()
    if len(sys.argv) > 1:                                          # "k/n": every n-th region, to run several processes
        k, n_ = map(int, sys.argv[1].split("/"))
        todo = todo[k::n_]
    proc = subprocess.Popen([str(common.BUILD / "bin/groundmesh"), str(raw), str(nx), str(ny), str(terrain.E0), str(terrain.N0), str(terrain.STEP)],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def take(dtype, *shape):
        cnt = int(np.prod(shape))
        b = proc.stdout.read(cnt * np.dtype(dtype).itemsize)
        if len(b) != cnt * np.dtype(dtype).itemsize:
            raise RuntimeError("groundmesh stopped early")
        return np.frombuffer(b, dtype).reshape(shape)

    total = [0, 0]
    for rx, rn in todo:
        box = shapely.box(rx * P.REGION, rn * P.REGION, (rx + 1) * P.REGION, (rn + 1) * P.REGION)
        near = tree.query(box, predicate="intersects")
        seg = segments(polys[near], rx, rn)
        proc.stdin.write(struct.pack("<iiid", rx, rn, len(seg), TOL) + seg.astype("<i4").tobytes())
        proc.stdin.flush()
        r0, r1, nv, nf, nc = take("<i4", 5)
        if (r0, r1) != (rx, rn):
            raise RuntimeError("groundmesh answered for another region")
        v, h, f, comp, rep = take("<i4", nv, 2), take("<f4", nv), take("<i4", nf, 3), take("<i4", nf), take("<f8", nc, 3)
        rep = rep + [rx * P.REGION, rn * P.REGION, 0]
        code, attr = label(rep, tree, codes, attrs)
        gv, gi, tiles = build(rx, rn, v, h.astype(float), f, comp, code, attr, terrain)
        np.savez(out_dir / f"r_{rx}_{rn}.npz", gv=gv, gi=gi, tiles=tiles)
        total[0] += len(gv)
        total[1] += len(gi) // 3
        print(f"ground {rx},{rn}: {len(gv)} vertices, {len(gi) // 3} triangles", flush=True)
    proc.stdin.close()
    if proc.wait():
        raise RuntimeError("groundmesh failed")
    print("ground: all", total)


if __name__ == "__main__":
    main()
