"""Stage 2, last step: joins the parts of each region into r_<rx>_<rn>.bin (needed from afar) and n_<rx>_<rn>.bin (needed near the camera) and writes the index.

Usage: pack.py [all | base | near] [output directory]            default: all, BUILD/web2/city, where tools/serve.mjs finds them; a release copies them
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import common
import container
import facade_table
import ground_look
import meshcode
import packlib as P

DELTA = {"gv", "wl", "rv", "mv", "pp", "pa", "trp", "lp", "lh", "nm", "ww", "wp", "we", "sf", "dw"}      # arrays of 16-bit records, stored as differences
NEAR = {"marks", "props", "attic", "lines", "wires", "names", "walks"}       # parts that are needed only near the camera: files of their own, n_<rx>_<rn>.bin
MESH = {"ground": ("gv", "gi", 0), "buildings": ("rv", "ri", 2), "marks": ("mv", "mi", 0)}      # part -> corners, index list, first column of [first corner, corners, first index, indices] in its tiles
SKY_STEP = 4                                                       # of 255: the share of the sky is stored in 64 steps


def at_border(v):
    """Which computed normals of the ground count: all but those at the border of the region, where only one side is known."""
    return np.where((np.abs(v[:, :2].astype(int)) >= P.REGION / 2 / P.XY_UNIT).any(1), 1, 255)


KEEP = {"ground": ("ground", at_border), "buildings": ("faces", 4)}   # part -> how its normals are computed (container.normals), and which difference may stay


def join(parts, rx, rn):
    """-> meta, arrays of one region"""
    arrays, meta = {}, {"rx": rx, "rn": rn}
    for part in parts:
        f = P.PACK / part / f"r_{rx}_{rn}.npz"
        if not f.exists():
            raise FileNotFoundError(f"{f} is missing: run pack_{part}.py")
        with np.load(f) as d:
            for k in d.files:
                a = d[k]
                if k == "tiles":
                    meta[part] = a.tolist()
                elif k in arrays:
                    raise ValueError(f"array {k} comes from two parts")
                else:
                    arrays[k] = a
        if part in MESH:
            v, i, at = MESH[part]
            if part in KEEP and len(arrays[i]):
                arrays[v] = container.Mesh(arrays[v], arrays.pop(i), np.array(meta[part])[:, at:at + 4], i, *KEEP[part])
            elif len(arrays[i]):
                arrays[v], arrays[i], starts = meshcode.order(arrays[v], arrays[i], np.array(meta[part])[:, at:at + 4])
                arrays[i] = (arrays[i], "walk", starts)
    for k in DELTA & set(arrays):
        if isinstance(arrays[k], np.ndarray) and arrays[k].ndim == 2 and len(arrays[k]):
            arrays[k] = (arrays[k], "steps")
    if "sky" in arrays:
        arrays["sky"] = (arrays["sky"], "field", SKY_STEP)
    return meta, arrays


def names():
    return sorted(d.name for d in P.PACK.iterdir() if d.is_dir() and d.name != "sights")      # sights: the coarse levels that pack_landmarks.py keeps, no parts of regions


def near_file(job):
    out, rx, rn = job
    meta, arrays = join([p for p in names() if p in NEAR], rx, rn)
    return container.write(out / f"n_{rx}_{rn}.bin", meta, arrays)[0]


def base_file(job):
    """-> (entry of the index, bytes unpacked)"""
    out, rx, rn = job
    meta, arrays = join([p for p in names() if p not in NEAR], rx, rn)
    nb = len(arrays["bt"]) if "bt" in arrays else 0
    packed, raw = container.write(out / f"r_{rx}_{rn}.bin", meta, arrays)
    lo = min([t[8] for t in meta["buildings"] if t[1] or t[5]] or [0]) if "buildings" in meta else 0
    hi = max([t[9] for t in meta["buildings"]] or [0]) if "buildings" in meta else 0
    return {"rx": rx, "rn": rn, "bytes": packed, "row": 0, "buildings": nb, "lo": lo, "hi": hi}, raw


def main():
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else P.WEB / "city"
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what not in ("all", "base", "near"):
        raise SystemExit(__doc__)
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(out, *r) for r in P.regions()]
    with Pool(2) as pool:
        if what != "base":
            near = pool.map(near_file, jobs, chunksize=4)
            print(f"{len(jobs)} regions, {sum(near) / 1e6:.1f} MB for near things, largest {max(near) / 1e3:.0f} KB: {', '.join(p for p in names() if p in NEAR)}")
        if what == "near":
            return
        done = pool.map(base_file, jobs, chunksize=4)
    index, rows = [e for e, _ in done], 0
    for e in index:
        e["row"] = rows                                            # first row of the region in the table of buildings
        rows += -(-e["buildings"] // facade_table_width())
    info = {"looks": ground_look.export(), "regions": index, "rows": rows, "ground": P.GROUND_CODE, "styles": P.STYLES, "roofMats": P.ROOF_MATS, "uses": facade_table.USES,
            "buildingFields": facade_table.FIELDS, "tableWidth": facade_table_width()}
    (out / "index.json").write_text(json.dumps(info, separators=(",", ":")))
    print(f"{len(index)} regions, {sum(e['bytes'] for e in index) / 1e6:.1f} MB packed, largest {max(e['bytes'] for e in index) / 1e3:.0f} KB, {sum(r for _, r in done) / 1e6:.1f} MB raw: {', '.join(p for p in names() if p not in NEAR)}")


def facade_table_width():
    """Buildings in one row of the table texture (4 texels each)."""
    return 256


if __name__ == "__main__":
    main()
