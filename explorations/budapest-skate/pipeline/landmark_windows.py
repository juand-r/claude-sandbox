"""Gives finished landmarks the sizes of their windows (kit/windows.py), for a look with tools/model.mjs.  New exports have them, and pack_landmarks.py does the same by itself for files that do not.

    python landmark_windows.py <folder> name ...        reads web/data/landmarks/<name>.bin, writes <folder>/<name>.bin and .json
"""
import json
import sys
from pathlib import Path

import common
import container
from kit import windows

if __name__ == "__main__":
    out = Path(sys.argv[1])
    for name in sys.argv[2:]:
        meta, a = container.read(common.DATA / "landmarks" / f"{name}.bin")
        if any(p.get("sized") for p in meta["palette"]):
            print(f"{name}: has them already")
            continue
        corners, meta["palette"] = windows.measured([(a[f"v{q}"], a[f"i{q}"]) for q in (0, 1, 2)], meta["palette"], name)
        a.update({f"v{q}": v for q, v in enumerate(corners)})
        container.write(out / f"{name}.bin", meta, {k: (x, "delta") if x.ndim == 2 else x for k, x in a.items()})
        (out / f"{name}.json").write_text(json.dumps(meta, separators=(",", ":")))
        print(f"{name}: " + ", ".join(f"{p['name']} {p['inside']} {p['wood']:.2f}" for p in meta["palette"] if p.get("sized")))
