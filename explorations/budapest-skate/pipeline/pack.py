"""Stage 2, last step: joins the parts of each region into web/data/city/r_<rx>_<rn>.bin and writes the index.

Usage: pack.py [output directory]
"""
import json
import sys
from pathlib import Path

import numpy as np

import common
import container
import facade_table
import ground_look
import packlib as P

DELTA = {"gv", "wl", "rv", "mv", "pp", "pa"}                                   # arrays of 16-bit records, stored as differences
NEAR = {"marks", "props", "attic", "lines", "wires", "names", "walks"}                                                   # parts that are needed only near the camera: files of their own, n_<rx>_<rn>.bin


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
                    arrays[k] = (a, "delta") if k in DELTA and a.ndim == 2 and len(a) else a
    return meta, arrays


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else common.DATA / "city"
    out.mkdir(parents=True, exist_ok=True)
    parts = sorted(d.name for d in P.PACK.iterdir() if d.is_dir())
    index, rows, total, near = [], 0, [0, 0], 0
    for rx, rn in P.regions():
        n_meta, n_arrays = join([p for p in parts if p in NEAR], rx, rn)
        near += container.write(out / f"n_{rx}_{rn}.bin", n_meta, n_arrays)[0]
        meta, arrays = join([p for p in parts if p not in NEAR], rx, rn)
        nb = len(arrays["bt"]) if "bt" in arrays else 0
        packed, raw = container.write(out / f"r_{rx}_{rn}.bin", meta, arrays)
        n_rows = -(-nb // facade_table_width())
        lo = min([t[8] for t in meta["buildings"] if t[1] or t[5]] or [0]) if "buildings" in meta else 0
        hi = max([t[9] for t in meta["buildings"]] or [0]) if "buildings" in meta else 0
        index.append({"rx": rx, "rn": rn, "bytes": packed, "row": rows, "buildings": nb, "lo": lo, "hi": hi})
        rows += n_rows
        total[0] += packed
        total[1] += raw
    info = {"looks": ground_look.export(), "regions": index, "rows": rows, "ground": P.GROUND_CODE, "styles": P.STYLES, "roofMats": P.ROOF_MATS, "uses": facade_table.USES,
            "buildingFields": facade_table.FIELDS, "tableWidth": facade_table_width()}
    (out / "index.json").write_text(json.dumps(info, separators=(",", ":")))
    print(f"{len(index)} regions, {total[0] / 1e6:.1f} MB packed and {near / 1e6:.1f} MB for near things, {total[1] / 1e6:.1f} MB raw, parts: {', '.join(parts)}")


def facade_table_width():
    """Buildings in one row of the table texture (4 texels each)."""
    return 256


if __name__ == "__main__":
    main()
