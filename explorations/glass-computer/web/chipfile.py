"""Writes the layout for the page: chip.json and chip.bin (section 7.7 of
docs/ARCHITECTURE.md, with the memory blocks as described in web/README.md).

Used by the stand-in generator and by export.py, so that the format is defined
once in Python (here) and once in JavaScript (src/data.js).
"""
import json
import os

import numpy as np

LAYERS = "nwell ndiff pdiff ntap ptap poly cont m1 v1 m2 v2 m3 v3 m4 v4 m5".split()
NO_NET = 0xFFFF
LAMBDA_UM = 0.15
MIRROR, FLIP = 1, 2                    # bits of an orientation


def turned(box, w, h, orientation):
    """A box inside a cell of size w x h after the cell was mirrored in x or flipped in y."""
    x0, y0, x1, y1 = box
    if orientation & MIRROR:
        x0, x1 = w - x1, w - x0
    if orientation & FLIP:
        y0, y1 = h - y1, h - y0
    return x0, y0, x1, y1


def crossings(shapes):
    """Transistors of a drawing: [(x0, y0, x1, y1, kind, gate node)], where poly crosses diffusion."""
    out = {}
    for layer, a, b, c, d, gate in shapes:
        if layer != "poly":
            continue
        for other, e, f, g, h, _ in shapes:
            if other in ("ndiff", "pdiff"):
                box = max(a, e), max(b, f), min(c, g), min(d, h)
                if box[0] < box[2] and box[1] < box[3]:
                    out[box] = (*box, "np".index(other[0]), gate)
    return list(out.values())


def write(folder, *, die, row_h, nets, net_g, net_t, rects, cells, widths, transistors, units, macros, macro_kinds, templates, pads, standin):
    """rects: {layer: [(x0, y0, x1, y1, net)]}; cells: [(name, type, x, y, orientation)];
    widths: {type: width}; transistors: [(x0, y0, x1, y1, 0 for n or 1 for p, gate net)]."""
    assert nets[:2] == ["gnd", "vdd"], nets[:2]
    assert len(nets) < NO_NET and len(net_g) == len(net_t) == len(nets), (len(nets), len(net_g), len(net_t))
    blob = bytearray()

    def put(columns):
        """Appends columns of numbers, each at an even address. Returns where they begin."""
        while len(blob) % 4:
            blob.append(0)
        at = len(blob)
        for values, dtype in columns:
            if np.dtype(dtype).itemsize == 2 and len(blob) % 2:
                blob.append(0)
            a = np.asarray(values, np.int64)
            info = np.iinfo(dtype)
            assert not len(a) or (a.min() >= info.min and a.max() <= info.max), (dtype, a.min(), a.max())
            blob.extend(a.astype(dtype).tobytes())
        return at

    table = {}
    for layer in LAYERS:
        a = np.array(rects.get(layer) or np.zeros((0, 5)), np.int64)
        assert (a[:, 0] < a[:, 2]).all() and (a[:, 1] < a[:, 3]).all(), f"empty rectangle in {layer}"
        table[layer] = {"offset": put([(a[:, 0], "<i2"), (a[:, 1], "<i2"), (a[:, 2], "<i2"), (a[:, 3], "<i2"), (a[:, 4], "<u2")]), "count": len(a)}
    assert not set(rects) - set(LAYERS), set(rects) - set(LAYERS)
    types = list(widths)
    cells_at = put([([c[2] for c in cells], "<i2"), ([c[3] for c in cells], "<i2"), ([types.index(c[1]) for c in cells], "u1"), ([c[4] for c in cells], "u1")])
    g = np.array(transistors, np.int64)
    gates_at = put([(g[:, 0], "<i2"), (g[:, 1], "<i2"), (g[:, 2], "<i2"), (g[:, 3], "<i2"), (g[:, 4], "u1"), (g[:, 5], "<u2")])
    chip = {
        "standin": standin, "lambda_um": LAMBDA_UM, "die": {"w": die[0], "h": die[1]}, "row_h": row_h, "layers": LAYERS,
        "nets": nets, "netG": net_g, "netT": net_t, "rects": table,
        "cells": {"types": types, "widths": [widths[t] for t in types], "offset": cells_at, "count": len(cells), "names": [c[0] for c in cells]},
        "transistors": {"offset": gates_at, "count": len(g)},
        "units": units, "macros": macros, "macroKinds": macro_kinds, "templates": templates, "pads": pads}
    with open(os.path.join(folder, "chip.json"), "w") as f:
        json.dump(chip, f, separators=(",", ":"))
    with open(os.path.join(folder, "chip.bin"), "wb") as f:
        f.write(blob)
    print(f"{len(cells)} cells, {len(nets)} nets, {sum(t['count'] for t in table.values())} rectangles, {len(g)} transistors outside the memories")
    print({l: t["count"] for l, t in table.items()})
