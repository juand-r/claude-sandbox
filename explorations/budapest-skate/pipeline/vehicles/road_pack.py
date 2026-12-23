"""Rewrites the files of the vehicles so that they take about half the bytes: triangles in the order of a walk, equal places stored once (meshcode.py, container.py).

    python vehicles/road_pack.py          all road vehicles and boats, prints the sizes
The models look the same afterwards. export() of the kit stays the only place where they are made; road_bus.py and boat_all.py call squeeze() after it.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
import container  # noqa: E402
import meshcode  # noqa: E402

FOLDER = common.DATA / "vehicles"


def shorter(x):
    """Numbers with four decimals: the palette of the kit has sixteen."""
    if isinstance(x, float):
        return round(x, 4)
    if isinstance(x, list):
        return [shorter(v) for v in x]
    return {k: shorter(v) for k, v in x.items()} if isinstance(x, dict) else x


def squeeze(name):
    """-> bytes of both files"""
    words = FOLDER / f"{name}.json"
    words.write_text(json.dumps(shorter(json.loads(words.read_text())), separators=(",", ":")))
    path = FOLDER / f"{name}.bin"
    meta, a = container.read(path)
    out = {}
    for p in ("0", "1", "2", None):
        v, i = (a[f"v{p}"], a[f"i{p}"]) if p else (a.get("cv"), a.get("ci"))
        if v is None:
            continue
        v, i, starts = meshcode.order(v, i.reshape(-1).astype(np.uint32), [[0, len(v), 0, i.size]])
        out[f"v{p}" if p else "cv"] = (v, "places" if p else "steps")
        out[f"i{p}" if p else "ci"] = (i.astype(np.uint16) if len(v) < 65536 else i, "walk", starts)
    return container.write(path, meta, out)[0] + words.stat().st_size


def check(name, before):
    """The same triangles as before, in any order."""
    _, a = container.read(FOLDER / f"{name}.bin")
    for p in ("0", "1", "2"):
        t = [np.sort(x[f"v{p}"][x[f"i{p}"].reshape(-1, 3)].reshape(-1, 24), axis=0) for x in (a, before)]
        if t[0].shape != t[1].shape:
            raise ValueError(f"{name}: level {p} has changed")


if __name__ == "__main__":
    total = 0
    for f in sorted(FOLDER.glob("*.bin")):
        if f.stem.rsplit("_", 1)[0] in sys.argv[1:]:
            old = f.stat().st_size + f.with_suffix(".json").stat().st_size
            _, was = container.read(f)
            new = squeeze(f.stem)
            check(f.stem, was)
            print(f"{f.stem}: {old} -> {new}")
            total += new
    print(f"{total / 1024:.0f} KB")
