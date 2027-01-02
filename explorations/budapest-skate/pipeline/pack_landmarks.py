"""Stage 2, landmarks: the models written by kit.export (web/data/landmarks) -> the files that the game loads, in BUILD/web2/sights/.

far.bin           the list of all models with their places and materials, and the coarse level (2) of each: loaded at the start
index.json        the same list for tools and tests; the game does not load it
<name>.bin        level 1 and the collision mesh: loaded about a kilometre away
<name>_0.bin      level 0: loaded some hundred metres away
BUILD/pack/sights/<name>.bin   level 2 and the materials of each model, from which far.bin is joined

On the way the light of corners inside other parts is repaired (landmark_light.py) and the levels 1 and 2 get the colours that level 0 shows (landmark_colours.py).

    python pack_landmarks.py [all | name ...]

Writes the files of the models that have none yet or changed since, and of those that are named. index.json and far.bin are always written.
"""
import json
import sys
from multiprocessing import Pool

import numpy as np

import common
import container
import landmark_colours
import landmark_light
import landmark_thin
import meshcode
import packlib as P
from kit import windows

FROM, OUT, COARSE = common.DATA / "landmarks", P.WEB / "sights", P.PACK / "sights"


PROCESSES = 2
LIGHT = 8                                                          # of 255: steps of the sky visibility and of the floodlight of a corner

# Colour of the floodlight, where it is not the warm white of most buildings: "gold" are the old sodium lamps, "cold" is white.  Photographs in ref/landmarks, green over red and blue over red of the lit stone
# (linear light; warm white in the game: 0.72 and 0.4): parliament 12 0.48 0.08, fishermans_bastion 12 0.57 0.01, matthias_church 14 0.46 0.04, buda_castle 12 0.50 0.01, nyugati_station 04 0.64 0.06,
# great_market_hall 14 0.43 0.02, dohany_synagogue 13 0.44 0.07, academy_of_sciences 09 0.51 0.03, inner_city_church 11 1.16 1.18, elisabeth_bridge 11 0.87 0.67 (its paint is white).
# A material with the word cold (kit.py) stays cold in every building.
FLOODLIGHT = {**dict.fromkeys(("parliament", "fishermans_bastion", "matthias_church", "buda_castle", "nyugati_station", "great_market_hall", "dohany_synagogue", "academy_of_sciences"), "gold"), "inner_city_church": "cold", "elisabeth_bridge": "cold"}


def trimmed(v, i, palette):
    """Corners [n, 8] that are in use, with their light in steps of LIGHT, and corner numbers of the triangles"""
    v, i = v.reshape(-1, 8).copy(), i.reshape(-1).astype(np.uint32)
    used = np.unique(i)
    v, i = v[used], np.searchsorted(used, i)
    b = v[:, 6:].copy().view(np.uint8).reshape(-1, 4)              # material, sky, floodlight, lamp
    steps = lambda a: np.minimum((a.astype(int) + LIGHT // 2) // LIGHT * LIGHT, 255)
    b[:, 1] = steps(b[:, 1])
    lights = ~np.isin(b[:, 0] % landmark_thin.MARK, [k for k, p in enumerate(palette) if p.get("sized")])        # in a window this byte belongs to its size (kit/windows.py)
    b[lights, 2] = steps(b[lights, 2])
    v[:, 6:] = b.reshape(-1).view(v.dtype).reshape(-1, 2)
    return v, i.astype(np.uint16 if len(v) < 65536 else np.uint32)


def coded(v, i, index, palette):
    """The same as one mesh for the file."""
    v, i = trimmed(v, i, palette)
    return container.Mesh(v, i, [[0, len(v), 0, len(i)]], index, "model", 3)


def small(name):
    """Writes the files of one model again. -> bytes of <name>.bin, bytes of <name>_0.bin, repaired corners, [mean, worst difference of the colours before, mean, worst after] of level 1 and 2"""
    meta, a = container.read(FROM / f"{name}.bin")
    if not any(p.get("sized") for p in meta["palette"]):           # a file from before kit/windows.py
        corners, meta["palette"] = windows.measured([(a[f"v{q}"], a[f"i{q}"]) for q in (0, 1, 2)], meta["palette"], name)
        a.update({f"v{q}": v for q, v in enumerate(corners)})
    repaired = 0
    for q in (0, 1, 2):
        a[f"v{q}"], n = landmark_light.repaired(a[f"v{q}"], a[f"i{q}"], meta["unit"])
        repaired += n
    palette, corners, gaps = landmark_colours.matched(meta, a)
    if name in FLOODLIGHT:
        palette = [{**p, "flood": FLOODLIGHT[name]} for p in palette]
    if name in landmark_thin.MODELS:
        for q in landmark_thin.LEVELS:
            corners[q] = landmark_thin.marked(corners[q], a[f"i{q}"], meta["unit"], palette)[0]
    near, far = {"v0": coded(a["v0"], a["i0"], "i0", palette)}, {"v1": coded(corners[1], a["i1"], "i1", palette)}
    if "cv" in a:
        c = a["cv"].reshape(-1, 3)
        cv, ci, starts = meshcode.order(c, a["ci"].reshape(-1).astype(np.uint32), [[0, len(c), 0, a["ci"].size]])
        far["cv"], far["ci"] = (cv, "steps"), (ci.astype(np.uint16) if len(cv) < 65536 else ci, "walk", starts)
    v, i = trimmed(corners[2], a["i2"], palette)
    container.write(COARSE / f"{name}.bin", {"palette": palette}, {"v": v, "i": i})
    return container.write(OUT / f"{name}.bin", {}, far)[0], container.write(OUT / f"{name}_0.bin", {}, near)[0], repaired, gaps


def old(name):
    files = [OUT / f"{name}.bin", OUT / f"{name}_0.bin", COARSE / f"{name}.bin"]
    return not all(f.exists() and f.stat().st_mtime > (FROM / f"{name}.bin").stat().st_mtime for f in files)


def main():
    for d in (OUT, COARSE):
        d.mkdir(parents=True, exist_ok=True)
    metas = {p.stem: json.loads(p.read_text()) for p in sorted(FROM.glob("*.json")) if p.stem != "index"}
    names = [n for n, m in metas.items() if "place" in m]
    named = set(sys.argv[1:]) - {"all"}
    if named - set(names):
        raise SystemExit(f"no such model: {', '.join(named - set(names))}")
    todo = [n for n in names if "all" in sys.argv[1:] or n in named or old(n)]
    with Pool(PROCESSES) as pool:
        sizes = dict(zip(todo, pool.imap(small, todo)))
    index, table, vs, is_, nv, ni = [], [], [], [], 0, 0
    for name in names:
        far, a = container.read(COARSE / f"{name}.bin")
        v, i = a["v"].reshape(-1, 8), a["i"]
        table.append({"v": nv, "nv": len(v), "i": ni, "ni": len(i)})
        vs.append(v); is_.append(i); nv += len(v); ni += len(i)
        index.append({**{k: metas[name][k] for k in ("name", "unit", "min", "max", "place", "info", "lods")}, **far})
        if metas[name]["lods"][2]["triangles"] > 6000:
            print(f"warning: {name} has {metas[name]['lods'][2]['triangles']} triangles in its coarse level")
    for name, (_, _, repaired, gaps) in sizes.items():
        print(f"{name}: light of {repaired} corners repaired; " + "; ".join("colour of level {} off by {:.1f}, now {:.1f}{}".format(q, g[0], g[2], " (too much)" if g[2] > landmark_colours.LIMIT else "") for q, g in gaps.items()))
    if index:                                                      # a city without landmarks is valid while they are being made
        arrays = {"v": container.Mesh(np.concatenate(vs), np.concatenate(is_).astype(np.uint32), [[t["v"], t["nv"], t["i"], t["ni"]] for t in table], "i", "model", 3)}
    else:
        arrays = {"v": np.zeros((0, 8), np.int16), "i": np.zeros(0, np.uint32)}
    size, _ = container.write(OUT / "far.bin", {"list": [{**x, **t} for x, t in zip(index, table)]}, arrays)
    (OUT / "index.json").write_text(json.dumps({"list": index}, separators=(",", ":")))
    print(f"{len(index)} landmarks, coarse level of all: {ni // 3} triangles, {size / 1024:.0f} KB; {len(todo)} written: level 1 {sum(s[0] for s in sizes.values()) / 1e6:.1f} MB, level 0 {sum(s[1] for s in sizes.values()) / 1e6:.1f} MB, "
          f"largest {', '.join(f'{n} {sum(sizes[n][:2]) / 1e6:.2f}' for n in sorted(sizes, key=lambda n: -sum(sizes[n][:2]))[:6])}")


if __name__ == "__main__":
    main()
