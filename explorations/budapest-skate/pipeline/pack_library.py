"""Stage 2: joins the models of all kinds of props (prop_kinds.py, web/data/props/<name>.bin) into web/data/props/library.bin for web/src/world/props.js.

A kind without a model is left out with a message; its copies are then not drawn.
    python pack_library.py
"""
import math
import os

import numpy as np

import common
import container
import prop_kinds as K

STEP = (13.0, 45.0)                                                # a thing of 1 m shows level 0 up to 13 m and level 1 up to 45 m, larger ones in proportion to size ^ 0.75


def main():
    d = common.DATA / "props"
    kinds, v, f, cv, ci, missing = [], [], [], [], [], []
    nv = nf = ncv = nci = 0
    for name, (file, far, _) in K.KINDS.items():
        p = d / f"{name}.bin"
        if not p.exists():
            missing.append(name)
            kinds.append({"name": name, "palette": [], "unit": 0.001, "size": 0, "levels": [[0, 0]] * 3, "near": [0, 0], "far": 0, "solid": None, "edges": []})
            continue
        meta, a = container.read(p)
        size = float(np.hypot(np.hypot(*(np.array(meta["max"]) - meta["min"])[:2]), meta["max"][2] - meta["min"][2]))
        levels = []
        for i in range(3):
            w, t = a[f"v{i}"].reshape(-1, 8), a[f"i{i}"].astype(np.uint32)
            levels.append([nf, len(t)])
            v.append(w)
            f.append(t + nv)
            nv += len(w)
            nf += len(t)
        solid = None
        if "cv" in a:
            solid = [ncv, len(a["cv"]) // 3 if a["cv"].ndim == 1 else len(a["cv"]), nci, a["ci"].size]
            cv.append(a["cv"].reshape(-1, 3))
            ci.append(a["ci"].astype(np.uint32).reshape(-1))
            ncv += len(cv[-1])
            nci += len(ci[-1])
        s = meta["info"].get("detail", size) ** 0.75               # a model may say how large it is without a thin rod or tube on its top
        kinds.append({"name": name, "palette": meta["palette"], "unit": meta["unit"], "size": round(size, 2), "levels": levels, "near": [round(STEP[0] * s, 1), round(STEP[1] * s, 1)], "far": far, "solid": solid,
                      "edges": [[[a[0], a[2], -a[1]], [b[0], b[2], -b[1]], kind] for a, b, kind in meta["info"].get("edges", [])]})
    # props.js squares these numbers and doubles them: 180 leaves the colour of the model as it is, and dark paints keep their hue in 8 bits
    byte = lambda c: round(255 * math.sqrt((c / 255 / 12.92 if c <= 10 else ((c / 255 + 0.055) / 1.055) ** 2.4) / 2))
    tints = [sum((180 if name == "none" else byte(c)) << 8 * i for i, c in enumerate(rgb)) for name, rgb in K.TINTS.items()]
    arrays = {"v": (np.concatenate(v), "delta"), "i": np.concatenate(f)}
    if cv:
        arrays["cv"], arrays["ci"] = (np.concatenate(cv), "delta"), np.concatenate(ci)
    new = d / f"library.{os.getpid()}"                             # in one step: others may be reading the old one
    size, _ = container.write(new, {"kinds": kinds, "tints": tints}, arrays)
    new.replace(d / "library.bin")
    print(f"library.bin: {len(K.KINDS) - len(missing)} of {len(K.KINDS)} kinds, {nv} vertices, {nf // 3} triangles, {size / 1e6:.2f} MB")
    if missing:
        print("no model yet: " + ", ".join(missing))


if __name__ == "__main__":
    main()
