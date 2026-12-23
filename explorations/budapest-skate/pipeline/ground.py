"""Build BUILD/ground.pkl, the ground partition of the city and the lines on it. See docs/sources/ground.md.

    python ground.py             run every step whose result is missing, then all regions, then write ground.pkl
    python ground.py --steps     only the steps before the regions
    python ground.py --part i m  only every m-th region, beginning with number i (for several processes side by side)
    python ground.py --join      only put the finished regions together
Delete BUILD/ground_cache to start again from the raw data. A finished region is used again as long as its sources, its
lines and VERSION are the same.
"""
import hashlib
import pickle
import subprocess
import sys
import time
import traceback
from functools import lru_cache

import numpy as np
import shapely

import ground_decks
import ground_green
import ground_lines
import ground_partition
import ground_sources
from common import BUILD, regions
from ground_net import CACHE
from ground_sources import CLASSES

VERSION = 1                       # raise it when a change of ground_partition.py or ground_lines.finish calls for new regions
PART = CACHE / "part"
OUT = BUILD / "ground.pkl"
# step -> file that it leaves behind, in the order in which they build on each other
STEPS = [("ground_osm", CACHE / "osm" / "node.pkl"), ("ground_green", ground_green.OUT), ("ground_net", CACHE / "net.pkl"),
         ("ground_roads", CACHE / "roads.pkl"), ("ground_sources", CACHE / "src" / "0_0.pkl"),
         ("ground_lines", CACHE / "lines" / "0_0.pkl"), ("ground_decks", CACHE / "decks.pkl")]


def steps():
    """Run the missing steps, and everything after the first one that had to run."""
    stale = False
    for name, result in STEPS:
        if stale or not result.exists():
            print("==", name, flush=True)
            subprocess.run([sys.executable, str(ground_green.__file__).replace("ground_green", name)], check=True)
            stale = name != "ground_green"
    return stale


def stamp(rx, rn):
    """Checksum of all that a region is made from; it is the first line of its file. The order and the numbers of the
    houses do not count, they change whenever the buildings are made again."""
    d = ground_sources.load_region(rx, rn)
    h = hashlib.sha1(str(VERSION).encode())
    h.update(b"".join(shapely.to_wkb(d["g"])))
    h.update(repr([d[k].tolist() for k in ("cls", "surf", "lift", "prio", "use")]).encode())
    h.update(b"".join(sorted(w + k.encode() for w, k in zip(shapely.to_wkb(d["house"]), d["house_kind"]))))
    h.update(b"".join(name.encode() + shapely.to_wkb(g) for name, g in d["zone"]))
    h.update((ground_lines.LINES / f"{rx}_{rn}.pkl").read_bytes())
    return h.hexdigest().encode() + b"\n"


def is_current(rx, rn):
    path = PART / f"{rx}_{rn}.pkl"
    if not path.exists():
        return False
    with open(path, "rb") as f:
        return f.readline() == stamp(rx, rn)


def region(rx, rn, fresh=False):
    """One finished region, from the cache when it is there."""
    path = PART / f"{rx}_{rn}.pkl"
    if fresh or not is_current(rx, rn):
        PART.mkdir(parents=True, exist_ok=True)
        mark = stamp(rx, rn)
        save(path, make_region(rx, rn), mark)
    with open(path, "rb") as f:
        f.readline()
        r = pickle.load(f)
    r.update(_bridges(ground_lines.region_box(rx, rn)))
    return r


def save(path, data, first_line=b""):
    """Write under another name first, so that an interrupted run leaves no half file."""
    half = path.with_suffix(".half")
    with open(half, "wb") as f:
        f.write(first_line)
        pickle.dump(data, f, protocol=5)
    half.rename(path)


def make_region(rx, rn):
    sources = ground_sources.load_region(rx, rn)
    polys, key, info = ground_partition.partition(rx, rn, _ndvi(), sources)
    polys = shapely.orient_polygons(polys)
    out = {"poly": {}, "attr": {}, "poly_outside": {}, "attr_outside": {}}
    for g, (c, s, l, place) in zip(polys, key):
        tail = "" if place == ground_partition.CORE else "_outside"
        out["poly" + tail].setdefault(CLASSES[c], []).append(g)
        out["attr" + tail].setdefault(CLASSES[c], []).append((s, l))
    cls = np.array([CLASSES[k[0]] for k in key], object)
    out.update(ground_lines.finish(rx, rn, polys, cls, np.array([k[2] for k in key]), sources["house"]))
    out["info"] = info
    return out


@lru_cache(maxsize=1)
def _ndvi():
    return ground_green.load()


@lru_cache(maxsize=1)
def _decks():
    d = ground_decks.load()
    return (d["deck"], shapely.point_on_surface(np.array([x["outline"] for x in d["deck"]], object)),
            d["under"], shapely.points([x["line"][len(x["line"]) // 2] for x in d["under"]]))


def _bridges(box):
    """Bridges and tunnels, each with the region that holds its middle."""
    deck, deck_at, under, under_at = _decks()
    return {"deck": [deck[i] for i in np.flatnonzero(shapely.contains(box, deck_at))],
            "under": [under[i] for i in np.flatnonzero(shapely.contains(box, under_at))]}


def join():
    """BUILD/ground.pkl: the regions under their numbers (rx, rn), and once more all polygons of the core by class,
    as the contract has it. The polygons are the same objects, so they are stored only once."""
    todo = [r for r in regions() if not is_current(*r)]
    if todo:
        raise SystemExit(f"{len(todo)} regions are missing or out of date, for example {todo[:5]}")
    ground = {r: region(*r) for r in regions()}
    classes, note = {c: [] for c in CLASSES}, {}
    for r in ground.values():
        for c, polys in r["poly"].items():
            for g, (surface, lift) in zip(polys, r["attr"][c]):
                classes[c].append((g, note.setdefault((surface, lift), {"surface": surface, "lift": lift})))
    save(OUT, {**{c: v for c, v in classes.items() if v}, **ground})
    print(OUT, f"{OUT.stat().st_size / 1e6:.0f} MB, {len(ground)} regions, {sum(map(len, classes.values()))} polygons")


def main(args):
    if args[:1] == ["--join"]:
        return join()
    first, every = (int(args[1]), int(args[2])) if args[:1] == ["--part"] else (0, 1)
    if args[:1] != ["--part"]:
        steps()
    if args[:1] == ["--steps"]:
        return
    todo = sorted(regions(), key=lambda r: np.hypot(r[0] + 0.5, r[1] + 0.5))[first::every]        # the centre first
    failed = []
    for i, r in enumerate(todo):
        if not is_current(*r):
            t = time.time()
            try:
                info = region(*r)["info"]
            except (RuntimeError, shapely.errors.GEOSException):       # go on, so that one run shows all bad regions
                traceback.print_exc()
                failed.append(r)
                continue
            print(f"{i + 1}/{len(todo)} {r} {time.time() - t:.1f} s {info}", flush=True)
    if failed:
        raise SystemExit(f"{len(failed)} regions failed: {failed}")
    if args[:1] != ["--part"]:
        join()


if __name__ == "__main__":
    main(sys.argv[1:])
