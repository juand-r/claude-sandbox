"""The supply wires: row rails, vertical straps, horizontal straps, ring, pad links.

    m1   rail on every row boundary, gnd below an unflipped row, vdd above it
    m4   vertical straps, one pair per ROM bank, over the whole right side;
         a via stack joins a strap to every rail of its net that it crosses,
         except where the stack would stand in the way of a register line
    m5   horizontal straps in the channels between the blocks
    ring around everything, gnd inside, vdd outside: m4 at the sides, m5 at
         top and bottom, joined at the corners

Supply pins of macros are not handled here. They are connected by the router,
which starts from these shapes.
"""
from floorplan import PITCH
from rules import METAL_SPACE, WIRE

RAIL_W = 8                   # rails of neighbouring rows overlap completely
CUT_STEP = 6                 # centre distance of vias in an array: 2 wide, 4 apart
CUTS = ("v1", "v2", "v3", "v4")
NET_OF_RAIL = {0: ("gnd", "vdd"), 1: ("vdd", "gnd")}     # flip -> (bottom rail, top rail)


def rails(fp):
    """[(net, y, x0, x1)] without duplicates; pieces of neighbouring rows are joined."""
    spans = {}
    for r in fp["rows"]:
        for net, y in zip(NET_OF_RAIL[r["flip"]], (r["y"], r["y"] + fp["row_h"])):
            spans.setdefault((y, net), []).extend(tuple(s) for s in r["x"])
    out = []
    for (y, net), pieces in sorted(spans.items()):
        pieces.sort()
        x0, x1 = pieces[0]
        for a, b in pieces[1:]:
            if a <= x1:
                x1 = max(x1, b)
            else:
                out.append((net, y, x0, x1))
                x0, x1 = a, b
        out.append((net, y, x0, x1))
    by_y = {}
    for net, y, x0, x1 in out:
        for other, a, b in by_y.get(y, []):
            assert other == net or b < x0 or a > x1, f"two supplies on one rail at y = {y}"
        by_y.setdefault(y, []).append((net, x0, x1))
    return out


def array(cut, x0, y0, x1, y1):
    """Vias filling a rectangle, at least 1 inside its edges."""
    nx, ny = (x1 - x0 - 4) // CUT_STEP + 1, (y1 - y0 - 4) // CUT_STEP + 1
    left, low = (x0 + x1 - CUT_STEP * (nx - 1)) // 2, (y0 + y1 - CUT_STEP * (ny - 1)) // 2
    return [[cut, left + CUT_STEP * i, low + CUT_STEP * j] for i in range(nx) for j in range(ny)]


def supply(fp, lines=()):
    """{net: {"rects", "vias"}}. lines: vertical m2 wires (x, y0, y1) that are there already."""
    reach = int(METAL_SPACE["m2"]) + WIRE // 2
    out = {n: {"rects": [], "vias": []} for n in ("vdd", "gnd")}
    row_rails = rails(fp)
    for net, y, x0, x1 in row_rails:
        out[net]["rects"].append(["m1", x0, y - RAIL_W // 2, x1, y + RAIL_W // 2])

    ring, w, gap = fp["ring"], fp["ring"]["w"], fp["ring"]["gap"]
    frame = {}
    for net, off in (("gnd", 0), ("vdd", w + gap)):
        x0, y0, x1, y1 = ring["x0"] - off, ring["y0"] - off, ring["x1"] + off, ring["y1"] + off
        frame[net] = (x0, y0, x1, y1)                          # inner edge of this ring
        sides = [["m4", x0 - w, y0 - w, x0, y1 + w], ["m4", x1, y0 - w, x1 + w, y1 + w]]
        ends = [["m5", x0 - w, y0 - w, x1 + w, y0], ["m5", x0 - w, y1, x1 + w, y1 + w]]
        out[net]["rects"] += sides + ends
        for s in sides:
            for e in ends:
                out[net]["vias"] += array("v4", s[1], e[2], s[3], e[4])

    straps = []
    for net, c, width in fp["straps"]:
        x0, x1 = c - width // 2, c + width // 2
        fx0, fy0, fx1, fy1 = frame[net]
        out[net]["rects"].append(["m4", x0, fy0 - w, x1, fy1 + w])
        out[net]["vias"] += array("v4", x0, fy0 - w, x1, fy0) + array("v4", x0, fy1, x1, fy1 + w)
        straps.append((net, x0, x1))
        for rnet, y, a, b in row_rails:
            passing = any(lo < y < hi and x0 - reach < x < x1 + reach for x, lo, hi in lines)
            if rnet == net and a <= x0 and b >= x1 and not passing:
                for layer in ("m2", "m3"):
                    out[net]["rects"].append([layer, x0, y - 2, x1, y + 2])
                for cut in CUTS[:3]:
                    out[net]["vias"] += array(cut, x0, y - 2, x1, y + 2)

    for net, y, height in fp["cross_straps"]:
        x1 = frame[net][2] + w                                 # as far as the right side of its ring
        x0 = min(a for n, a, _ in straps if n == net)
        y0, y1 = y - height // 2, y + height // 2
        out[net]["rects"].append(["m5", x0, y0, x1, y1])
        for n, a, b in straps + [(net, x1 - w, x1)]:
            if n == net:
                out[net]["vias"] += array("v4", a, y0, b, y1)

    for net in ("vdd", "gnd"):                                 # wide links from the pads to the ring
        px, py, pw, ph = fp["pads"][net]
        x1 = frame[net][2]
        y0 = (py + ph // 2 - w // 2) // PITCH * PITCH
        out[net]["rects"].append(["m5", x1, y0, px + 10, y0 + w])
        out[net]["vias"] += array("v4", x1, y0, x1 + w, y0 + w)
    return out
