"""Independent check of a finished placement and routing.

    python pnr/check.py            reads build/*.json, prints every problem, exit code 1 if there is one

It shares no code with the placer and the router. It reads only the netlist, the
abstracts, the design rules and the two result files, paints all metal onto a
raster of one lambda per point, and looks for

  placement   cells off the grid, outside the die, overlapping, rails of the wrong polarity
  shorts      two nets on the same point of a layer
  spacing     two nets closer than the rules allow, also next to wide metal
  blocked     wires over closed areas of macros and over metal 2 inside cells
  vias        cuts without enough metal around them, too close together, or landing on
              something that is not a pin or rail of the same net
  open nets   pins that are not joined to the rest of their net (shapes of a net are
              grouped by touching, and by vias)
  supply      rails, macro pins and pads that are not joined to vdd or gnd, and supply pins of
              macros that share a thin wire instead of having a link of their own
"""
import argparse
import collections
import json
import os
import sys

import numpy as np
from numba import njit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [os.path.join(HERE, "..", "hw"), os.path.join(HERE, "..", "layout")]      # last: layout has a check.py too
from cells import CELLS  # noqa: E402
from rules import METAL_SPACE, METAL_WIDTH, METALS, VIA_ABOVE, VIA_SIZE, VIA_SPACE, WIDE, WIDE_SPACE  # noqa: E402

GRID = 8
SUPPLY = ("vdd", "gnd")
RAIL_HALF = 2                 # at least this much rail on both sides of a row boundary
THIN = 4                      # wires of the router; straps, rings and rails are wider
SHOW = 12                     # problems printed per kind


def orient(x, y, w, h, o):
    return (w - x if o & 1 else x), (h - y if o & 2 else y)


def orient_box(b, w, h, o):
    (xa, ya), (xb, yb) = orient(b[0], b[1], w, h, o), orient(b[2], b[3], w, h, o)
    return min(xa, xb), min(ya, yb), max(xa, xb), max(ya, yb)


@njit(cache=True)
def too_close(raster, space, limit):
    """Points (x, y, net, other net) where another net lies closer than `space`, in x and in y.

    Two points with d - 1 empty points between them belong to shapes d - 1 apart,
    so the distance of the points may be up to `space` for a gap that is too small.
    """
    h, w = raster.shape
    out = []
    for y in range(h):
        for x in range(w):
            a = raster[y, x]
            if a == 0:
                continue
            for dy in range(min(space + 1, h - y)):
                for dx in range(-space if dy else 1, space + 1):
                    if 0 <= x + dx < w:
                        b = raster[y + dy, x + dx]
                        if b != 0 and b != a:
                            out.append((x, y, int(a), int(b)))
                            if len(out) == limit:
                                return out
    return out


class Check:
    def __init__(self, netlist, abstract, placement, routes):
        self.netlist, self.abstract, self.placement = netlist, abstract, placement
        self.shapes = routes["nets"]
        self.w, self.h = placement["die"]
        self.row_h = abstract["row_h"]
        self.problems = collections.defaultdict(list)
        self.net_of = {n: i + 1 for i, n in enumerate(netlist["nets"])}      # 0 is empty in the raster
        self.name_of = [None] + netlist["nets"]
        for n in self.shapes:
            assert n in self.net_of, f"routes.json has a net that the netlist does not know: {n}"
        self.kind = {m["name"]: m["kind"] for m in netlist["macros"]}

    def bad(self, kind, text):
        self.problems[kind].append(text)

    def run(self):
        self.check_placement()
        self.collect_pins()
        for layer in METALS:
            self.check_layer(layer)
        self.check_vias()
        self.check_connections()
        return dict(self.problems)

    # ---- placement

    def check_placement(self):
        used = np.zeros((self.h // GRID, self.w // GRID), np.int32)
        cells = self.netlist["cells"]
        extra = set(self.placement["cells"]) ^ {c[0] for c in cells}
        if extra:
            self.bad("placement", f"cells only in the netlist or only in the placement: {sorted(extra)[:5]}")
        rails = collections.defaultdict(list)
        for n in SUPPLY:
            for layer, x0, y0, x1, y1 in self.shapes.get(n, {"rects": []})["rects"]:
                if layer == "m1":
                    rails[n].append((x0, y0, x1, y1))

        def occupy(name, x, y, w, h, tag):
            if x % GRID or y % GRID:
                self.bad("placement", f"{name} at {x},{y} is off the grid")
            if x < 0 or y < 0 or x + w > self.w or y + h > self.h:
                self.bad("placement", f"{name} leaves the die")
                return
            part = used[y // GRID:-(-(y + h) // GRID), x // GRID:-(-(x + w) // GRID)]
            if part.any():
                self.bad("placement", f"{name} overlaps something at {x},{y}")
            part[:] = tag

        for name, kind in self.kind.items():
            m = self.abstract["macros"][kind]
            x, y, o = self.placement["macros"][name]
            occupy(name, x, y, m["w"], m["h"], -1)
        for name, (x, y, w, h) in self.placement["pads"].items():
            occupy(f"pad {name}", x, y, w, h, -2)
        rail_index = {n: collections.defaultdict(list) for n in SUPPLY}
        for n in SUPPLY:
            for x0, y0, x1, y1 in rails[n]:
                rail_index[n][(y0 + y1) // 2].append((x0, y0, x1, y1))
        for k, (name, typ, _, _, _) in enumerate(cells):
            if name not in self.placement["cells"]:
                continue
            x, y, o = self.placement["cells"][name]
            w = self.abstract["cells"][typ]["w"]
            occupy(name, x, y, w, self.row_h, k + 1)
            low, high = ("vdd", "gnd") if o & 2 else ("gnd", "vdd")
            for net, yy in ((low, y), (high, y + self.row_h)):
                if not any(x0 <= x and x1 >= x + w and y0 <= yy - RAIL_HALF and y1 >= yy + RAIL_HALF
                           for x0, y0, x1, y1 in rail_index[net][yy]):
                    self.bad("supply", f"{name} has no {net} rail at y = {yy}")

    # ---- pins

    def collect_pins(self):
        """pins: net -> [(name, layer, [(x, y), ...])]; landing: point -> nets with a cell pin there."""
        self.pins = collections.defaultdict(list)
        self.landing = collections.defaultdict(set)
        self.macro_pins = collections.defaultdict(list)      # macro -> [(net, layer, x, y)]
        for name, typ, nets, _, _ in self.netlist["cells"]:
            x, y, o = self.placement["cells"].get(name, (0, 0, 0))
            c = self.abstract["cells"][typ]
            for p, net in zip(CELLS[typ].pins, nets):
                pts = [orient(px, py, c["w"], self.row_h, o) for px, py in c["pins"][p]]
                pts = [(x + px, y + py) for px, py in pts]
                self.pins[net + 1].append((f"{name}.{p}", "m1", pts))
                for q in pts:
                    self.landing[q].add(net + 1)
        for m in self.netlist["macros"]:
            a = self.abstract["macros"][m["kind"]]
            x, y, o = self.placement["macros"][m["name"]]
            todo = [(p, net + 1, [a["pins"][p]]) for p, net in m["pins"].items()]
            todo += [(p, self.net_of[p], [[q] for q in a["pins"][p]]) for p in SUPPLY if p in a["pins"]]
            for p, net, groups in todo:
                for g in groups:
                    pts = []
                    for layer, px, py in g:
                        qx, qy = orient(px, py, a["w"], a["h"], o)
                        pts.append((layer, x + qx, y + qy))
                        self.macro_pins[m["name"]].append((net, layer, x + qx, y + qy))
                    self.pins[net].append((f"{m['name']}.{p}", None, pts))
        ports = dict(self.netlist["ports"], vdd=0, gnd=0)
        for p in ports:
            net = self.net_of[p] if p in SUPPLY else ports[p] + 1
            x, y, w, h = self.placement["pads"][p]
            self.pins[net].append((f"pad {p}", "pad", (x, y, x + w, y + h)))

    # ---- metal, one layer at a time

    def paint(self, layer):
        raster = np.zeros((self.h, self.w), np.int16)
        assert len(self.name_of) < 32000
        for name, shapes in self.shapes.items():
            net = self.net_of[name]
            for l, x0, y0, x1, y1 in shapes["rects"]:
                if l != layer:
                    continue
                if x0 < 0 or y0 < 0 or x1 > self.w or y1 > self.h:
                    self.bad("spacing", f"{name}: {layer} leaves the die at {x0},{y0}")
                    continue
                if min(x1 - x0, y1 - y0) < METAL_WIDTH[layer]:
                    self.bad("spacing", f"{name}: {layer} too narrow at {x0},{y0}")
                part = raster[y0:y1, x0:x1]
                other = part[(part != 0) & (part != net)]
                if other.size:
                    self.bad("shorts", f"{name} and {self.name_of[other[0]]} on {layer} near {x0},{y0}")
                part[:] = net
        return raster

    def check_layer(self, layer):
        raster = self.paint(layer)
        space = int(METAL_SPACE[layer])
        for x, y, a, b in too_close(raster, space, 10 * SHOW):
            self.bad("spacing", f"{layer}: {self.name_of[a]} and {self.name_of[b]} closer than {space} near {x},{y}")
        wide = int(WIDE_SPACE[layer])
        for name, shapes in self.shapes.items():
            for l, x0, y0, x1, y1 in shapes["rects"]:
                if l == layer and min(x1 - x0, y1 - y0) > WIDE:
                    part = raster[max(y0 - wide, 0):y1 + wide, max(x0 - wide, 0):x1 + wide]
                    other = part[(part != 0) & (part != self.net_of[name])]
                    if other.size:
                        self.bad("spacing", f"{layer}: {self.name_of[other[0]]} closer than {wide} to wide {name} near {x0},{y0}")
        # closed areas of macros: only the straight way from a pin to the edge may be used
        for name, kind in self.kind.items():
            m = self.abstract["macros"][kind]
            x, y, o = self.placement["macros"][name]
            part = raster[y:y + m["h"], x:x + m["w"]].copy()
            for net, l, px, py in self.macro_pins[name]:
                if l != layer:
                    continue
                px, py = px - x, py - y
                if layer in ("m2", "m4"):
                    lane = part[:py + 2, px - 2:px + 2] if py < m["h"] - py else part[py - 2:, px - 2:px + 2]
                else:
                    lane = part[py - 2:py + 2, :px + 2] if px < m["w"] - px else part[py - 2:py + 2, px - 2:]
                lane[lane == net] = 0
            for b in m["blocked"].get(layer, []):
                x0, y0, x1, y1 = orient_box(b, m["w"], m["h"], o)
                inside = part[max(y0, 0):y1, max(x0, 0):x1]
                if inside.any():
                    self.bad("blocked", f"{self.name_of[inside[inside != 0][0]]} on {layer} inside {name}")
        if layer == "m2":
            for name, typ, _, _, _ in self.netlist["cells"]:
                c = self.abstract["cells"][typ]
                x, y, o = self.placement["cells"][name]
                for b in c["m2"]:
                    x0, y0, x1, y1 = orient_box(b, c["w"], self.row_h, o)
                    part = raster[max(y + y0 - space, 0):y + y1 + space, max(x + x0 - space, 0):x + x1 + space]
                    if part.any():
                        self.bad("blocked", f"{self.name_of[part[part != 0][0]]} on m2 too close to metal inside {name}")

        # vias need metal of their net around them, on the layer below and the layer above
        for name, shapes in self.shapes.items():
            net = self.net_of[name]
            for cut, x, y in shapes["vias"]:
                k = int(cut[1])
                if layer not in (f"m{k}", f"m{k + 1}"):
                    continue
                r = int(VIA_SIZE[cut]) // 2 + int(VIA_ABOVE[cut])
                part = raster[y - r:y + r, x - r:x + r]
                if not (part == net).all() and not (cut == "v1" and layer == "m1" and net in self.landing[(x, y)]):
                    self.bad("vias", f"{cut} of {name} at {x},{y} is not covered by {layer}")

    def check_vias(self):
        for cut in VIA_SPACE:
            seen = collections.defaultdict(list)
            step = int(VIA_SIZE[cut]) + int(VIA_SPACE[cut])
            for name, shapes in self.shapes.items():
                for c, x, y in shapes["vias"]:
                    if c != cut:
                        continue
                    for bx in range(x // GRID - 1, x // GRID + 2):
                        for by in range(y // GRID - 1, y // GRID + 2):
                            for ox, oy, other in seen[(bx, by)]:
                                if max(abs(ox - x), abs(oy - y)) < step:
                                    self.bad("vias", f"{cut} of {name} and {other} too close at {x},{y}")
                    seen[(x // GRID, y // GRID)].append((x, y, name))

    # ---- connections

    def check_connections(self):
        for net, pins in self.pins.items():
            name = self.name_of[net]
            shapes = self.shapes.get(name, {"rects": [], "vias": []})
            if len(pins) < 2 and name not in SUPPLY:
                if shapes["rects"]:
                    self.bad("open nets", f"{name} has one pin and yet some wires")
                continue
            self.connect(name, pins, shapes)
            if name in SUPPLY:
                self.check_links(name, pins, shapes)
        for name in self.shapes:
            if self.net_of[name] not in self.pins:
                self.bad("open nets", f"{name} has wires but no pins")

    def check_links(self, name, pins, shapes):
        """Without straps, rings and rails, the supply must fall into pieces with one macro pin each."""
        thin = {"rects": [r for r in shapes["rects"] if min(r[3] - r[1], r[4] - r[2]) <= THIN], "vias": shapes["vias"]}
        n, inner = len(thin["rects"]), [p for p in pins if p[1] is None]
        for g in self.groups(name, inner, thin, bad=lambda *_: None):
            here = [inner[i - n][0] for i in g if i >= n]
            if len(here) > 1:
                self.bad("supply", f"{name}: {len(here)} pins hang on one thin wire: {here[:4]}")

    def connect(self, name, pins, shapes):
        groups, n = self.groups(name, pins, shapes, self.bad), len(shapes["rects"])
        for g in sorted(groups, key=len)[:-1]:
            lost = [pins[i - n][0] for i in g if i >= n]
            where = f"pins {lost[:4]}" if lost else f"a loose wire at {shapes['rects'][g[0]]}"
            self.bad("supply" if name in SUPPLY else "open nets", f"{name}: {where} not connected")

    def groups(self, name, pins, shapes, bad):
        """What is joined: lists of numbers, first those of the rectangles, then those of the pins."""
        rects, vias = shapes["rects"], shapes["vias"]
        parent = list(range(len(rects) + len(pins)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        buckets = collections.defaultdict(list)            # coarse map: which rectangles are near a point
        step = 256
        for i, (layer, x0, y0, x1, y1) in enumerate(rects):
            for bx in range(x0 // step, x1 // step + 1):
                for by in range(y0 // step, y1 // step + 1):
                    for j in buckets[(layer, bx, by)]:
                        _, a0, b0, a1, b1 = rects[j]
                        if a0 <= x1 and x0 <= a1 and b0 <= y1 and y0 <= b1:
                            # touching at a corner only does not conduct
                            if min(a1, x1) > max(a0, x0) or min(b1, y1) > max(b0, y0):
                                parent[find(i)] = find(j)
                    buckets[(layer, bx, by)].append(i)

        def at(layer, x, y):
            return [i for i in buckets.get((layer, x // step, y // step), [])
                    if rects[i][1] <= x <= rects[i][3] and rects[i][2] <= y <= rects[i][4]]

        pin_at = {}
        for k, (pin, layer, pts) in enumerate(pins):
            i = len(rects) + k
            if layer == "m1":
                for q in pts:
                    pin_at[q] = i
            elif layer == "pad":                           # needs a plate of its size; wires must touch the plate
                plates = [j for j, r in enumerate(rects) if tuple(r) == ("m5", *pts)]
                if not plates:
                    bad("open nets", f"{pin} has no metal")
                for j in plates:
                    parent[find(j)] = find(i)
            else:
                for l, x, y in pts:
                    for j in at(l, x, y):
                        parent[find(j)] = find(i)
        for cut, x, y in vias:
            k = int(cut[1])
            upper, lower = at(f"m{k + 1}", x, y), at(f"m{k}", x, y)
            ends = upper + lower
            if cut == "v1" and (x, y) in pin_at:
                ends.append(pin_at[(x, y)])
            elif not lower:
                bad("vias", f"{cut} of {name} at {x},{y} lands on nothing")
            for i in ends[1:]:
                parent[find(i)] = find(ends[0])
        joined = collections.defaultdict(list)
        for i in range(len(parent)):
            joined[find(i)].append(i)
        return list(joined.values())


def check(netlist, abstract, placement, routes):
    """{kind of problem: [text, ...]}, empty when everything is right."""
    return Check(netlist, abstract, placement, routes).run()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", default=os.path.join(HERE, "..", "build"))
    a = ap.parse_args()
    data = []
    for n in ("netlist", "abstract", "placement", "routes"):
        with open(os.path.join(a.build, n + ".json")) as f:
            data.append(json.load(f))
    found = check(*data)
    for kind, texts in found.items():
        print(f"{kind}: {len(texts)} problems")
        for t in texts[:SHOW]:
            print("   ", t)
    pins = sum(len(c[2]) for c in data[0]["cells"]) + sum(len(m["pins"]) for m in data[0]["macros"])
    print("FAILED" if found else f"clean: {len(data[0]['cells'])} cells, {pins} pins, {len(data[3]['nets'])} nets with wires")
    sys.exit(bool(found))
