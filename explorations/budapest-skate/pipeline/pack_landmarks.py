"""Stage 2, landmarks: the models written by kit.export (web/data/landmarks) -> the files that the game loads, in BUILD/web/sights/.

far.bin           the list of all models with their places and materials, and the coarse level (2) of each: loaded at the start
index.json        the same list for tools and tests; the game does not load it
<name>.bin        level 1 and the collision mesh: loaded about a kilometre away
<name>_0.bin      level 0: loaded some hundred metres away

    python pack_landmarks.py [all | name ...]

Writes the files of the models that have none yet or changed since, and of those that are named. index.json and far.bin are always written.
"""
import json
import sys
from multiprocessing import Pool

import numpy as np

import common
import container
import meshcode
import packlib as P

FROM, OUT = common.DATA / "landmarks", P.BUILD / "web/sights"


LIGHT = 8                                                          # of 255: steps of the sky visibility and of the floodlight of a corner


def trimmed(v, i):
    """Corners [n, 8] that are in use, with their light in steps of LIGHT, and corner numbers of the triangles"""
    v, i = v.reshape(-1, 8).copy(), i.reshape(-1).astype(np.uint32)
    used = np.unique(i)
    v, i = v[used], np.searchsorted(used, i)
    b = v[:, 6:].copy().view(np.uint8).reshape(-1, 4)              # material, sky, floodlight, lamp
    b[:, 1:3] = np.minimum((b[:, 1:3].astype(int) + LIGHT // 2) // LIGHT * LIGHT, 255)
    v[:, 6:] = b.reshape(-1).view(v.dtype).reshape(-1, 2)
    return v, i.astype(np.uint16 if len(v) < 65536 else np.uint32)


def coded(v, i, index):
    """The same as one mesh for the file."""
    v, i = trimmed(v, i)
    return container.Mesh(v, i, [[0, len(v), 0, len(i)]], index, "model", 3)


def small(name):
    """Writes the files of one model again. -> bytes of <name>.bin, bytes of <name>_0.bin"""
    meta, a = container.read(FROM / f"{name}.bin")
    near, far = {"v0": coded(a["v0"], a["i0"], "i0")}, {"v1": coded(a["v1"], a["i1"], "i1")}
    if "cv" in a:
        c = a["cv"].reshape(-1, 3)
        cv, ci, starts = meshcode.order(c, a["ci"].reshape(-1).astype(np.uint32), [[0, len(c), 0, a["ci"].size]])
        far["cv"], far["ci"] = (cv, "steps"), (ci.astype(np.uint16) if len(cv) < 65536 else ci, "walk", starts)
    return container.write(OUT / f"{name}.bin", {}, far)[0], container.write(OUT / f"{name}_0.bin", {}, near)[0]


def old(name):
    files = [OUT / f"{name}.bin", OUT / f"{name}_0.bin"]
    return not all(f.exists() and f.stat().st_mtime > (FROM / f"{name}.bin").stat().st_mtime for f in files)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    names = sorted(p.stem for p in FROM.glob("*.json") if p.stem != "index")
    index, table, vs, is_, nv, ni = [], [], [], [], 0, 0
    for name in list(names):
        meta, a = container.read(FROM / f"{name}.bin")
        if "place" not in meta:
            names.remove(name)
            continue
        v, i = trimmed(a["v2"], a["i2"])
        table.append({"v": nv, "nv": len(v), "i": ni, "ni": len(i)})
        vs.append(v); is_.append(i); nv += len(v); ni += len(i)
        index.append({k: meta[k] for k in ("name", "unit", "palette", "min", "max", "place", "info", "lods")})
        if meta["lods"][2]["triangles"] > 6000:
            print(f"warning: {name} has {meta['lods'][2]['triangles']} triangles in its coarse level")
    named = set(sys.argv[1:]) - {"all"}
    if named - set(names):
        raise SystemExit(f"no such model: {', '.join(named - set(names))}")
    todo = [n for n in names if "all" in sys.argv[1:] or n in named or old(n)]
    with Pool(3) as pool:
        sizes = dict(zip(todo, pool.map(small, todo, chunksize=1)))
    if index:                                                      # a city without landmarks is valid while they are being made
        arrays = {"v": container.Mesh(np.concatenate(vs), np.concatenate(is_).astype(np.uint32), [[t["v"], t["nv"], t["i"], t["ni"]] for t in table], "i", "model", 3)}
    else:
        arrays = {"v": np.zeros((0, 8), np.int16), "i": np.zeros(0, np.uint32)}
    size, _ = container.write(OUT / "far.bin", {"list": [{**x, **t} for x, t in zip(index, table)]}, arrays)
    (OUT / "index.json").write_text(json.dumps({"list": index}, separators=(",", ":")))
    print(f"{len(index)} landmarks, coarse level of all: {ni // 3} triangles, {size / 1024:.0f} KB; {len(todo)} written: level 1 {sum(a for a, _ in sizes.values()) / 1e6:.1f} MB, level 0 {sum(b for _, b in sizes.values()) / 1e6:.1f} MB, "
          f"largest {', '.join(f'{n} {sum(sizes[n]) / 1e6:.2f}' for n in sorted(sizes, key=lambda n: -sum(sizes[n]))[:6])}")


if __name__ == "__main__":
    main()
