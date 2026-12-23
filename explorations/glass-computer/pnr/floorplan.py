"""Floorplan of the chip: where the memories, the rows of standard cells, the
supply straps and the pads go. Section 5 of docs/ARCHITECTURE.md as data.

    python pnr/floorplan.py            build/netlist.json + build/abstract.json -> build/floorplan.json

    +-------+--------------------------------------+---+
    |       |  rom0  ...  rom7                     |   |
    |       |  strip: address gates (romsel)       | p |
    |  ram  |  rom8  ...  rom15                    | a |
    |       |  decoder rows                        | d |
    |       |  control rows                        | s |
    |       |  datapath, one row per bit, 31 at top|   |
    |       |  control rows                        |   |
    |       |  memctl tab0 tab1 tabsel timer tone keys |
    +-------+--------------------------------------+---+

All numbers are in lambda. The routing grid has its points at 4 + 8i, so every
origin is a multiple of 8. Sizes come from build/abstract.json; only the gaps
and the reserves for wiring are chosen here.

A ROM bank has its pins at one short edge. Orientation 0 is the form with the pins
at the bottom, orientation 2 the form with the pins at the top (layout/rom.py). In
both, row 0 of the program is at the top. The lower banks and the tables have their
pins at the top: towards the address gates and towards the datapath.
"""
import argparse
import collections
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(HERE, "..", "build")

PITCH = 8

# Units with one row per bit, and the blocks they form. The datapath has the
# order of section 3 of the contract, read from right to left: so the units that
# talk to the RAM stand next to it. Measured on the first netlist, this costs 8 %
# more wire than the best order the annealer finds when it may exchange units;
# the same order from left to right costs 18 %.
DATAPATH = ["memctl", "storealign", "loadalign", "result", "shifter", "logic", "compare", "adder",
            "opsel", "regs", "imm", "target", "pcinc", "pc"]
SMALL_BLOCKS = [["tabsel"], ["timer"], ["tone"], ["keys"]]

# Areas for cells that belong to no bit row. Units that are not listed use the
# control rows next to the datapath.
AREA_OF_UNIT = {"romsel": "strip", "decode": "decode", "memctl": "memctl", "tabsel": "tabsel",
                "timer": "small", "tone": "small", "keys": "small"}
# The bit cells of these units (read line to instruction bit) stand side by side in
# one row under the ROM, bit 0 at the left as in the ROM.
ACROSS = ["romsel"]
PINS_BELOW, PINS_ABOVE = 0, 2        # orientations of a ROM bank

# Share of an area that cells may cover, counting CELL_ROOM beside each of them.
FILL = {"strip": 0.88, "decode": 0.84, "control": 0.80, "memctl": 0.62, "tabsel": 0.62}
FILL_DATAPATH = 0.86
FILL_SMALL = 0.80
CELL_ROOM = 1                # grid steps kept free beside every free cell

# Supply straps: pairs (vdd, gnd) of metal 4 wires in the gaps between the ROM
# banks, running over the whole right side of the chip.
STRAP_W = 10                 # not wider than 10, else the wide-metal spacing rule applies
STRAP_STEP = 3 * PITCH       # distance between the two straps of a pair
BANK_GAP = 8 * PITCH         # holds a strap pair and a few free tracks for wires passing the ROMs

RING_W = 40                  # width of each of the two supply rings
RING_GAP = 2 * PITCH         # between the rings, and between ring and neighbours
CHANNEL = 12 * PITCH         # free height above and below the ROM rows for wires
WIRES_BELOW = 0.75           # tracks of height per pin that leaves a macro downwards (two layers share them)
RAM_CHANNEL = 32 * PITCH     # free width between RAM and the right side
RIGHT_CHANNEL = 10 * PITCH   # free width between the right side and the ring
PAD, PAD_GAP = 400, 80       # bond pads: 60 micrometres square
EDGE = 80                    # from pads and rings to the die edge
PAD_ORDER = ["halted", "fault", "clk", "reset", "spk", "key[0]", "key[1]", "key[2]", "key[3]", "key[4]", "key[5]",
             "vdd", "gnd"]   # from top to bottom


def up(v, step=PITCH):
    """Round up to a multiple of step."""
    return -(-int(math.ceil(v)) // step) * step


def load(build=BUILD):
    with open(os.path.join(build, "netlist.json")) as f:
        netlist = json.load(f)
    with open(os.path.join(build, "abstract.json")) as f:
        abstract = json.load(f)
    missing = sorted({c[1] for c in netlist["cells"]} - set(abstract["cells"]))
    assert not missing, f"cells without a layout abstract: {missing}"
    missing = sorted({m["kind"] for m in netlist["macros"]} - set(abstract["macros"]))
    assert not missing, f"macros without a layout abstract: {missing}"
    return netlist, abstract


def in_bit_row(unit, bit):
    return bit >= 0 and unit not in ACROSS


def is_free(unit, bit):
    return bit < 0


def area_of(unit):
    return AREA_OF_UNIT.get(unit, "control")


def template(name):
    """Cell name without its last index: cells that do the same job for other bits share it."""
    return re.sub(r"\[\d+\]$", "[*]", name)


def columns(netlist, abstract, units):
    """Columns of the structured units: {unit: [{"w", "cells": {bit: cell name}}, ...]}.

    Cells that do the same job for different bits stand above each other. Cells
    that exist only for some bits share a column with others of the same unit
    whose bits are different, so that few places stay empty.
    """
    width = {t: c["w"] for t, c in abstract["cells"].items()}
    groups = collections.defaultdict(dict)
    for name, typ, _, unit, bit in netlist["cells"]:
        if unit not in units or not in_bit_row(unit, bit):
            continue
        key, n = (unit, template(name)), 0
        while bit in groups[(*key, n)]:
            n += 1
        groups[(*key, n)][bit] = (name, width[typ])
    out = {u: [] for u in units}
    for (unit, _, _), cells in sorted(groups.items(), key=lambda kv: (-len(kv[1]), -max(w for _, w in kv[1].values()), kv[0])):
        w = max(w for _, w in cells.values())
        for col in out[unit]:
            if not col["bits"] & cells.keys() and w <= col["w"]:
                break
        else:
            col = {"w": w, "bits": set(), "cells": {}}
            out[unit].append(col)
        col["bits"] |= cells.keys()
        col["cells"].update({b: n for b, (n, _) in cells.items()})
    return {u: [{"w": c["w"], "cells": c["cells"]} for c in cols] for u, cols in out.items()}


def make_blocks(netlist, abstract):
    """Blocks of structured units with their size in bits and the width of their columns."""
    known = {u for units in [DATAPATH] + SMALL_BLOCKS for u in units}
    lost = {c[3] for c in netlist["cells"] if in_bit_row(c[3], c[4])} - known
    assert not lost, f"units with bit rows but no place in the floorplan: {sorted(lost)}"
    blocks = []
    for units in [DATAPATH] + SMALL_BLOCKS:
        cols = columns(netlist, abstract, units)
        here = [u for u in units if cols[u]]
        if here:
            blocks.append({"name": "datapath" if units is DATAPATH else units[0], "units": here,
                           "bits": 1 + max(b for u in here for c in cols[u] for b in c["cells"]),
                           "used": sum(c["w"] for u in here for c in cols[u])})
    assert blocks[0]["name"] == "datapath"
    return blocks


def room_below(macro):
    """Free height needed under a macro for the wires of pins that can only leave it downwards."""
    down = lambda layer, y: layer in ("m2", "m4") and 2 * y < macro["h"]
    n = sum(all(down(layer, y) for layer, _, y in points) for p, points in macro["pins"].items() if p not in ("vdd", "gnd"))
    return up(n * PITCH * WIRES_BELOW) + 2 * PITCH if n else 0


def make(netlist, abstract):
    row_h = abstract["row_h"]
    assert row_h % PITCH == 0
    kinds = {m["name"]: m["kind"] for m in netlist["macros"]}
    banks = sorted((n for n in kinds if n.startswith("rom")), key=lambda n: int(n[3:]))
    tables = sorted(n for n in kinds if n.startswith("tab"))
    rom, ram = abstract["macros"]["rom"], abstract["macros"]["ram"]
    per_row = len(banks) // 2
    assert per_row * 2 == len(banks), "the ROM banks form two equal rows"

    need = collections.Counter()                   # row length that the free cells of an area need
    for _, typ, _, unit, bit in netlist["cells"]:
        if is_free(unit, bit):
            need[area_of(unit)] += abstract["cells"][typ]["w"] + CELL_ROOM * PITCH
    datapath, *small = make_blocks(netlist, abstract)
    bits = datapath["bits"]

    # ---- widths. The right side is divided into columns as wide as a ROM bank
    # plus a gap; the blocks at the bottom use the same columns, so that the
    # supply straps in the gaps reach everything.
    bank_w = up(rom["w"])
    bottom_rows = max(up(rom["h"], row_h) // row_h, max((b["bits"] for b in small), default=0))
    bottom = []                                     # (kind, name, columns, width)
    share = lambda w: -(-w // bank_w)
    for a in ("memctl", "tables", "tabsel"):
        if a == "tables":
            bottom += [("table", t, 1, bank_w) for t in tables]
        elif need[a]:
            w = max(up(need[a] / FILL[a] / bottom_rows), 160)
            bottom.append(("area", a, share(w), w))
    for b in small:
        w = up(b["used"] / FILL_SMALL)
        if bottom[-1][:2] == ("area", b["name"]) and bottom[-1][3] + w <= bottom[-1][2] * bank_w:
            bottom.append(("block", b["name"], 0, w))      # beside the free cells of the same unit
        else:
            bottom.append(("block", b["name"], share(w), w))
    n_col = max(per_row, sum(n for _, _, n, _ in bottom))
    margin = up(EDGE + 2 * RING_W + 3 * RING_GAP)
    pitch = max(bank_w + BANK_GAP, up(datapath["used"] / FILL_DATAPATH / n_col))
    gap = pitch - bank_w
    inset = up(gap // 2)                            # a bank stands in the middle of its column
    right_w = n_col * pitch
    x0 = up(margin + ram["w"] + RAM_CHANNEL)
    x1 = x0 + right_w
    die_w = x1 + RIGHT_CHANNEL + margin + PAD + EDGE

    # ---- rows, from the bottom of the right side upwards
    macros, rows, y = {}, [], margin

    def add_rows(n, area, flip0=0):
        """n rows over the full width; area: name of the free area, or None."""
        nonlocal y
        for k in range(n):
            rows.append({"y": y, "flip": (flip0 + k) % 2, "x": [[x0, x1]], "areas": [[x0, x1, area]] if area else []})
            y += row_h

    count = lambda a, share=1.0: math.ceil(need[a] * share / FILL[a] / right_w)
    above, below = max(count("control", 0.5), 1), max(count("control", 0.5), 1)
    strip = max(count("strip") + count("strip") % 2, 2)
    decode = count("decode")
    height = 2 * up(rom["h"]) + 4 * CHANNEL + (bottom_rows + below + bits + above + decode + 1 + strip) * row_h
    bottom_rows += max(0, room_below(ram) + up(ram["h"]) - height) // row_h      # the RAM is taller: more room at the bottom

    add_rows(bottom_rows, None)
    col, cuts, end = 0, [], x0
    for kind, name, n, w in bottom:
        a, b = x0 + col * pitch + inset, x0 + (col + n) * pitch - gap + inset      # inside of its columns
        if kind == "area":
            for r in rows:
                r["areas"].append([a, a + w, name])
        elif kind == "table":
            macros[name] = [a, margin, PINS_ABOVE]
            table_top = margin + up(rom["h"]) + 2 * PITCH
            cuts += [a - inset, a - inset + pitch]
        else:
            block = next(q for q in small if q["name"] == name)
            a = end + PITCH if n == 0 else a + (b - a - w) // 2 // PITCH * PITCH
            block.update(x0=a, x1=a + w, row0=0)
            for r in rows[block["bits"]:]:
                r["areas"].append([a, a + w, "small"])
        end = a + w
        col += n
    if tables:                                      # no rows where the tables stand
        for r in rows:
            if r["y"] < table_top:
                r["x"] = [[a, b] for a, b in ([x0, min(cuts)], [max(cuts), x1]) if b > a]
    add_rows(below, "control", len(rows) % 2)
    datapath.update(x0=x0, x1=x1, row0=len(rows))
    add_rows(bits, None, len(rows) % 2)
    add_rows(above, "control", len(rows) % 2)
    add_rows(decode, "decode", len(rows) % 2)
    across = {"name": "across", "units": ACROSS, "bits": bits, "x0": x0, "x1": x1, "row0": len(rows)}
    add_rows(1, None, len(rows) % 2)
    channels = []
    for k, group in enumerate((banks[per_row:], banks[:per_row])):      # the lower row first
        y += CHANNEL
        channels.append(y - CHANNEL // 2)
        for i, name in enumerate(group):
            macros[name] = [x0 + inset + i * pitch, y, PINS_ABOVE if k == 0 else PINS_BELOW]
        y += up(rom["h"])
        if k == 0:
            y += CHANNEL
            channels.append(y - CHANNEL // 2)
            add_rows(strip, "strip")
    macros["ram"] = [margin, margin + room_below(ram), 0]
    die_h = max(y, macros["ram"][1] + up(ram["h"])) + margin

    # ---- supply
    centres = [x0 + gap // 4] + [x0 + k * pitch for k in range(1, n_col)] + [x1 - gap // 4 - PITCH]
    straps = [[net, up(c) - PITCH + k * STRAP_STEP, STRAP_W] for c in centres for k, net in enumerate(("vdd", "gnd"))]
    cross = [[net, up(yy) - PITCH + k * STRAP_STEP, STRAP_W] for yy in channels for k, net in enumerate(("vdd", "gnd"))]
    ring = {"x0": margin - RING_GAP, "y0": margin - RING_GAP, "x1": x1 + RIGHT_CHANNEL, "y1": die_h - margin + RING_GAP,
            "w": RING_W, "gap": RING_GAP}

    assert sorted(PAD_ORDER) == sorted([*netlist["ports"], "vdd", "gnd"]), "PAD_ORDER does not match the ports"
    step = (die_h - margin - EDGE) // len(PAD_ORDER)
    pad = min(PAD, up(step - PAD_GAP) - PITCH)
    assert pad >= 8 * PITCH, "the pads do not fit on the right edge"
    pads = {n: [die_w - EDGE - pad, up(margin + k * step), pad, pad] for k, n in enumerate(reversed(PAD_ORDER))}

    return {"die": [die_w, die_h], "row_h": row_h, "macros": macros, "rows": rows, "blocks": [datapath] + small, "across": across,
            "straps": straps, "cross_straps": cross, "ring": ring, "right": [x0, x1], "pads": pads}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", default=BUILD)
    a = ap.parse_args()
    fp = make(*load(a.build))
    with open(os.path.join(a.build, "floorplan.json"), "w") as f:
        json.dump(fp, f)
    rows_in = collections.Counter(name for r in fp["rows"] for _, _, name in r["areas"])
    print(f"die {fp['die'][0]} x {fp['die'][1]}, {len(fp['rows'])} rows, rows with an area: {dict(rows_in)}")
    for b in fp["blocks"]:
        print(f"  {b['name']:10s} {b['bits']:2d} bits, columns {b['used']} of {b['x1'] - b['x0']} wide")
