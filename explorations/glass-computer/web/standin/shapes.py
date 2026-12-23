"""Stand-in drawings of the standard cells and the memory blocks.

These are not the layouts of the chip. They have the right transistors (taken
from hw/cells.py) and plausible wiring, so that the page can be built before the
real layouts exist. Nothing here is checked against design rules.

Every shape is (layer, x0, y0, x1, y1, node) in lambda, as in section 7.8 of
docs/ARCHITECTURE.md.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "hw"))
from cells import CELLS, GND, VDD, stage_fets  # noqa: E402

ROW_H = 80
N_Y = (12, 20)              # n diffusion of a standard cell, 8 high
P_Y = (52, 68)              # p diffusion, 16 high
TRACKS = (28, 36, 44)       # heights at which metal 1 may run sideways inside a cell
# Order in which the n transistors of a register bit share their diffusion:
# write port, pull-down, pull-down, write port, then the two read stacks.
EXTRA_ORDER = {"REGBIT": (2, 0, 1, 3, 4, 5, 7, 6)}


def box(cx, cy, w, h):
    return cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2


def _orient(fet, left):
    """(left node, right node) of a transistor, starting from node `left` if possible."""
    return (fet.d, fet.s) if fet.d == left else (fet.s, fet.d)


def draw_cell(cell):
    """Returns (width, shapes, gates, pins) for one standard cell.

    gates: (x0, y0, x1, y1, kind, gate node). pins: {pin: [(x, y), ...]}.
    Gates stand 8 apart with room for a contact between them. Column k of
    contacts is at x = 4 + 8k, gate k is at x = 8 + 8k.
    """
    shapes, gates = [], []
    contacts = {}                       # node -> [(x, y, row)]
    poly_at = {}                        # node -> [gate x]
    stages = [stage_fets(o, e, cell.fingers.get(o, 1)) for o, e in cell.stages]
    if cell.extra:
        stages.append(list(cell.extra))
    col = 0
    right = {"n": None, "p": None}      # node at the right end of each diffusion so far

    def contact(node, x, row):
        y = (N_Y[0] + N_Y[1]) // 2 if row == "n" else (P_Y[0] + P_Y[1]) // 2 - 2
        contacts.setdefault(node, []).append((x, y, row))

    for fets in stages:
        n = [f for f in fets if f.kind == "n"]
        p = [f for f in fets if f.kind == "p"]
        if cell.extra:                  # line up each p transistor with an n transistor of the same gate
            n = [n[i] for i in EXTRA_ORDER.get(cell.name, range(len(n)))]
            spare = list(p)
            p = [next((spare.pop(k) for k, f in enumerate(spare) if f.g == m.g), None) for m in n] + spare
        for i in range(max(len(n), len(p))):
            pair = {"n": n[i] if i < len(n) else None, "p": p[i] if i < len(p) else None}
            fits = all(f is None or right[r] is None or right[r] in (f.s, f.d) for r, f in pair.items())
            if col and not fits:
                col += 1                                    # leave a gap in the diffusion
                right = {"n": None, "p": None}
            gx = 8 + 8 * col
            for r, f in pair.items():
                if f is None:
                    right[r] = None
                    continue
                y0, y1 = N_Y if r == "n" else P_Y
                y1 = y0 + f.w
                if right[r] is None:
                    nxt = [f2 for f2 in (n if r == "n" else p)[i + 1:i + 2] if f2]
                    start = f.d if nxt and f.s in (nxt[0].s, nxt[0].d) and f.d not in (nxt[0].s, nxt[0].d) else f.s
                    if nxt and f.d in (nxt[0].s, nxt[0].d):
                        start = f.s
                    a, b = _orient(f, start)
                    shapes.append((r + "diff", gx - 7, y0, gx - f.l // 2, y1, a))
                    contact(a, gx - 4, r)
                else:
                    a, b = _orient(f, right[r])
                shapes.append((r + "diff", gx + f.l // 2, y0, gx + 7, y1, b))
                shapes.append((r + "diff", gx - f.l // 2, y0, gx + f.l // 2, y1, None))
                gates.append((gx - f.l // 2, y0, gx + f.l // 2, y1, f.kind, f.g))
                contact(b, gx + 4, r)
                right[r] = b
            both = pair["n"] and pair["p"] and pair["n"].g == pair["p"].g
            if both:
                shapes.append(("poly", gx - 1, N_Y[0] - 3, gx + 1, P_Y[1] + 3, pair["n"].g))
                poly_at.setdefault(pair["n"].g, []).append(gx)
            else:
                for r, f in pair.items():
                    if f:
                        y0, y1 = N_Y if r == "n" else P_Y
                        shapes.append(("poly", gx - f.l // 2, y0 - 3, gx + f.l // 2, max(y0 + f.w + 3, 26) if r == "n" else y1 + 3, f.g))
                        poly_at.setdefault(f.g, []).append(gx)
            col += 1
    width = 8 * (col + 1)

    # Contacts to rails go straight down or up; other nodes run sideways on a free track.
    used = {t: [] for t in TRACKS}
    pins = {}
    outputs = set(cell.outputs) | set(cell.inout) | (set(cell.inputs) & set(contacts))
    for node, cs in contacts.items():
        internal = node not in (GND, VDD) and node not in poly_at and node not in outputs
        if internal and len(cs) <= 2:
            continue                                        # a series node needs no metal
        for x, y, r in cs:
            shapes += [("cont", *box(x, y, 2, 2), node), ("m1", *box(x, y, 4, 4), node)]
            if node == GND:
                shapes.append(("m1", x - 2, 0, x + 2, y + 2, node))
            elif node == VDD:
                shapes.append(("m1", x - 2, y - 2, x + 2, ROW_H, node))
    for node in sorted({*contacts, *poly_at} - {GND, VDD}, key=lambda s: (s not in outputs, s)):
        cs = contacts.get(node, [])
        gx = poly_at.get(node, [])
        if node not in poly_at and node not in outputs:
            continue
        xs = [c[0] for c in cs] + [g - 4 if node in cell.inputs else g for g in gx[:4]]
        lo, hi = min(xs) - 2, max(xs) + 2
        track = next((t for t in TRACKS if all(hi + 2 < a or lo - 2 > b for a, b in used[t])), TRACKS[1])
        used[track].append((lo, hi))
        shapes.append(("m1", lo, track - 2, hi, track + 2, node))
        for x, y, r in cs:
            shapes.append(("m1", x - 2, min(y, track) - 2, x + 2, max(y, track) + 2, node))
        for g in gx[:4]:
            px = g - 4 if node in cell.inputs else g
            shapes += [("poly", min(px, g) - 2, track - 2, g + 2, track + 2, node), ("cont", *box(px, track, 2, 2), node)]
        if node in cell.pins:
            pins[node] = [((min(xs) - 4) // 8 * 8 + 4, track)]
    shapes += [("m1", 0, -4, width, 4, GND), ("m1", 0, ROW_H - 4, width, ROW_H + 4, VDD)]
    shapes += [("ptap", 1, -2, width - 1, 2, GND), ("ntap", 1, ROW_H - 2, width - 1, ROW_H + 2, VDD)]
    shapes += [("cont", *box(x, y, 2, 2), n) for x in range(4, width, 8) for y, n in ((0, GND), (ROW_H, VDD))]
    shapes.append(("nwell", 0, 42, width, ROW_H + 6, None))
    for p in cell.pins:
        assert p in pins, (cell.name, p, "has no pin shape")
    return width, shapes, gates, pins


# ---------------------------------------------------------------------------
# Memory templates. The last entry of a shape is the role of the node inside the
# array: see "Memory blocks" in web/README.md.

def ram_cell():
    """Six-transistor cell, 26 x 52. Turning it by half a turn swaps q and qb."""
    half = [
        # n side of the first inverter: bit line, access gate, q, pull-down, ground
        ("ndiff", 0, 8, 7, 12, "bl"), ("ndiff", 9, 8, 11, 12, "q"), ("ndiff", 11, 4, 17, 12, "q"),
        ("ndiff", 19, 4, 26, 12, "gnd"), ("ndiff", 7, 8, 9, 12, None), ("ndiff", 17, 4, 19, 12, None),
        # p side: q, weak pull-up, supply
        ("pdiff", 11, 18, 16, 22, "q"), ("pdiff", 20, 18, 26, 22, "vdd"), ("pdiff", 16, 18, 20, 22, None),
        # the gate of this inverter is the other node
        ("poly", 17, 2, 19, 31, "qb"), ("poly", 16, 16, 20, 24, "qb"), ("poly", 16, 27, 20, 31, "qb"),
        ("poly", 7, 0, 9, 14, "wl"), ("poly", 6, 0, 10, 4, "wl"),
        ("cont", 3, 9, 5, 11, "bl"), ("cont", 12, 7, 14, 9, "q"), ("cont", 12, 19, 14, 21, "q"),
        ("cont", 23, 7, 25, 9, "gnd"), ("cont", 23, 19, 25, 21, "vdd"), ("cont", 17, 28, 19, 30, "qb"),
        ("cont", 7, 1, 9, 3, "wl"),
        ("m1", 2, 8, 6, 12, "bl"), ("m1", 11, 6, 15, 25, "q"), ("m1", 6, 21, 11, 25, "q"),
        ("m1", 22, 6, 26, 10, "gnd"), ("m1", 22, 18, 26, 22, "vdd"), ("m1", 6, 0, 10, 4, "wl"),
        ("v1", 3, 9, 5, 11, "bl"), ("v1", 12, 13, 14, 15, "q"), ("v1", 7, 1, 9, 3, "wl"),
        ("m2", 2, 0, 6, 52, "bl"), ("m2", 7, 0, 10, 28, "wl"),
        ("v2", 7, 25, 9, 27, "wl"),
        ("m3", 0, 6, 26, 10, "gnd"), ("m3", 0, 18, 26, 22, "vdd"),
    ]
    swap = {"q": "qb", "qb": "q", "bl": "blb"}
    other = [(l, 26 - x1, 52 - y1, 26 - x0, 52 - y0, swap.get(n, n)) for l, x0, y0, x1, y1, n in half
             if not (l == "v1" and n == "q")]
    wells = [("nwell", 0, 14, 26, 38, None)]
    middle = [("m3", 0, 24, 26, 28, "wl"),
              ("m2", 11, 12, 15, 16, "q"), ("v2", 12, 13, 14, 15, "q"), ("m3", 11, 12, 15, 16, "q")]
    return 26, 52, wells + half + other + middle


def ram_plate():
    """What sits on top of a cell in the 144 screen rows: the stripe of the pixel."""
    return 26, 52, [("v3", 12, 13, 14, 15, "q"), ("m4", 11, 12, 15, 16, "q"), ("v4", 12, 13, 14, 15, "q"),
                    ("m5", 1, 1, 25, 51, "q")]


def rom_cell():
    """One bit of the program memory without its transistor: 8 x 8."""
    return 8, 8, [("ndiff", 0, 0, 8, 1, "gnd"), ("poly", 0, 3, 8, 5, "r"), ("m2", 2, 0, 6, 8, "bl")]


def rom_one():
    """The transistor that makes the bit a one."""
    return 8, 8, [("ndiff", 2, 1, 6, 3, "gnd"), ("ndiff", 2, 3, 6, 5, None), ("ndiff", 2, 5, 6, 8, "bl"),
                  ("cont", 3, 6, 5, 8, "bl"), ("m1", 2, 5, 6, 8, "bl"), ("v1", 3, 6, 5, 8, "bl")]


def decoder(pitch):
    """One address bit of a row decoder: the true line, the complement, and the row line."""
    m = pitch // 2
    return 16, pitch, [("m2", 2, 0, 6, pitch, "at"), ("m2", 10, 0, 14, pitch, "ac"),
                       ("ndiff", 0, 0, 16, 1, "gnd"), ("m1", 0, m, 16, m + 3, "r")]


def decoder_fet(pitch, line):
    """Pulls the row line low when the address line `line` is high."""
    m = pitch // 2
    return 8, pitch, [("ndiff", 0, 0, 3, m + 2, "gnd"), ("ndiff", 3, m - 2, 5, m + 2, None),
                      ("ndiff", 5, m - 2, 8, m + 2, "r"), ("poly", 3, m - 4, 5, m + 4, line),
                      ("cont", 5, m, 7, m + 2, "r"), ("cont", 3, m - 4, 5, m - 2, line)]


def rom_foot():
    """Below a column: the pass transistor to the shared line."""
    return 8, 48, [("ndiff", 0, 30, 8, 38, "bl"), ("ndiff", 0, 28, 8, 30, None), ("ndiff", 0, 20, 8, 28, "gbl"),
                   ("poly", 0, 28, 8, 30, "en"), ("cont", 3, 33, 5, 35, "bl"), ("cont", 3, 22, 5, 24, "gbl"),
                   ("m1", 2, 32, 6, 48, "bl"), ("m1", 2, 21, 6, 25, "gbl"), ("v1", 3, 22, 5, 24, "gbl"),
                   ("m2", 2, 38, 6, 48, "bl"), ("m2", 2, 0, 6, 25, "gbl")]


def rom_head():
    """Above a column: the weak pull-up."""
    return 8, 32, [("nwell", 0, 2, 8, 32, None), ("pdiff", 2, 6, 6, 12, "bl"), ("pdiff", 2, 12, 6, 20, None),
                   ("pdiff", 2, 20, 6, 27, "vdd"), ("poly", 0, 12, 8, 20, "gnd"), ("cont", 3, 8, 5, 10, "bl"),
                   ("cont", 3, 23, 5, 25, "vdd"), ("m1", 2, 6, 6, 11, "bl"), ("m1", 0, 22, 8, 26, "vdd"),
                   ("v1", 3, 8, 5, 10, "bl"), ("m2", 2, 0, 6, 11, "bl")]


def row_driver():
    """Two inverters that drive the word line of a RAM row: 40 x 52."""
    s = [("nwell", 20, 0, 40, 52, None)]
    for y, g, o in ((8, "r", "rn"), (30, "rn", "wl"), (38, "rn", "wl")):
        s += [("ndiff", 4, y - 5, 14, y - 1, "gnd"), ("ndiff", 4, y - 1, 14, y + 1, None), ("ndiff", 4, y + 1, 14, y + 5, o),
              ("pdiff", 22, y - 5, 38, y - 1, "vdd"), ("pdiff", 22, y - 1, 38, y + 1, None), ("pdiff", 22, y + 1, 38, y + 5, o),
              ("poly", 1, y - 1, 40, y + 1, g), ("cont", 8, y - 4, 10, y - 2, "gnd"), ("cont", 8, y + 2, 10, y + 4, o),
              ("cont", 28, y - 4, 30, y - 2, "vdd"), ("cont", 28, y + 2, 30, y + 4, o), ("m1", 6, y + 1, 32, y + 5, o)]
    return 40, 52, s + [("m2", 32, 24, 36, 46, "wl"), ("m3", 30, 24, 40, 28, "wl")]


def ram_column():
    """Column circuits below the cells: pull-ups, write transistors, sense inverter. 26 x 300."""
    s = [("nwell", 0, 258, 26, 298, None), ("m2", 2, 0, 6, 300, "bl"), ("m2", 20, 0, 24, 300, "blb"),
         ("poly", 0, 270, 26, 278, "gnd"), ("m1", 0, 288, 26, 292, "vdd")]
    for x, n in ((2, "bl"), (20, "blb")):
        s += [("pdiff", x, 262, x + 4, 270, n), ("pdiff", x, 270, x + 4, 278, None), ("pdiff", x, 278, x + 4, 294, "vdd"),
              ("cont", x + 1, 264, x + 3, 266, n), ("cont", x + 1, 289, x + 3, 291, "vdd"),
              ("m1", x, 263, x + 4, 267, n), ("v1", x + 1, 264, x + 3, 266, n)]
    for y, n, d in ((200, "blb", "d"), (150, "bl", "dn")):
        s += [("ndiff", 5, y, 21, y + 6, "gnd"), ("ndiff", 5, y + 6, 21, y + 8, None), ("ndiff", 5, y + 8, 21, y + 14, "wa"),
              ("ndiff", 5, y + 14, 21, y + 16, None), ("ndiff", 5, y + 16, 21, y + 22, n),
              ("poly", 2, y + 6, 24, y + 8, d), ("poly", 0, y + 14, 26, y + 16, "we"),
              ("cont", 12, y + 2, 14, y + 4, "gnd"), ("cont", 12, y + 18, 14, y + 20, n),
              ("m1", 8, y + 17, 24 if n == "blb" else 18, y + 21, n), ("m1", 0, y + 1, 26, y + 5, "gnd"),
              ("m3", 0, y + 10, 26, y + 14, d)]
    s += [("ndiff", 5, 40, 13, 46, "gnd"), ("ndiff", 5, 46, 13, 48, None), ("ndiff", 5, 48, 13, 54, "x"),
          ("pdiff", 5, 84, 21, 90, "x"), ("pdiff", 5, 90, 21, 92, None), ("pdiff", 5, 92, 21, 98, "vdd"),
          ("poly", 3, 46, 23, 48, "blb"), ("poly", 3, 90, 23, 92, "blb"), ("m1", 7, 49, 11, 89, "x"),
          ("cont", 8, 50, 10, 52, "x"), ("cont", 8, 86, 10, 88, "x"), ("nwell", 0, 78, 26, 104, None),
          ("ndiff", 5, 10, 13, 16, "gnd"), ("ndiff", 5, 16, 13, 18, None), ("ndiff", 5, 18, 13, 24, "xa"),
          ("ndiff", 5, 24, 13, 26, None), ("ndiff", 5, 26, 13, 32, "rdl"),
          ("poly", 3, 16, 22, 18, "x"), ("poly", 0, 24, 26, 26, "ws"), ("m3", 0, 28, 26, 32, "rdl"), ("m1", 0, 8, 26, 12, "gnd")]
    return 26, 300, s


TEMPLATES = {
    "ram_cell": ram_cell(), "ram_plate": ram_plate(), "ram_dec": decoder(52), "ram_dec_at": decoder_fet(52, "at"), "ram_dec_ac": decoder_fet(52, "ac"),
    "ram_driver": row_driver(), "ram_column": ram_column(),
    "rom_cell": rom_cell(), "rom_one": rom_one(), "rom_dec": decoder(8), "rom_dec_at": decoder_fet(8, "at"), "rom_dec_ac": decoder_fet(8, "ac"),
    "rom_foot": rom_foot(), "rom_head": rom_head(),
}


if __name__ == "__main__":
    for c in CELLS.values():
        w, shapes, gates, pins = draw_cell(c)
        print(f"{c.name:7s} width {w:4d}  {len(shapes):3d} shapes  {len(gates):3d} transistors  pins {pins}")
