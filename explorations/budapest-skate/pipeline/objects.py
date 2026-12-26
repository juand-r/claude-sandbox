"""Everything that stands in the streets and parks of the core: BUILD/objects.pkl. See docs/sources/objects.md.

    python objects.py          run every step whose result is missing or out of date, then write objects.pkl. Steps that do
                               not need each other run side by side. What they say is kept in objects_cache/log
    python objects.py keep     the same, but keep the street layers although ground.pkl or buildings.pkl is newer: for after
                               a small repair of these files
    python objects.py all      run every step again (the canopy map is only downloaded when it is missing)
    python objects.py join     only put the finished parts together

Content of the file: a dict of numpy record arrays, one for each kind of thing, the lists `forest` and `street_name`, and
`meta` with the meaning of all codes. In every array `dir` is a compass bearing in degrees (0 north, 90 east). Inside the
steps angles are radians, counter-clockwise from east; they are turned here and nowhere else.
"""
import datetime
import pickle
import signal
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import shapely

import common as C
import objects_area
import objects_by_hand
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

# module -> its result, the modules whose results it reads
STEPS = {
    "objects_fetch": (objects_canopy.CANOPY_DIR, ()),
    "objects_osm": (objects_osm.CACHE / "osm_areas.pkl", ()),
    "objects_crowns": (objects_crowns.CROWN_FILE, ("objects_fetch", "objects_osm")),
    "objects_streets": (T.CACHE_FILE, ("objects_osm",)),
    "objects_kerbs": (objects_kerbs.CACHE_FILE, ("objects_streets",)),
    "objects_fronts": (objects_fronts.CACHE_FILE, ("objects_streets",)),
    "objects_trees": (E.OUT, ("objects_streets", "objects_crowns")),
    "objects_lamps": (L.OUT, ("objects_kerbs", "objects_trees")),
    "objects_traffic": (R.OUT, ("objects_kerbs", "objects_trees")),
    "objects_wires": (W.OUT, ("objects_lamps",)),
    "objects_furniture": (F.OUT, ("objects_fronts", "objects_traffic", "objects_wires")),
    "objects_places": (S.OUT, ("objects_furniture",)),
    "objects_parking": (P.OUT, ("objects_places",)),
    "objects_names": (N.OUT, ("objects_places",)),
}
ONLY_WHEN_MISSING = ("objects_fetch",)                   # a download, the same every time
OUTSIDE = {"objects_osm": (C.OSM,), "objects_streets": (T.GROUND, T.BUILDINGS)}      # files made by others
LOGS = objects_osm.CACHE / "log"
MOST_AT_ONCE = 3          # steps that run side by side
ROOM = 4.5                # GB of memory that must be free for one more step; the largest one takes 2.4 GB
WARM_UP = 40.0            # seconds until a step has taken most of its memory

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


def out_of_date(again, keep=False):
    """The steps that have to run. A result is out of date when its script, a file made by others or the result of a step that it
    reads is newer, or when such a step has to run. keep: newer files made by others do not count."""
    here, todo = Path(__file__).parent, []
    for name, (result, needs) in STEPS.items():
        if name in ONLY_WHEN_MISSING:
            old = not result.exists()
        else:
            sources = (here / f"{name}.py", *(() if keep else OUTSIDE.get(name, ())), *(STEPS[k][0] for k in needs))
            old = again or not result.exists() or result.stat().st_mtime < newest(sources) or any(k in todo for k in needs)
        if old:
            todo.append(name)
    return todo


def free_memory():
    """GB that programs can still take."""
    text = Path("/proc/meminfo").read_text()
    return int(text.split("MemAvailable:")[1].split()[0]) / 1e6


def run(again, keep=False):
    """Runs the steps that are out of date, side by side where they do not need each other and there is memory for them."""
    todo, running = out_of_date(again, keep), {}
    print("steps to run:", ", ".join(todo) or "none", flush=True)
    LOGS.mkdir(parents=True, exist_ok=True)
    try:
        while todo or running:
            waits = set(todo) | set(running)
            for name in [k for k in todo if not waits & set(STEPS[k][1])]:
                warming = sum(time.time() - start < WARM_UP for _, start in running.values())
                if running and (len(running) >= MOST_AT_ONCE or free_memory() < ROOM * (1 + warming)):
                    break
                with open(LOGS / f"{name}.txt", "w") as log:
                    # Linux shares the processor between sessions, so steps in one session would only get one share together.
                    p = subprocess.Popen([sys.executable, "-u", f"{name}.py"], cwd=Path(__file__).parent, stdout=log,
                                         stderr=subprocess.STDOUT, start_new_session=True)
                running[name] = p, time.time()
                todo.remove(name)
                print(f"{time.strftime('%H:%M:%S')} {name} starts", flush=True)
            time.sleep(1)
            for name, (p, start) in list(running.items()):
                if p.poll() is None:
                    continue
                del running[name]
                text = (LOGS / f"{name}.txt").read_text().strip()
                if p.returncode:
                    raise RuntimeError(f"{name} failed with code {p.returncode}:\n{text[-3000:]}")
                print(f"{time.strftime('%H:%M:%S')} {name} is done after {time.time() - start:.0f} s\n{text}\n", flush=True)
    finally:                # also when this program is stopped: no step may go on alone
        for p, _ in running.values():
            p.terminate()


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
    objects_by_hand.change(d)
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
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("stopped"))
    t0 = time.time()
    what = sys.argv[1:] or ["update"]
    if what[0] not in ("update", "keep", "all", "join"):
        sys.exit(__doc__)
    if what[0] != "join":
        run(what[0] == "all", what[0] == "keep")
    join()
    print(f"{time.time() - t0:.0f} s")
