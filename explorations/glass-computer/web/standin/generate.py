"""Writes the stand-in layout for the page: chip.json and chip.bin in the format of
section 7.7, and chip.tnet, the transistors of the schematic with the program in it.

    .venv/bin/python web/standin/generate.py program.json output-folder

The circuit is the real one: netlist.json and gates.json (where engine G keeps the
values) must be in the output folder already. Cells are placed by unit and bit as
the contract describes; the wires are real connections but are laid by a simple
greedy router that may leave shorts where it finds no free track.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path[:0] = [HERE, os.path.join(ROOT, "tsim")]
import flatten  # noqa: E402
from shapes import CELLS, ROW_H, TEMPLATES, draw_cell  # noqa: E402

LAYERS = "nwell ndiff pdiff ntap ptap poly cont m1 v1 m2 v2 m3 v3 m4 v4 m5".split()
DIE_W, DIE_H = 12400, 11400
RING = 480                       # room for the pads along the die edge
PITCH = 8                        # routing track pitch
DATAPATH = "pc pcinc target imm regs opsel adder compare logic shifter result loadalign storealign".split()

ROM = {"w": 400, "h": 2128, "bits_x": 136, "rows_y": 48}
RAM = {"w": 6832, "h": 10300, "bits_x": 168, "rows_y": 300}
MACRO_KINDS = {
    "rom": {"w": ROM["w"], "h": ROM["h"], "arrays": [
        {"template": "rom_cell", "x": 136, "y": 48 + 255 * 8, "dx": 8, "dy": -8, "nx": 32, "ny": 256, "flipy": "even"},
        {"template": "rom_one", "x": 136, "y": 48 + 255 * 8, "dx": 8, "dy": -8, "nx": 32, "ny": 256, "flipy": "even", "when": "bit"},
        {"template": "rom_dec", "x": 0, "y": 48 + 255 * 8, "dx": 16, "dy": -8, "nx": 8, "ny": 256},
        {"template": "rom_dec_at", "x": 0, "y": 48 + 255 * 8, "dx": 16, "dy": -8, "nx": 8, "ny": 256, "when": "row0"},
        {"template": "rom_dec_ac", "x": 8, "y": 48 + 255 * 8, "dx": 16, "dy": -8, "nx": 8, "ny": 256, "when": "row1"},
        {"template": "rom_foot", "x": 136, "y": 0, "dx": 8, "dy": 8, "nx": 32, "ny": 1},
        {"template": "rom_head", "x": 136, "y": 2096, "dx": 8, "dy": 8, "nx": 32, "ny": 1}], "rects": []},
    "ram": {"w": RAM["w"], "h": RAM["h"], "arrays": [
        {"template": "ram_cell", "x": 168, "y": 300 + 191 * 52, "dx": 26, "dy": -52, "nx": 256, "ny": 192},
        {"template": "ram_plate", "x": 168, "y": 300 + 191 * 52, "dx": 26, "dy": -52, "nx": 256, "ny": 144},
        {"template": "ram_dec", "x": 0, "y": 300 + 191 * 52, "dx": 16, "dy": -52, "nx": 8, "ny": 192},
        {"template": "ram_dec_at", "x": 0, "y": 300 + 191 * 52, "dx": 16, "dy": -52, "nx": 8, "ny": 192, "when": "row0"},
        {"template": "ram_dec_ac", "x": 8, "y": 300 + 191 * 52, "dx": 16, "dy": -52, "nx": 8, "ny": 192, "when": "row1"},
        {"template": "ram_driver", "x": 128, "y": 300 + 191 * 52, "dx": 40, "dy": -52, "nx": 1, "ny": 192},
        {"template": "ram_column", "x": 168, "y": 0, "dx": 26, "dy": 300, "nx": 256, "ny": 1}], "rects": []},
}


class Chip:
    def __init__(self, netlist):
        self.netlist = netlist
        self.nets = list(netlist["nets"])
        self.index = {n: i for i, n in enumerate(self.nets)}
        self.rects = {l: [] for l in LAYERS}
        self.cells, self.names, self.gates = [], [], []
        self.pins = {}                       # net id -> [(x, y, layer)]
        self.units = {}                      # unit -> [x0, y0, x1, y1]
        # One flag per routing grid point and layer: is a wire already there?
        self.used = {l: np.zeros((DIE_W // PITCH + 2, DIE_H // PITCH + 2), bool) for l in ("m2", "m3", "m4", "m5")}

    def net(self, name):
        if name not in self.index:
            self.index[name] = len(self.nets)
            self.nets.append(name)
        return self.index[name]

    def rect(self, layer, x0, y0, x1, y1, net):
        assert x0 < x1 and y0 < y1, (layer, x0, y0, x1, y1)
        self.rects[layer].append((x0, y0, x1, y1, net))

    def block(self, layer, x0, y0, x1, y1):
        self.used[layer][x0 // PITCH:x1 // PITCH + 1, y0 // PITCH:y1 // PITCH + 1] = True

    def place(self, cell, x, y, flip, drawings):
        name, kind, pins, unit, bit = cell
        width, shapes, gates, pin_points = drawings[kind]
        spec = CELLS[kind]
        local = {"gnd": 0, "vdd": 1, **dict(zip(spec.pins, pins))}

        def node(n):
            return local[n] if n in local else 0xFFFF if n is None else self.net(f"{name}.{n}")

        def fy(a, b):
            return (y + ROW_H - b, y + ROW_H - a) if flip else (y + a, y + b)

        for layer, x0, y0, x1, y1, n in shapes:
            a, b = fy(y0, y1)
            self.rect(layer, x + x0, a, x + x1, b, node(n))
        for x0, y0, x1, y1, k, g in gates:
            a, b = fy(y0, y1)
            self.gates.append((x + x0, a, x + x1, b, "np".index(k), node(g)))
        for p, points in pin_points.items():
            px, py = points[0]
            self.pins.setdefault(local[p], []).append((x + px, fy(py, py)[0], "m1"))
        self.cells.append((x, y, kind, 2 if flip else 0))
        self.names.append(name)
        u = self.units.setdefault(unit, [x, y, x + width, y + ROW_H])
        u[:] = min(u[0], x), min(u[1], y), max(u[2], x + width), max(u[3], y + ROW_H)
        return width

    # -- routing ------------------------------------------------------------
    def via(self, lower, x, y, net):
        """A cut and its two pads between metal `lower` and the next one."""
        k = int(lower[1])
        self.rect(f"v{k}", x - 1, y - 1, x + 1, y + 1, net)
        for m in (k, k + 1):
            self.rect(f"m{m}", x - 2, y - 2, x + 2, y + 2, net)

    def free_track(self, layer, want, lo, hi, vertical, reach):
        """Nearest track to `want` that is free between lo and hi, or None."""
        g = self.used[layer]
        a, b = max(0, lo // PITCH), hi // PITCH + 1
        t0 = want // PITCH
        for d in range(reach):
            for t in {t0 + d, t0 - d}:
                if 2 <= t < g.shape[0 if vertical else 1] - 2 and not (g[t, a:b] if vertical else g[a:b, t]).any():
                    return t
        return None

    def wire(self, layer, track, lo, hi, vertical, net):
        a, b = lo // PITCH, hi // PITCH + 1
        c = track * PITCH + 4
        if vertical:
            self.used[layer][track, a:b] = True
            self.rect(layer, c - 2, lo - 2, c + 2, hi + 2, net)
        else:
            self.used[layer][a:b, track] = True
            self.rect(layer, lo - 2, c - 2, hi + 2, c + 2, net)
        return c

    def route(self, net):
        """One upright trunk, one sideways wire per row of pins, one drop per pin."""
        pins = self.pins.get(net, [])
        if len(pins) < 2 or net < 2:
            return True
        groups = {}
        for x, y, l in pins:
            groups.setdefault(y // ROW_H, []).append((x, y, l))
        xs = sorted(p[0] for p in pins)
        trunk = None
        if len(groups) > 1:
            lo, hi = min(p[1] for p in pins), max(p[1] for p in pins)
            layer = "m2" if hi - lo < 200 else "m4"
            t = self.free_track(layer, xs[len(xs) // 2], lo - 40, hi + 40, True, 160) if layer == "m4" else None
            if t is None:
                layer = "m2" if layer == "m2" else "m4"
                t = self.free_track(layer, xs[len(xs) // 2], lo - 40, hi + 40, True, 400)
            if t is None:
                return False
            trunk = (layer, t * PITCH + 4)
        ends = []
        for row, group in groups.items():
            gx = [p[0] for p in group] + ([trunk[1]] if trunk else [])
            lo, hi = min(gx), max(gx)
            wide = hi - lo > 1600
            layer = "m5" if wide and self.free_track("m5", group[0][1], lo, hi, False, 30) is not None else "m3"
            t = self.free_track(layer, group[0][1], lo, hi, False, 40)
            if t is None:
                return False
            c = self.wire(layer, t, lo, hi, False, net)
            ends.append(c)
            for x, y, l in group:
                if abs(c - y) > 2:
                    self.wire("m2", x // PITCH, min(c, y), max(c, y), True, net)
                if l == "m1":
                    self.via("m1", x, y, net)
                for k in range(2, int(layer[1])):
                    self.via(f"m{k}", x, c, net)
            if trunk:
                a, b = sorted((int(trunk[0][1]), int(layer[1])))
                for k in range(a, b):
                    self.via(f"m{k}", trunk[1], c, net)
        if trunk:
            self.wire(trunk[0], trunk[1] // PITCH, min(ends), max(ends), True, net)
        return True


def load(path):
    with open(path) as f:
        return json.load(f)


def main(program, out):
    netlist, gates = load(os.path.join(out, "netlist.json")), load(os.path.join(out, "gates.json"))
    assert len(gates["netWord"]) == len(netlist["nets"]), "gates.json belongs to another netlist"
    program = load(program)
    drawings = {k: draw_cell(c) for k, c in CELLS.items()}
    chip = Chip(netlist)

    # -- floorplan ----------------------------------------------------------
    right = RING + RAM["w"] + 168
    top = DIE_H - 600
    macros = [{"name": "ram", "kind": "ram", "x": RING, "y": top - RAM["h"], "w": RAM["w"], "h": RAM["h"], "flipy": False}]
    bank_pitch = 500
    select_rows = 7                       # rows of cells between the two strips of program memory
    rom_top, rom_low = top - ROM["h"], top - 2 * ROM["h"] - select_rows * ROW_H - 72
    for b in range(16):
        macros.append({"name": f"rom{b}", "kind": "rom", "bank": b, "x": right + (b % 8) * bank_pitch, "y": rom_top if b < 8 else rom_low, "w": ROM["w"], "h": ROM["h"], "flipy": False})
    for b in range(2):
        macros.append({"name": f"tab{b}", "kind": "rom", "bank": 16 + b, "x": right + b * bank_pitch, "y": top - RAM["h"], "w": ROM["w"], "h": ROM["h"], "flipy": False})
    for m in macros:
        for l in ("m2", "m3") + (("m4", "m5") if m["kind"] == "ram" else ()):
            chip.block(l, m["x"], m["y"] + 8, m["x"] + m["w"], m["y"] + m["h"])
        foot = m["y"]
        pins = next(k for k in netlist["macros"] if k["name"] == m["name"])["pins"]
        for pin, net in pins.items():
            base, k = pin.split("[")[0], int(pin.split("[")[1][:-1]) if "[" in pin else 0
            if m["kind"] == "rom":
                x = {"at": 4 + 16 * k, "ac": 12 + 16 * k, "gbl": 140 + 8 * k, "en": 396, "dis": 132}[base]
            else:
                x = {"at": 4 + 16 * k, "ac": 12 + 16 * k, "dis": 132, "ws": 172 + 832 * k, "we": 188 + 208 * k, "d": 228 + 208 * k, "dn": 244 + 208 * k, "rdl": 260 + 208 * k}[base]
            chip.pins.setdefault(net, []).append(((m["x"] + x) // 8 * 8 + 4, foot // 8 * 8 + 4, "m2"))

    # -- placement ----------------------------------------------------------
    by_unit = {}
    for c in netlist["cells"]:
        by_unit.setdefault(c[3], []).append(c)
    n_control = 6                         # rows of control logic above the 32 rows of the datapath
    row0 = (rom_low - 120 - (32 + n_control) * ROW_H) // 8 * 8
    assert row0 > top - RAM["h"] + ROM["h"] + 80, "the processor overlaps the tables"
    span = DIE_W - RING - 40 - right

    def flow(cells, x0, y0, width, rows, start=0):
        """Fill rows from left to right with cells, evenly spread over the rows."""
        total = sum(drawings[c[1]][0] for c in cells)
        per_row = total / rows
        assert per_row < width * 0.98, (cells[0][3], per_row, width)
        gap = (width - per_row) * rows / max(1, len(cells))
        r, x = 0, 0.0
        for c in cells:
            w = drawings[c[1]][0]
            if x + w > width:
                r, x = r + 1, 0.0
                assert r < rows + 1, "row overflow"
            chip.place(c, x0 + int(x) // 8 * 8, y0 + r * ROW_H, (start + r) % 2 == 1, drawings)
            x += w + gap * 0.96

    x = right
    widths = {}
    for u in DATAPATH:
        rows = {}
        for c in by_unit.get(u, []):
            rows.setdefault(c[4], []).append(c)
        widths[u] = max(sum(drawings[c[1]][0] for c in cs) for b, cs in rows.items() if b >= 0)
    spare = span - sum(widths.values())
    assert spare > 0, ("datapath too wide by", -spare)
    leftovers = []
    for u in DATAPATH:
        for bit in range(32):
            cx = x
            for c in [c for c in by_unit.get(u, []) if c[4] == bit]:
                cx += chip.place(c, cx, row0 + bit * ROW_H, bit % 2 == 1, drawings)
        leftovers += [c for c in by_unit.get(u, []) if c[4] < 0]
        x += widths[u] + spare // len(DATAPATH) // 8 * 8
    control = leftovers + by_unit.get("decode", []) + by_unit.get("memctl", [])
    flow(control, right, row0 + 32 * ROW_H, span, n_control)
    flow(by_unit.get("romsel", []), right, rom_low + ROM["h"] + 40, span, select_rows)
    flow(sorted(by_unit.get("timer", []) + by_unit.get("tone", []) + by_unit.get("keys", []) + by_unit.get("tabsel", []), key=lambda c: ("tabsel timer tone keys".split().index(c[3]), c[4])),
         right + 2 * bank_pitch, top - RAM["h"], span - 2 * bank_pitch, 25)

    # -- pads, power rings and straps ----------------------------------------
    pads = []
    ports = netlist["ports"]
    names = ["key[0]", "key[1]", "key[2]", "key[3]", "key[4]", "key[5]", "spk", "gnd", "vdd", "clk", "reset", "halted", "fault"]
    for i, n in enumerate(names):
        net = {"gnd": 0, "vdd": 1}.get(n, ports.get(n))
        px = 700 + i * 890
        side_y = 60
        pads.append({"name": n, "net": net, "x": px, "y": side_y, "w": 320, "h": 320})
        for l in ("m3", "m4", "m5"):
            chip.rect(l, px, side_y, px + 320, side_y + 320, net)
        if net > 1:
            chip.pins.setdefault(net, []).append(((px + 160) // 8 * 8 + 4, (side_y + 316) // 8 * 8 + 4, "m2"))
    for k, (net, off, w) in enumerate(((1, 400, 28), (0, 436, 28))):
        for l in ("m4", "m5"):
            chip.rect(l, off, off, DIE_W - off, off + w, net)
            chip.rect(l, off, DIE_H - off - w, DIE_W - off, DIE_H - off, net)
            chip.rect(l, off, off, off + w, DIE_H - off, net)
            chip.rect(l, DIE_W - off - w, off, DIE_W - off, DIE_H - off, net)
    for i, sx in enumerate(range(right + 440, right + span, bank_pitch)):
        for net, dx in ((1, 0), (0, 24)):
            chip.rect("m4", sx + dx, 436, sx + dx + 16, DIE_H - 436, net)
            chip.block("m4", sx + dx - 4, 436, sx + dx + 20, DIE_H - 436)
    for sy in range(row0 - 40, row0 + (32 + n_control) * ROW_H + 80, 640):
        for net, dy in ((1, 0), (0, 32)):
            chip.rect("m5", right - 60, sy + dy, right + span + 60, sy + dy + 24, net)
            chip.block("m5", right - 60, sy + dy - 4, right + span + 60, sy + dy + 28)

    # -- routing: short nets first --------------------------------------------
    def size(n):
        p = chip.pins[n]
        return max(a[0] for a in p) - min(a[0] for a in p) + max(a[1] for a in p) - min(a[1] for a in p)
    failed = [n for n in sorted(chip.pins, key=size) if not chip.route(n)]

    names, transistors = flatten.flatten(netlist, program["rom"], program["tables"])
    flatten.write(os.path.join(out, "chip.tnet"), names, transistors)
    write(out, chip, macros, pads, netlist, gates, drawings, {n: i for i, n in enumerate(names)})
    total = sum(len(r) for r in chip.rects.values())
    print(f"{len(chip.cells)} cells, {len(chip.nets)} nets, {total} rectangles, {len(chip.gates)} transistors outside the memories")
    print({l: len(r) for l, r in chip.rects.items()})
    print(f"{len(failed)} nets left without wires" + (f", for example {[chip.nets[n] for n in failed[:5]]}" if failed else ""))


def write(out, chip, macros, pads, netlist, gates, drawings, transistor_net):
    blob = bytearray()

    def put(array, dtype):
        while len(blob) % 4:
            blob.append(0)
        at = len(blob)
        blob.extend(np.asarray(array, dtype).tobytes())
        return at

    rects = {}
    for l, rs in chip.rects.items():
        a = np.array(rs or np.zeros((0, 5)), int)
        offset = put(a[:, 0], "<i2")
        for k in (1, 2, 3):
            blob.extend(a[:, k].astype("<i2").tobytes())
        blob.extend(a[:, 4].astype("<u2").tobytes())
        rects[l] = {"offset": offset, "count": len(rs)}
    types = list(CELLS)
    c = chip.cells
    cells_at = put([v[0] for v in c], "<i2")
    blob.extend(np.array([v[1] for v in c], "<i2").tobytes())
    blob.extend(np.array([types.index(v[2]) for v in c], "u1").tobytes())
    blob.extend(np.array([v[3] for v in c], "u1").tobytes())
    g = np.array(chip.gates, int)
    gates_at = put(g[:, 0], "<i2")
    for k in (1, 2, 3):
        blob.extend(g[:, k].astype("<i2").tobytes())
    blob.extend(g[:, 4].astype("u1").tobytes())
    while len(blob) % 2:
        blob.append(0)
    blob.extend(g[:, 5].astype("<u2").tobytes())

    where = [[w, b] if w >= 0 else None for w, b in zip(gates["netWord"], gates["netBit"])]
    titles = {u["id"]: u for u in netlist["units"]}
    chip_json = {
        "standin": True, "lambda_um": 0.15, "die": {"w": DIE_W, "h": DIE_H}, "row_h": ROW_H, "layers": LAYERS,
        "nets": chip.nets, "netG": where + [None] * (len(chip.nets) - len(where)),
        "netT": [transistor_net[n] for n in chip.nets], "rects": rects,
        "cells": {"types": types, "widths": [drawings[t][0] for t in types], "offset": cells_at, "count": len(c), "names": chip.names},
        "transistors": {"offset": gates_at, "count": len(chip.gates)},
        "units": [{**titles[u], "x": b[0], "y": b[1], "w": b[2] - b[0], "h": b[3] - b[1]} for u, b in chip.units.items()],
        "macros": macros, "macroKinds": MACRO_KINDS,
        "templates": {n: {"w": w, "h": h, "rects": [list(s) for s in rs]} for n, (w, h, rs) in TEMPLATES.items()},
        "pads": pads}
    with open(os.path.join(out, "chip.json"), "w") as f:
        json.dump(chip_json, f, separators=(",", ":"))
    with open(os.path.join(out, "chip.bin"), "wb") as f:
        f.write(blob)


if __name__ == "__main__":
    main(*sys.argv[1:])
