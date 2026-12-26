"""Which things of the city stand inside a landmark model: a lamp in the steps of the basilica, a tree in a nave, a parked car in the porch of the opera.

The maps know these places only as open ground.  The areas "cut" of the models and the outlines of the replaced buildings do not cover porches, ramps, terraces and
later extensions, so the model itself is asked: a thing goes when one of its faces lies between the foot and the top of the thing.
"""
import functools
import json
import pickle

import numpy as np
import shapely

import common
import container
import pack_buildings

STEP = 0.4                                                          # m: the floor of a model may lie this much above the ground on which a thing stands
CROWN = 0.8                                                         # a branch may touch a roof: only this share of a tree counts


@functools.lru_cache(None)
def models():
    """[(box e0, n0, e1, n1, corners [faces, 3, (e, n, altitude)])] of the second level of every placed model; steep faces, which have no area on the map, are left out"""
    out = []
    for f in sorted((common.DATA / "landmarks").glob("*.json")):
        if "place" not in json.loads(f.read_text()):
            continue
        meta, a = container.read(f.with_suffix(".bin"))
        p, turn, v = meta["place"], np.radians(meta["place"]["yaw"]), a["v1"][:, :3].astype(float) * meta["unit"]
        e = p["x"] + v[:, 0] * np.cos(turn) + v[:, 2] * np.sin(turn)                            # turn about y: x' = x cos + z sin, z' = -x sin + z cos
        n = -(p["z"] - v[:, 0] * np.sin(turn) + v[:, 2] * np.cos(turn))
        t = np.column_stack([e, n, p["y"] + v[:, 1]])[a["i1"].reshape(-1, 3)]
        t = t[np.abs(area(t)) > 1e-3]
        if len(t):
            out.append((t[..., 0].min(), t[..., 1].min(), t[..., 0].max(), t[..., 1].max(), t))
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
SMALL = 0.1                                                         # m2 on the map: smaller faces are details that cover nothing alone


@functools.lru_cache(None)
def _replaced():
    """-> outlines of the replaced buildings, faces of the models as polygons of the map, tree of these faces"""
    gone = pack_buildings.replaced()
    with open(common.BUILD / "buildings.pkl", "rb") as f:
        old = [b["poly"] for b in pickle.load(f) if b["zone"] == "core" and (b["id"] in gone or b["id"].split("/")[0] in gone)]
    faces = shapely.polygons(np.concatenate([t[np.abs(area(t)) > 2 * SMALL][..., :2] for *_, t in models()]))
    return np.array(old, object), faces, shapely.STRtree(faces)


def bare(box, ground):
    """[polygon]: places in a box that a replaced building covered and neither its model nor the polygons "ground" do, such as a courtyard that the map had filled in.
    The ground step leaves a hole under every building; there one would see the sky below one's feet."""
    old, faces, tree = _replaced()
    out = []
    for g in shapely.get_parts(shapely.intersection(shapely.union_all(old[shapely.intersects(old, box)], grid_size=0.01), box)):       # joined: a yard can lie across the parts of a building
        laid = shapely.union_all(ground[shapely.intersects(ground, g)], grid_size=0.01)
        open_ = shapely.difference(g, shapely.union_all([laid, *faces[tree.query(g, predicate="intersects")]], grid_size=0.01))
        open_ = open_.buffer(-NARROW / 2, join_style="mitre").buffer(NARROW / 2 + EAVES, join_style="mitre")
        out += [x for x in shapely.get_parts(shapely.difference(shapely.intersection(open_, g), laid)) if x.geom_type == "Polygon" and x.area > NARROW]
    return out
