"""Collects the landmarks written by kit.export: index.json with everything but the meshes, and far.bin with the coarse level of all of them."""
import json

import numpy as np

import common
import container


def main():
    d = common.DATA / "landmarks"
    d.mkdir(parents=True, exist_ok=True)
    names = sorted(p.stem for p in d.glob("*.json") if p.stem != "index")
    index, table, vs, is_, nv, ni = [], [], [], [], 0, 0
    for name in names:
        meta, a = container.read(d / f"{name}.bin")
        if "place" not in meta:
            continue
        v, i = a["v2"].reshape(-1, 8), a["i2"].astype(np.uint32)
        table.append({"v": nv, "nv": len(v), "i": ni, "ni": len(i)})
        vs.append(v); is_.append(i); nv += len(v); ni += len(i)
        index.append({k: meta[k] for k in ("name", "unit", "palette", "min", "max", "place", "info", "lods")})
        if meta["lods"][2]["triangles"] > 6000:
            print(f"warning: {name} has {meta['lods'][2]['triangles']} triangles in its coarse level")
    if not index:                                                  # a city without landmarks is valid while they are being made
        vs, is_ = [np.zeros((0, 8), np.int16)], [np.zeros(0, np.uint32)]
    size, _ = container.write(d / "far.bin", {"list": table}, {"v": (np.concatenate(vs), "delta"), "i": np.concatenate(is_)})
    (d / "index.json").write_text(json.dumps({"list": index}, separators=(",", ":")))
    print(f"{len(index)} landmarks, coarse level: {ni // 3} triangles, {size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
