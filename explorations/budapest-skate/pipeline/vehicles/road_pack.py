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


def squeeze(name, info=None):
    """Both files hold the same words about the model; the game reads those in the .bin. info: replaces what they tell about the body. -> bytes of both files"""
    path, words = FOLDER / f"{name}.bin", FOLDER / f"{name}.json"
    meta, a = container.read(path)
    levels = [f"v{p}" for p in range(3) if f"v{p}" in a]
    used = np.unique(np.concatenate([a[p][:, 6] & 255 for p in levels]))      # materials that some triangle has; low byte of the seventh word, see pack() of the kit
    new = np.zeros(256, np.int16)
    new[used] = np.arange(len(used))
    meta["palette"] = [meta["palette"][i] for i in used]
    if info is not None:
        meta["info"] = info
    meta = shorter(meta)
    out = {}
    for p in ("0", "1", "2", None):
        v, i = (a[f"v{p}"], a[f"i{p}"]) if p else (a.get("cv"), a.get("ci"))
        if v is None:
            continue
        if p:
            v = v.copy()
            v[:, 6] = (v[:, 6] & ~255) | new[v[:, 6] & 255]
        v, i, starts = meshcode.order(v, i.reshape(-1).astype(np.uint32), [[0, len(v), 0, i.size]])
        out[f"v{p}" if p else "cv"] = (v, "places" if p else "steps")
        out[f"i{p}" if p else "ci"] = (i.astype(np.uint16) if len(v) < 65536 else i, "walk", starts)
    words.write_text(json.dumps(meta, separators=(",", ":")))
    return container.write(path, meta, out)[0] + words.stat().st_size


def check(name, before):
    """The same triangles in the same materials as before: each corner with all its words, the material by its name."""
    def triangles(meta, a, p):
        v = a[f"v{p}"][a[f"i{p}"].reshape(-1)].astype(np.int64)
        v[:, 6] >>= 8                                                # the number of the material may change, its name may not
        t = np.array([hash(c.tobytes()) for c in v]).reshape(-1, 3)
        k = t.argmin(1)[:, None]                                     # a triangle may begin with any of its corners
        t = np.take_along_axis(t, (k + np.arange(3)) % 3, 1)
        m = np.array([q["name"] for q in meta["palette"]])[a[f"v{p}"][a[f"i{p}"].reshape(-1, 3)[:, 0]][:, 6] & 255]
        return sorted(zip(map(tuple, t.tolist()), m.tolist()))
    now = container.read(FOLDER / f"{name}.bin")
    for p in ("0", "1", "2"):
        if triangles(*now, p) != triangles(*before, p):
            raise ValueError(f"{name}: level {p} has changed")


if __name__ == "__main__":
    total = 0
    for f in sorted(FOLDER.glob("*.bin")):
        if f.stem.rsplit("_", 1)[0] in sys.argv[1:]:
            old = f.stat().st_size + f.with_suffix(".json").stat().st_size
            was = container.read(f)
            new = squeeze(f.stem)
            check(f.stem, was)
            print(f"{f.stem}: {old} -> {new}")
            total += new
    print(f"{total / 1024:.0f} KB")
