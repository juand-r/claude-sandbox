"""Turns the finished layout into the files that the page draws: chip.json and chip.bin.

    .venv/bin/python web/export.py [FOLDER] [--cells standin]

FOLDER (build/ if not given) must hold netlist.json, gates.json, abstract.json with the
drawings of the memory blocks, placement.json, routes.json and chip.tnet.json, the names
of the nets in the transistor netlist. chip.json and chip.bin are written there too, and
origin.json, which says whether the transistors come from the drawing or from the circuit.

The gates and the fill between them are drawn from layout/stdcells.py, and the letters on
metal 5 are where letters.json says (layout/chip.py). "--cells standin" takes the invented
drawings of web/standin/shapes.py and has no letters.
"""
import argparse
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path[:0] = [HERE]
import chipfile  # noqa: E402

GND, VDD = "gnd", "vdd"
WIRE, CUT = 4, 2                       # width of a wire and of the cut in a via, lambda
TABLE_BANK = 16                        # the tables are kept in the blocks after the 16 program banks


def cell_drawings(source, used):
    """{type: (width, [(layer, x0, y0, x1, y1, node), ...])} for the types used, and the same for
    the cells without transistors that fill the gaps in a row."""
    if source == "standin":
        sys.path.insert(0, os.path.join(HERE, "standin"))
        from shapes import CELLS, draw_cell
        return {name: draw_cell(CELLS[name])[:2] for name in used}, {}
    sys.path.insert(0, os.path.join(ROOT, "layout"))
    from stdcells import FILLS, cell_shapes
    return {name: cell_shapes(name) for name in used}, {name: cell_shapes(name) for name in FILLS}


def fill(gaps, fillers, row_h):
    """The rectangles of the fill cells in the gaps: [(layer, x0, y0, x1, y1, node), ...]."""
    widest_first = sorted(fillers.values(), key=lambda f: -f[0])
    for x, y, room, turn in gaps:
        while room:
            w, shapes = next((f for f in widest_first if f[0] <= room), (None, None))
            assert w, f"no fill cell for a gap of {room}"
            for layer, *box, node in shapes:
                x0, y0, x1, y1 = chipfile.turned(box, w, row_h, turn)
                yield layer, x + x0, y + y0, x + x1, y + y1, node
            x, room = x + w, room - w


def without_rails(w, shapes):
    """The rails over the whole row are in the routes already."""
    return [s for s in shapes if not (s[0] == "m1" and s[1] <= 0 and s[3] >= w)]


def around(x, y, size):
    return x - size // 2, y - size // 2, x + size // 2, y + size // 2


def bare(boxes, points):
    """Those of the points whose pad is not inside one of the boxes."""
    if not boxes:
        return points
    b, out = np.array(boxes), []
    for k in range(0, len(points), 512):
        x0, y0, x1, y1 = np.array([around(*p, WIRE) for p in points[k:k + 512]]).T[..., None]
        inside = ((b[:, 0] <= x0) & (b[:, 1] <= y0) & (b[:, 2] >= x1) & (b[:, 3] >= y1)).any(1)
        out += [p for p, hidden in zip(points[k:k + 512], inside) if not hidden]
    return out


def wires(shapes):
    """The rectangles of one routed net: wires, cuts, and a pad wherever a via ends beside a wire."""
    out, by_layer, ends = [], {}, {}
    for layer, *box in shapes["rects"]:
        by_layer.setdefault(layer, []).append(box)
        out.append((layer, *box))
    for cut, x, y in {tuple(v) for v in shapes["vias"]}:
        out.append((cut, *around(x, y, CUT)))
        for metal in (int(cut[1:]), int(cut[1:]) + 1):
            ends.setdefault(f"m{metal}", set()).add((x, y))
    for layer, points in ends.items():
        out += [(layer, *around(x, y, WIRE)) for x, y in bare(by_layer.get(layer, []), sorted(points))]
    return out


def main(folder, cells_from):
    def load(name):
        with open(os.path.join(folder, name)) as f:
            return json.load(f)
    netlist, gates, abstract, placement, routes = (load(f"{n}.json") for n in ("netlist", "gates", "abstract", "placement", "routes"))
    simulated = load("chip.tnet.json")
    transistor_net = {n: i for i, n in enumerate(simulated["nets"])}
    assert len(gates["netWord"]) == len(netlist["nets"]), "gates.json belongs to another netlist"
    row_h = placement["row_h"]
    drawings, fillers = cell_drawings(cells_from, sorted({c[1] for c in netlist["cells"]}))

    nets = list(netlist["nets"])
    index = {n: i for i, n in enumerate(nets)}

    def net(name):
        if name not in index:
            index[name] = len(nets)
            nets.append(name)
        return index[name]

    rects = {l: [] for l in chipfile.LAYERS}
    for name, shapes in routes["nets"].items():
        for layer, *box in wires(shapes):
            rects[layer].append((*box, index[name]))

    from cells import CELLS                    # hw/cells.py, for the names of the pins
    transistors, cells = [], []
    drawn = {t: (w, without_rails(w, shapes), chipfile.crossings(shapes)) for t, (w, shapes) in drawings.items()}
    for name, kind, pins, _, _ in netlist["cells"]:
        x, y, turn = placement["cells"][name]
        w, shapes, channels = drawn[kind]
        local = {GND: 0, VDD: 1, **dict(zip(CELLS[kind].pins, pins))}
        node = {n: local[n] if n in local else chipfile.NO_NET if n is None else net(f"{name}.{n}") for n in {s[5] for s in shapes} | {c[5] for c in channels}}
        for layer, *box, n in shapes:
            x0, y0, x1, y1 = chipfile.turned(box, w, row_h, turn)
            rects[layer].append((x + x0, y + y0, x + x1, y + y1, node[n]))
        for *box, polarity, n in channels:
            x0, y0, x1, y1 = chipfile.turned(box, w, row_h, turn)
            transistors.append((x + x0, y + y0, x + x1, y + y1, polarity, node[n]))
        cells.append((name, kind, x, y, turn))

    if fillers:
        for layer, *box, node in fill(placement["fill"], {t: (w, without_rails(w, s)) for t, (w, s) in fillers.items()}, row_h):
            rects[layer].append((*box, {GND: 0, VDD: 1, None: chipfile.NO_NET}[node]))
        for layer, *box in load("letters.json")["rects"]:      # GLASS 2026 in metal 5, see layout/chip.py
            rects[layer].append((*box, chipfile.NO_NET))

    rom, ram = abstract["macros"]["rom"], abstract["macros"]["ram"]
    macros = []
    for m in netlist["macros"]:
        x, y, turn = placement["macros"][m["name"]]
        block = {"name": m["name"], "x": x, "y": y, "flipy": False}
        if m["kind"] == "ram":
            assert turn == 0, "the RAM is drawn in one position only"
            macros.append({**block, "kind": "ram", "w": ram["w"], "h": ram["h"]})
        else:
            family, k = re.fullmatch(r"(rom|tab)(\d+)", m["name"]).groups()
            kind = {0: "rom", chipfile.FLIP: "rom_top"}[turn]          # pins below or above; row 0 is at the top in both
            macros.append({**block, "kind": kind, "bank": int(k) + (TABLE_BANK if family == "tab" else 0), "w": rom["w"], "h": rom["h"]})
    titles = {u["id"]: u for u in netlist["units"]}
    where = [[w, b] if w >= 0 else None for w, b in zip(gates["netWord"], gates["netBit"])]
    port = {GND: 0, VDD: 1, **netlist["ports"]}
    chipfile.write(
        folder, standin=cells_from == "standin", die=placement["die"], row_h=row_h, nets=nets, net_g=where + [None] * (len(nets) - len(where)),
        net_t=[transistor_net.get(n, -1) for n in nets], rects=rects, cells=cells, widths={t: w for t, (w, _) in drawings.items()}, transistors=transistors,
        units=[{**titles[u], "x": b[0], "y": b[1], "w": b[2], "h": b[3]} for u, b in placement["units"].items()],
        macros=macros, macro_kinds={**rom["kinds"], "ram": {k: ram[k] for k in ("w", "h", "arrays", "rects")}}, templates={**rom["templates"], **ram["templates"]},
        pads=[{"name": n, "net": port[n], "x": x, "y": y, "w": w, "h": h} for n, (x, y, w, h) in placement["pads"].items()])
    with open(os.path.join(folder, "origin.json"), "w") as f:            # layout/extract.py names the drawing in its file
        json.dump({"transistorsFrom": "drawing" if "drawing" in simulated else "circuit",
                   **{k: simulated[k] for k in ("drawing", "image_crc32") if k in simulated}}, f)
    lost = [n for n in nets[2:] if n not in transistor_net]
    print(f"{len(lost)} nets are not in the transistor netlist" + (f", for example {lost[:5]}" if lost else ""))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?", default=os.path.join(ROOT, "build"))
    ap.add_argument("--cells", default="layout", help='"standin" takes invented drawings of the gates')
    a = ap.parse_args()
    sys.path.insert(0, os.path.join(ROOT, "hw"))
    main(a.folder, a.cells)
