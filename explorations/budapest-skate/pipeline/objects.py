"""Everything that stands in the streets and parks of the core: BUILD/objects.pkl. See docs/sources/objects.md.

    python objects.py          run every step whose result is missing or out of date, then write objects.pkl
    python objects.py all      run every step again (the canopy map is only downloaded when it is missing)
    python objects.py join     only put the finished parts together

Content of the file: a dict of numpy record arrays, one for each kind of thing, the lists `forest` and `street_name`, and
`meta` with the meaning of all codes. In every array `dir` is a compass bearing in degrees (0 north, 90 east). Inside the
steps angles are radians, counter-clockwise from east; they are turned here and nowhere else.
"""
import datetime
import pickle
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import shapely

import common as C
import objects_area
import objects_canopy
import objects_crowns
import objects_fronts
import objects_furniture as F
import objects_kerbs
import objects_lamps as L
import objects_names as N
import objects_osm
import objects_parking as P
import objects_places as S
import objects_species
import objects_streets as T
import objects_traffic as R
import objects_trees as E
import objects_wires as W

OUT = C.BUILD / "objects.pkl"

# In the order in which they build on each other: module, its result
STEPS = [
    ("objects_fetch", objects_canopy.CANOPY_DIR), ("objects_osm", objects_osm.CACHE / "osm_areas.pkl"), ("objects_crowns", objects_crowns.CROWN_FILE),
    ("objects_streets", T.CACHE_FILE), ("objects_kerbs", objects_kerbs.CACHE_FILE), ("objects_fronts", objects_fronts.CACHE_FILE),
    ("objects_trees", E.OUT), ("objects_lamps", L.OUT), ("objects_traffic", R.OUT), ("objects_wires", W.OUT), ("objects_furniture", F.OUT),
    ("objects_places", S.OUT), ("objects_parking", P.OUT), ("objects_names", N.OUT),
]
NOT_DOWNLOADED_AGAIN = ("objects_fetch",)
OUTSIDE = {"objects_osm": (C.OSM,), "objects_streets": (T.GROUND, T.BUILDINGS)}      # files made by others

MAPPED = {0: "mapped", 1: "by rule"}


def names(table):
    """Codes to names, from a dict name -> code or a sequence of names."""
    return {v: k for k, v in table.items()} if isinstance(table, dict) else dict(enumerate(table))


def codes():
    """What the numbers in the arrays mean: array -> field -> code -> name."""
    c = {
        "tree": {"species": {v[0]: dict(zip(("latin", "hungarian", "english", "leaf", "shape", "height", "crown_ratio"), v[1:]), key=k)
                             for k, v in objects_species.SPECIES.items()},
                 "source": names(E.SOURCES), "place": names(objects_area.PLACES)},
        "lamp": {"kind": names(L.KINDS), "tint": names(L.TINTS)},
        "signal": {"kind": names(R.SIGNAL_KINDS)}, "crossing": {"kind": names(R.CROSSING_KINDS)}, "sign": {"kind": names(R.SIGN_KINDS)},
        "stop": {"kind": names(R.STOP_KINDS)}, "shelter": {"kind": names(R.SHELTER_KINDS)},
        "mast": {"kind": names(W.MAST_KINDS)}, "span": {"kind": names(W.SPAN_KINDS)}, "statue": {"kind": names(F.STATUE_KINDS)},
        "parked_car": {"kind": names(P.TYPES), "color": names(P.COLORS), "stands": names(P.STANDS), "source": names(P.SOURCES)},
        "shop": {"kind": names(S.KIND_CODE)}, "kiosk": {"kind": names(S.KIND_CODE)}, "table": {"color": names(S.UMBRELLAS)},
        "door": {"kind": {0: "main", 1: "side", 2: "shop", 3: "service", 4: "garage"}},
        "nameplate": {"mount": names(N.MOUNTS)}, "place_name": {"kind": names(N.NAME_KINDS)}, "metro_door": {"kind": {0: "stairs", 1: "lift"}},
    }
    for group, kinds in F.KINDS.items():
        c[group] = {"kind": names(kinds)}
    return c


def newest(paths):
    return max((p.stat().st_mtime for p in paths if p.exists()), default=0.0)


def run(again):
    """Runs the steps that are out of date and everything after the first of them. A result is out of date when its script,
    a file made by others or the result of an earlier step is newer."""
    here = Path(__file__).parent
    stale, earlier = False, []
    for name, result in STEPS:
        source = here / f"{name}.py"
        if name in NOT_DOWNLOADED_AGAIN:
            stale_here = not result.exists()
        else:
            made = result.stat().st_mtime if result.exists() else 0.0
            stale = stale or again or made < newest((source, *OUTSIDE.get(name, ()), *earlier))
            stale_here = stale
            earlier.append(result)
        if stale_here:
            print(f"== {name}", flush=True)
            subprocess.run([sys.executable, str(source)], check=True, cwd=here)


def bearing(a):
    """A copy with `dir` as compass bearing in degrees."""
    if a.dtype.names is None or "dir" not in a.dtype.names:
        return a
    a = a.copy()
    a["dir"] = (90.0 - np.degrees(a["dir"].astype(float))) % 360.0
    return a


def out_of_houses(tree):
    """Trees without those that stand in a house. After a full run there are none; when only buildings.pkl has changed
    since the trees were placed, this keeps the file right without placing 600,000 trees again."""
    inside = np.zeros(len(tree), bool)
    inside[shapely.STRtree(T.houses()).query(shapely.points(tree["e"], tree["n"]), predicate="within")[0]] = True
    if inside.any():
        print(f"{int(inside.sum())} trees stand in houses that were not known when the trees were placed, and are left out")
    return tree[~inside]


def join():
    d, inputs = {}, {}
    for path in (E.OUT, L.OUT, R.OUT, W.OUT, F.OUT, S.OUT, P.OUT, N.OUT):
        with open(path, "rb") as f:
            part = pickle.load(f)
        d |= {L.OUT: {"lamp": part}, P.OUT: {"parked_car": part}}.get(path) or part
    inputs["ground and houses"] = d.pop("road_source")
    evidence = d.pop("evidence")
    d["tree"] = out_of_houses(d["tree"])
    for k, v in d.items():
        if isinstance(v, np.ndarray):
            d[k] = bearing(v)
            for field in ("e", "n"):
                if field in (v.dtype.names or ()) and not np.isfinite(v[field]).all():
                    raise ValueError(f"{k}: a thing without a place")
    d["meta"] = {"made": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "inputs": inputs, "codes": codes(),
                 "source": MAPPED, "car_size": {k: v[:3] for k, v in P.TYPES.items()}, "species_evidence": evidence,
                 "dir": "compass bearing in degrees, 0 north, 90 east; nan where unknown"}
    tmp = OUT.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        pickle.dump(d, f, protocol=5)
    tmp.rename(OUT)
    print(f"{OUT}: {OUT.stat().st_size / 1e6:.1f} MB")
    print(", ".join(f"{k} {len(v)}" for k, v in d.items() if k != "meta"))


if __name__ == "__main__":
    t0 = time.time()
    what = sys.argv[1:] or ["update"]
    if what[0] not in ("update", "all", "join"):
        sys.exit(__doc__)
    if what[0] != "join":
        run(what[0] == "all")
    join()
    print(f"{time.time() - t0:.0f} s")
