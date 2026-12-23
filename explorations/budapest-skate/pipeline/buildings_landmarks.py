"""Step 9 of the building model: which buildings belong to a well-known landmark.

The keys are those of landmarks_ref/sites.py (landmarks with a hand-made model, owner: landmarks_ref) and of KNOWN (other well-known
buildings, which the general city pipeline draws). The key is only information: which buildings a finished model replaces is written in
the model itself (docs/LANDMARK_KIT.md).
"""
import collections

import numpy as np
import osmium
import shapely
from shapely import STRtree

import common
from landmarks_ref import sites

INSIDE = 0.5             # share of a piece that must lie in the area of a landmark

# Other well-known buildings: key -> OSM ids. Ludwig Museum is a part of the Mupa building.
KNOWN = {
    "westend": ["w24000485"], "arkad": ["w76136941"], "allee": ["r10785083"], "mammut": ["w156980496", "w50847315"], "mom_park": ["w197546072"], "arena_mall": ["w25268421"],
    "corvin_plaza": ["w83180446"], "etele_plaza": ["w932642500"], "duna_plaza": ["w26836537"], "sugar": ["w69307107"], "savoya_park": ["w102022716"], "europeum": ["w308551954"],
    "elte_law": ["r15839", "w252018246"], "elte_btk": ["w35069971"], "ludwig": ["w35779030"], "duna_arena": ["w503447204"], "tuskecsarnok": ["w268559472", "w42816882"],
    "agora_tower": ["w689388449"], "nyugdijfolyosito": ["w114465303"], "police_headquarters": ["r9421714"], "europe_tower": ["w155440036"], "duna_tower": ["w159555865"],
    "novotel_tower": ["w170168546"], "expo_hotel": ["w192355320"], "schonherz": ["w776062316"], "mta_kutatohaz": ["w202338331"], "szava_utca_tower": ["w188139144"],
    "obuda_chimney": ["w462163803"], "svabhegy_water_tower": ["w317775604"], "tatai_water_tower": ["w123837132"], "uvaterv": ["w183435085"]}


def areas(ids):
    """Outlines of OSM ways and relations, buildings or not, in local metres."""
    wanted, out = set(ids), {}
    wkb = osmium.geom.WKBFactory()
    for o in osmium.FileProcessor(str(common.OSM)).with_areas():
        if o.is_area():
            i = ("w" if o.from_way() else "r") + str(o.orig_id())
            if i in wanted:
                out[i] = common.geom_to_local(shapely.from_wkb(bytes.fromhex(wkb.create_multipolygon(o))))
    return out


def keys(pieces):
    """Key of the landmark for every piece, None for most."""
    by_parent = collections.defaultdict(list)
    for k, p in enumerate(pieces):
        by_parent[p["parent"]].append(k)
    landmark = [None] * len(pieces)
    active = {key: v["main"] + v.get("also", []) for key, v in sites.SITES.items() if not v.get("keep")}
    outline = areas([i for ids in active.values() for i in ids])
    polys = np.array([p["poly"] for p in pieces], dtype=object)
    tree = STRtree(polys)
    empty = []
    for key, ids in active.items():
        members = {k for i in ids for k in by_parent.get(i, [])}
        for i in ids:
            if i in outline:
                near = tree.query(outline[i], predicate="intersects")
                share = shapely.area(shapely.intersection(polys[near], outline[i])) / shapely.area(polys[near])
                members |= set(near[share > INSIDE].tolist())
        for k in members:
            landmark[k] = landmark[k] or key
        if not members:
            empty.append(key)
    for key, ids in KNOWN.items():
        found = [k for i in ids for k in by_parent.get(i, [])]
        if not found:
            raise ValueError(f"no piece for {key} {ids}")
        for k in found:
            landmark[k] = landmark[k] or key
    print("landmarks without a building of their own:", ", ".join(empty))
    return landmark
