"""Which things of the city stand inside a landmark model: a lamp in the steps of the basilica, a tree in a nave, a parked car in the porch of the opera.

The maps know these places only as open ground.  The areas "cut" of the models and the outlines of the replaced buildings do not cover porches, ramps, terraces and
later extensions, so the model itself is asked: a thing goes when one of its faces lies between the foot and the top of the thing.
"""
import functools
import json
import pickle

import numpy as np
import shapely
from scipy.spatial import cKDTree

import common
import container
import pack_buildings
import packlib

STEP = 0.4                                                          # m: the floor of a model may lie this much above the ground on which a thing stands
CROWN = 0.8                                                         # a branch may touch a roof: only this share of a tree counts
LEAVES = (0.42, 0.9)                                                # shares of the height of a tree between which its crown is wide
FINE = 0.7                                                          # m between the points that stand for the faces of a model


def placed():
    """Yields the second level of every placed model: corners of its faces [faces, 3, (e, n, altitude)]"""
    for f in sorted((common.DATA / "landmarks").glob("*.json")):
        if "place" not in json.loads(f.read_text()):
            continue
        meta, a = container.read(f.with_suffix(".bin"))
        p, turn, v = meta["place"], np.radians(meta["place"]["yaw"]), a["v1"][:, :3].astype(float) * meta["unit"]
        e = p["x"] + v[:, 0] * np.cos(turn) + v[:, 2] * np.sin(turn)                            # turn about y: x' = x cos + z sin, z' = -x sin + z cos
        n = -(p["z"] - v[:, 0] * np.sin(turn) + v[:, 2] * np.cos(turn))
        yield np.column_stack([e, n, p["y"] + v[:, 1]])[a["i1"].reshape(-1, 3)]


@functools.lru_cache(None)
def models():
    """[(box e0, n0, e1, n1, corners [faces, 3, (e, n, altitude)])] of every placed model; steep faces, which have no area on the map, are left out"""
    out = []
    for t in placed():
        t = t[np.abs(area(t)) > 1e-3]
        if len(t):
            out.append((t[..., 0].min(), t[..., 1].min(), t[..., 0].max(), t[..., 1].max(), t))
    return out


def dots(t):
    """Points on faces, not more than FINE apart."""
    size = np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1)
    many = np.clip(np.ceil(size / FINE).astype(int), 1, 60)        # 60: a face of 40 m; larger ones have wider gaps
    out = []
    for m in np.unique(many):
        i, j = np.meshgrid(np.arange(m + 1), np.arange(m + 1))
        u, w = i[i + j <= m] / m, j[i + j <= m] / m
        out.append(np.einsum("kp,fkc->fpc", np.stack([1 - u - w, u, w]), t[many == m]).reshape(-1, 3))
    return np.concatenate(out)


def room(e, n, foot, high, wide):
    """For each tree the share of the radius `wide` of its crown that is free: 1 where no model reaches into the crown, 0 where one goes through its middle."""
    e, n, foot, high, wide = (np.asarray(x, float) for x in (e, n, foot, high, wide))
    out, trees = np.ones(len(e)), np.column_stack([e, n])
    for t in placed():
        p = dots(t)
        near = np.flatnonzero(((trees > p[:, :2].min(0) - wide.max()) & (trees < p[:, :2].max(0) + wide.max())).all(1))
        tree = cKDTree(p[:, :2]) if len(near) else None
        for i in near:
            q = p[tree.query_ball_point(trees[i], wide[i])]
            q = q[(q[:, 2] > foot[i] + LEAVES[0] * high[i]) & (q[:, 2] < foot[i] + LEAVES[1] * high[i])]
            if len(q):
                out[i] = min(out[i], np.hypot(*(q[:, :2] - trees[i]).T).min() / wide[i])
    return out


def area(t):
    """Twice the area of the faces on the map, with its sign."""
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    return (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])


def inside(e, n, foot, top):
    """bool for each thing: does a face of a model lie more than STEP above its foot and below its top?  All in metres, heights as altitudes."""
    e, n, foot, top = (np.broadcast_to(np.asarray(x, float), np.shape(e)) for x in (e, n, foot, top))
    out = np.zeros(len(e), bool)
    for e0, n0, e1, n1, t in models():
        for i in np.flatnonzero((e > e0) & (e < e1) & (n > n0) & (n < n1) & ~out):
            near = t[(t[..., 0].min(1) <= e[i]) & (t[..., 0].max(1) >= e[i]) & (t[..., 1].min(1) <= n[i]) & (t[..., 1].max(1) >= n[i])]
            a, b, c = near[:, 0], near[:, 1], near[:, 2]
            u = ((b[:, 1] - c[:, 1]) * (e[i] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (n[i] - c[:, 1])) / area(near)
            w = ((c[:, 1] - a[:, 1]) * (e[i] - c[:, 0]) + (a[:, 0] - c[:, 0]) * (n[i] - c[:, 1])) / area(near)
            on = (u >= 0) & (w >= 0) & (u + w <= 1)
            z = (u * a[:, 2] + w * b[:, 2] + (1 - u - w) * c[:, 2])[on]
            out[i] = ((z > foot[i] + STEP) & (z < top[i])).any()
    return out


NARROW = 1.0                                                        # m: strips narrower than this between a model and the outline of the old building stay as they are
EAVES = 1.5                                                         # m by which a yard reaches under its edge on the map, which is the eaves of the model; the wall stands further back
STAND = 0.5                                                         # m: on a narrower strip under a wall nobody can stand, but the skater was set down there, inside the building (Széchenyi Bath)
SMALL = 0.1                                                         # m2 on the map: smaller faces are details that cover nothing alone
UNDER = 3.0                                                         # m: so far the ground goes on under the edge of a model
OWN = (-3.0, 0.35)                                                  # m above the ground: what a model has between these heights is its own floor; what lies deeper is another storey, such as the stairs below the Fisherman's Bastion
TREAD = 0.02                                                        # m2 on the map: the smallest piece of such a floor
SLIVER = 0.04                                                       # m: narrower strips are left out
KNEE = 0.7                                                          # m above the ground: there the walls of a model are looked for
NARROWEST = 0.5                                                     # m: a narrower opening between two walls lets nobody through
BEHIND = 0.3                                                        # m by which the ground reaches under a wall


@functools.lru_cache(None)
def _replaced():
    """-> outlines of the replaced buildings, faces of the models as polygons of the map, tree of these faces"""
    gone = pack_buildings.replaced()
    with open(common.BUILD / "buildings.pkl", "rb") as f:
        old = [b["poly"] for b in pickle.load(f) if b["zone"] == "core" and (b["id"] in gone or b["id"].split("/")[0] in gone)]
    faces = [t[np.abs(area(t)) > 2 * SMALL][..., :2] for *_, t in models()]
    faces = shapely.polygons(np.concatenate(faces)) if faces else np.array([], object)          # none in the invented street of test_street.py
    return np.array(old, object), faces, shapely.STRtree(faces)


def _gone(box):
    """Outlines of the replaced buildings in a box, joined: a yard can lie across the parts of a building."""
    old = _replaced()[0]
    return shapely.get_parts(shapely.intersection(shapely.union_all(old[shapely.intersects(old, box)], grid_size=0.01), box))


def _areas(x):
    """The polygons of an overlay, without the lines and points where two things only touch"""
    return shapely.MultiPolygon([p for p in shapely.get_parts(x) if p.geom_type == "Polygon"])


@functools.lru_cache(None)
def _floors(height):
    """-> what the models have near the level of the ground, as polygons of the map, and a tree of them.  height: function of e and n"""
    t = np.concatenate([np.zeros((0, 3, 3)), *(t[np.abs(area(t)) > 2 * TREAD] for *_, t in models())])
    over = t[..., 2].mean(1) - height(*t[..., :2].mean(1).T)        # the middle of a face: the foot of a leaning wall (the Bálna) is no floor
    faces = shapely.polygons(t[(over > OWN[0]) & (over < OWN[1])][..., :2])
    return faces, shapely.STRtree(faces)


@functools.lru_cache(None)
def _walls(height):
    """-> where the walls of the models stand KNEE above the ground, as lines of the map, and a tree of them.  height: function of e and n"""
    lines = []
    for t in placed():
        a = t[..., 2] - height(*t[..., :2].mean(1).T)[:, None] - KNEE
        k = (a.min(1) < 0) & (a.max(1) > 0)
        p, q, a, b = t[k], np.roll(t[k], -1, 1), a[k], np.roll(a[k], -1, 1)
        hit = (a > 0) != (b > 0)                                    # two sides of each of these faces
        lines.append((p[hit] + (q[hit] - p[hit]) * (a[hit] / (a[hit] - b[hit]))[:, None])[:, :2].reshape(-1, 2, 2))
    lines = shapely.linestrings(np.concatenate([np.zeros((0, 2, 2)), *lines]))
    return lines, shapely.STRtree(lines)


def _open(g, beside, walls):
    """The part of the outline g that one gets to from the ground beside it without going through a wall.  Behind the walls nobody sees it, and the skater was set down there, inside the building."""
    free = shapely.get_parts(_areas(shapely.difference(shapely.union_all([g, *beside], grid_size=0.01), walls)))
    free = free[shapely.area(shapely.intersection(free, shapely.union_all(beside))) > SMALL]
    return _areas(shapely.intersection(shapely.union_all(free).buffer(NARROWEST / 2 + BEHIND, join_style="mitre", mitre_limit=2).simplify(SLIVER), g))


def edges(box, ground, land, height):
    """[(polygon, number of the polygon in "ground" that goes on there)]: the street under the edge of the models in a box.  land: False for the polygons of "ground" that are water and do not go on.
    On the map a building ends where its eaves do, and the walls of the model stand further back or follow another line.  Nothing lay between both: along many walls one saw the sky through a strip up to
    1.6 m wide, and the stairs far below through the pavement in front of the Fisherman's Bastion.  A cornice or a balcony covers nothing here, because one looks under it.  The walls are the end: see _open."""
    own, (floors, tree), (lines, near_wall), out = np.array(packlib.landmark_ground("cut"), object), _floors(height), _walls(height), []
    for g in _gone(box):
        near = np.flatnonzero(land & shapely.dwithin(ground, g, SLIVER))
        if not len(near):
            continue
        beside = np.array([_areas(x) for x in shapely.intersection(ground[near], g.buffer(UNDER + 1))], object)
        free = _open(g, beside, shapely.union_all(shapely.buffer(lines[near_wall.query(g.buffer(UNDER), predicate="intersects")], NARROWEST / 2, quad_segs=2)))
        on = [_areas(x) for x in shapely.intersection(shapely.buffer(beside, UNDER, join_style="mitre", mitre_limit=2), free)]
        full = _areas(shapely.union_all([*ground[shapely.intersects(ground, g)], *own[shapely.intersects(own, g)], *floors[tree.query(g, predicate="intersects")]], grid_size=0.01))
        for k in np.argsort(-shapely.area(on)):                     # where two meet, the larger one goes first
            left = _areas(shapely.difference(on[k], full, grid_size=0.01))
            out += [(x, near[k]) for x in shapely.get_parts(left) if x.area > SMALL and not x.buffer(-SLIVER / 2).is_empty]
            full = _areas(shapely.union(full, left, grid_size=0.01))
        for x in shapely.get_parts(_areas(shapely.difference(free, full, grid_size=0.01))):                                          # deep porches and passages: what lies next to them goes on
            if x.area > SMALL and not x.buffer(-SLIVER / 2).is_empty:
                out.append((x, near[shapely.distance(beside, x).argmin()]))
    return out


def bare(box, ground):
    """[polygon]: places in a box that a replaced building covered and neither its model nor the polygons "ground" do, such as a courtyard that the map had filled in.
    The ground step leaves a hole under every building; there one would see the sky below one's feet."""
    _, faces, tree = _replaced()
    own, out = np.array(packlib.landmark_ground("cut"), object), []            # where a model brings its own floor
    for g in _gone(box):
        laid = shapely.union_all([*ground[shapely.intersects(ground, g)], *own[shapely.intersects(own, g)]], grid_size=0.01)
        open_ = shapely.difference(g, shapely.union_all([laid, *faces[tree.query(g, predicate="intersects")]], grid_size=0.01))
        open_ = open_.buffer(-NARROW / 2, join_style="mitre").buffer(NARROW / 2 + EAVES, join_style="mitre")
        left = shapely.difference(shapely.intersection(open_, g), laid)
        out += [x for x in shapely.get_parts(left) if x.geom_type == "Polygon" and x.area > NARROW and not x.buffer(-STAND / 2).is_empty]
    return out
