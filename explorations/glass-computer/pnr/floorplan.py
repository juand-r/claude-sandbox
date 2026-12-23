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
    |       |  memctl | tabsel    | timer tone keys |   |
    |       |         | tab0 tab1 |                 |   |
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

# Units with one row per bit, and the blocks they form. The datapath stands from left to
# right in the order with the shortest wires that annealing whole units has found
# (place.py --free-order). The units that talk to the RAM are next to it, and the registers
# are at the outer edge. In the order of section 3 of the contract the registers are in the
# middle, and all wires between program counter and results have to cross them. That takes
# 12 % more wire when read from right to left.
DATAPATH = ["storealign", "memctl", "shifter", "compare", "adder", "loadalign", "opsel", "logic", "result",
            "pc", "pcinc", "target", "imm", "regs"]
SMALL_UNITS = ["timer", "tone", "keys"]      # these have bit rows of their own, at the bottom

# Areas for cells that belong to no bit row. Units that are not listed use the
# control rows next to the datapath.
AREA_OF_UNIT = {"romsel": "strip", "decode": "decode", "memctl": "memctl", "tabsel": "tabsel",
                **{u: u for u in SMALL_UNITS}}
# The bit cells of these units belong to the read lines of the ROM and of the tables. They
# stand side by side in one row next to the memory, bit 0 at the left as in the memory.
ACROSS = ["romsel", "tabsel"]
PINS_BELOW, PINS_ABOVE = 0, 2        # orientations of a ROM bank

# Share of an area that cells may cover, counting CELL_ROOM beside each of them.
FILL = {"strip": 0.88, "decode": 0.84, "control": 0.80, "memctl": 0.62, "tabsel": 0.70,
        **{u: 0.70 for u in SMALL_UNITS}}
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
SMALL_GAP = 8 * PITCH        # least space between the small units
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


def write(build, name, data):
    """Write build/NAME.json in one step, because others may be reading it."""
    path = os.path.join(build, name + ".json")
    with open(path + ".new", "w") as f:
        json.dump(data, f)
    os.replace(path + ".new", path)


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
    groups = [DATAPATH] + [[u] for u in SMALL_UNITS]
    lost = {c[3] for c in netlist["cells"] if in_bit_row(c[3], c[4])} - {u for units in groups for u in units}
    assert not lost, f"units with bit rows but no place in the floorplan: {sorted(lost)}"
    blocks = []
    for units in groups:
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
    widest = collections.Counter()
    for _, typ, _, unit, bit in netlist["cells"]:
        if is_free(unit, bit):
            w = abstract["cells"][typ]["w"] + CELL_ROOM * PITCH
            need[area_of(unit)] += w
            widest[area_of(unit)] = max(widest[area_of(unit)], w)
    datapath, *small = make_blocks(netlist, abstract)
    bits = datapath["bits"]

    # ---- widths. The right side is divided into columns as wide as a ROM bank
    # plus a gap. The supply straps run in the gaps. At the bottom the RAM control
    # stands in the first columns, the tables in the next ones, and the small units
    # share the rest.
    bank_w = up(rom["w"])
    table_rows = up(rom["h"] + 2 * PITCH, row_h) // row_h
    least_rows = max([table_rows + 1] + [b["bits"] for b in small])
    ctl_columns = up(need["memctl"] / FILL["memctl"] / least_rows, bank_w) // bank_w
    for b in small:                                 # free cells at the left, then the bit rows
        area = b["name"]
        b["free_w"] = max(up(need[area] / FILL[area] / b["bits"]), widest[area])
        b["w"] = b["free_w"] + up(b["used"] / FILL_SMALL)
    small_w = sum(b["w"] + SMALL_GAP for b in small) + SMALL_GAP
    n_col = max(per_row, ctl_columns + len(tables) + -(-small_w // (bank_w + BANK_GAP)))
    margin = up(EDGE + 2 * RING_W + 3 * RING_GAP)
    pitch = max(bank_w + BANK_GAP, up(datapath["used"] / FILL_DATAPATH / n_col))
    gap = pitch - bank_w
    inset = up(gap // 2)                            # a bank stands in the middle of its column
    right_w = n_col * pitch
    x0 = up(margin + ram["w"] + RAM_CHANNEL)
    x1 = x0 + right_w
    die_w = x1 + RIGHT_CHANNEL + margin + PAD + EDGE

    # ---- rows, from the bottom of the right side upwards
    macros, rows, across, y = {}, [], [], margin

    def add_rows(n, area):
        """n rows over the full width; area: name of the free area, or None."""
        nonlocal y
        for k in range(n):
            rows.append({"y": y, "flip": len(rows) % 2, "x": [[x0, x1]], "areas": [[x0, x1, area]] if area else []})
            y += row_h

    count = lambda a, width, share=1.0: math.ceil(need[a] * share / FILL[a] / width)
    above, below = max(count("control", right_w, 0.5), 1), max(count("control", right_w, 0.5), 1)
    strip = max(count("strip", right_w), 2)
    strip += strip % 2                              # one half for each row of banks
    decode = count("decode", right_w)
    tables_x = x0 + ctl_columns * pitch, x0 + (ctl_columns + len(tables)) * pitch
    bottom_rows = max(least_rows, table_rows + 1 + count("tabsel", tables_x[1] - tables_x[0]))
    height = 2 * up(rom["h"]) + 4 * CHANNEL + (bottom_rows + below + bits + above + decode + 1 + strip) * row_h
    bottom_rows += max(0, room_below(ram) + up(ram["h"]) - height) // row_h      # the RAM is taller: more room at the bottom

    add_rows(bottom_rows, None)
    # The RAM control: a block beside the pins of the RAM, as high as its gates need.
    ctl_x = [x0 + inset, tables_x[0] - gap + inset]
    ctl_rows = min(count("memctl", ctl_x[1] - ctl_x[0]), bottom_rows)
    heights = [y for p, points in ram["pins"].items() if p not in ("vdd", "gnd") for _, _, y in points]
    middle = (margin + room_below(ram) + sum(heights) / len(heights) - rows[0]["y"]) / row_h
    first = min(max(round(middle - ctl_rows / 2), 0), bottom_rows - ctl_rows)
    for r in rows[first:first + ctl_rows]:
        r["areas"].append([*ctl_x, "memctl"])
    for i, name in enumerate(tables):
        macros[name] = [tables_x[0] + i * pitch + inset, margin, PINS_ABOVE]
    for r in rows[:table_rows]:                     # no rows where the tables stand
        r["x"] = [[x0, tables_x[0]], [tables_x[1], x1]]
    across.append({"unit": "tabsel", "x0": tables_x[0], "x1": tables_x[1], "row0": table_rows})
    for r in rows[table_rows + 1:]:
        r["areas"].append([*tables_x, "tabsel"])
    # The small units hang below the datapath, with equal spaces between them.
    space = (x1 - tables_x[1] - sum(b["w"] for b in small)) // (len(small) + 1) // PITCH * PITCH
    x = tables_x[1] + space
    for b in small:
        b.update(x0=x + b["free_w"], x1=x + b["w"], row0=bottom_rows - b["bits"])
        for r in rows[b["row0"]:]:
            r["areas"].append([x, b["x0"], b["name"]])
        x += b["w"] + space
    add_rows(below, "control")
    datapath.update(x0=x0, x1=x1, row0=len(rows))
    add_rows(bits, None)
    add_rows(above, "control")
    add_rows(decode, "decode")
    across.append({"unit": "romsel", "x0": x0, "x1": x1, "row0": len(rows)})
    add_rows(1, None)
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
    write(a.build, "floorplan", fp)
    rows_in = collections.Counter(name for r in fp["rows"] for _, _, name in r["areas"])
    print(f"die {fp['die'][0]} x {fp['die'][1]}, {len(fp['rows'])} rows, rows with an area: {dict(rows_in)}")
    for b in fp["blocks"]:
        print(f"  {b['name']:10s} {b['bits']:2d} bits, columns {b['used']} of {b['x1'] - b['x0']} wide, at x = {b['x0']}, row {b['row0']}")
