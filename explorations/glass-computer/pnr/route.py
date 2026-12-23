"""Routing: builds the grid, calls the router in route.cpp, writes the wires.

    python pnr/route.py            build/{netlist,abstract,floorplan,placement}.json -> build/routes.json

The grid has its points at x = 4 + 8i, y = 4 + 8j on the layers m2 to m5. A point
is closed when a wire there would come too close to something that is not on the
grid: metal inside cells and macros, supply wires, pads.

The lines of the register file are not left to the router: see array_lines().
"""
import argparse
import collections
import itertools
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path += [os.path.join(HERE, "..", "hw"), os.path.join(HERE, "..", "layout")]      # last: layout has a check.py too
from cells import CELLS  # noqa: E402
from floorplan import BUILD, PITCH, load  # noqa: E402
from rules import METAL_SPACE, WIDE, WIDE_SPACE, WIRE  # noqa: E402
from supply import supply  # noqa: E402

LAYERS = ("m2", "m3", "m4", "m5")
FREE, BLOCKED = -1, -2
HALF = WIRE // 2
OUTSIDE_RING = 3             # extra cost of a step between the ring and the pads
PAD_POINTS = 5               # landing points on the inner edge of a bond pad
STRAP_REACH = 100            # how far from a supply pin to look for a strap, in grid steps


def covered(lo, hi, reach):
    """Grid indices whose wire comes closer than `reach` to the interval lo..hi."""
    first = (lo - reach - HALF - PITCH // 2) // PITCH + 1
    last = -((-(hi + reach + HALF - PITCH // 2)) // PITCH) - 1
    return max(first, 0), last + 1


def turned(x, y, w, h, o):
    """Point of a cell after mirroring (bit 0) and flipping (bit 1)."""
    return (w - x if o & 1 else x), (h - y if o & 2 else y)


def array_lines(netlist, abstract, placement, typ="REGBIT"):
    """Straight wires through the register file, alike in every cell.

    A net of the array runs either up through the cells of one register (m2, a
    via at each pin) or along the cells of one bit (m3, two vias at each pin).
    Returns {net id: {"rects", "vias", "pins"}}; pins: (cell, pin) that are joined.
    """
    c, h = abstract["cells"][typ], abstract["row_h"]
    groups = collections.defaultdict(list)             # (pin, net) -> [(cell, x, y, orientation)]
    for name, t, nets, _, _ in netlist["cells"]:
        if t == typ:
            for p, net in zip(CELLS[typ].pins, nets):
                groups[p, net].append((name, *placement["cells"][name]))
    along = {p for p, net in groups if len({x for _, x, _, _ in groups[p, net]}) > 1}
    for (p, net), at in groups.items():
        assert len({y if p in along else x for _, x, y, _ in at}) == 1, f"pin {p} of {typ}: net {net} is not one line"

    # One choice of landing points for all cells: no two lines on one track, no via under a foreign line,
    # and nothing close to metal 2 inside the cell.
    reach = int(METAL_SPACE["m2"]) + HALF
    clear = lambda x, low, high: not any(x0 - reach < x < x1 + reach and y0 - reach < high and y1 + reach > low
                                         for x0, y0, x1, y1 in c["m2"])
    pins = CELLS[typ].pins
    options = [[(x, y) for x, y in c["pins"][p] if clear(x, y, y)] if p in along else
               [(x, None) for x in sorted({x for x, _ in c["pins"][p]}) if clear(x, 0, h)] for p in pins]
    for pick in itertools.product(*options):
        up_x = [x for p, (x, _) in zip(pins, pick) if p not in along]
        spots = [q for p, q in zip(pins, pick) if p in along]
        if len(set(up_x)) == len(up_x) and len({y for _, y in spots}) == len(spots) and not {x for x, _ in spots} & set(up_x):
            break
    else:
        raise RuntimeError(f"the pins of {typ} allow no straight lines: {c['pins']}, metal 2 inside: {c['m2']}")

    out = {}
    for (p, net), at in groups.items():
        px, py = pick[pins.index(p)]
        if py is None:
            py = next(y for x, y in c["pins"][p] if x == px)
        spots = [(x + tx, y + ty) for _, x, y, o in at for tx, ty in [turned(px, py, c["w"], h, o)]]
        line = out.setdefault(net, {"rects": [], "vias": [], "pins": set()})
        assert not line["rects"], f"net {net} runs through the array twice"
        xs, ys = [x for x, _ in spots], [y for _, y in spots]
        box = [min(xs) - HALF, min(ys) - HALF, max(xs) + HALF, max(ys) + HALF]
        line["rects"].append(["m3" if p in along else "m2", *box])
        line["pins"] |= {(name, p) for name, *_ in at}
        line["vias"] += [["v1", x, y] for x, y in spots]
        if p in along:
            line["rects"] += [["m2", x - HALF, y - HALF, x + HALF, y + HALF] for x, y in spots]
            line["vias"] += [["v2", x, y] for x, y in spots]
    return out


class Grid:
    def __init__(self, netlist, abstract, fp, placement):
        self.netlist, self.abstract, self.fp, self.placement = netlist, abstract, fp, placement
        self.nx, self.ny = fp["die"][0] // PITCH, fp["die"][1] // PITCH
        self.own = np.full((len(LAYERS), self.ny, self.nx), FREE, np.int32)
        self.extra = np.zeros_like(self.own, np.float32)
        self.id = {n: i for i, n in enumerate(netlist["nets"])}
        self.lines = array_lines(netlist, abstract, placement)
        self.supply = supply(fp, [(x0 + HALF, y0, y1) for line in self.lines.values()
                                  for layer, x0, y0, x1, y1 in line["rects"] if layer == "m2" and y1 - y0 > WIRE])
        self.terms = {}              # net id -> [terminal: [(layer index or -1 for m1, ix, iy)]]
        self.close_macros()
        self.close_cells()
        self.close_supply()
        self.close_pads()
        self.fence()
        self.keep_lines()
        self.find_pins()

    def close(self, layer, x0, y0, x1, y1, net=BLOCKED):
        if layer not in LAYERS:
            return
        wide = min(x1 - x0, y1 - y0) > WIDE
        reach = int((WIDE_SPACE if wide else METAL_SPACE)[layer])
        (a, b), (c, d) = covered(x0, x1, reach), covered(y0, y1, reach)
        self.own[LAYERS.index(layer), c:d, a:b] = net

    def close_macros(self):
        """No signal runs over a memory, on any layer, also where metal would be free: the page
        shows the screen, the program and its source text there. See reserve() for the pins."""
        kind = {m["name"]: m["kind"] for m in self.netlist["macros"]}
        for name, (x, y, o) in self.placement["macros"].items():
            m = self.abstract["macros"][kind[name]]
            for layer in LAYERS:
                self.close(layer, x, y, x + m["w"], y + m["h"])

    def close_cells(self):
        h = self.abstract["row_h"]
        for name, typ, _, _, _ in self.netlist["cells"]:
            x, y, o = self.placement["cells"][name]
            c = self.abstract["cells"][typ]
            for x0, y0, x1, y1 in c["m2"]:
                (a, e), (b, d) = turned(x0, y0, c["w"], h, o), turned(x1, y1, c["w"], h, o)
                self.close("m2", x + min(a, b), y + min(e, d), x + max(a, b), y + max(e, d))

    def close_supply(self):
        for net, shapes in self.supply.items():
            for layer, x0, y0, x1, y1 in shapes["rects"]:
                self.close(layer, x0, y0, x1, y1)

    def close_pads(self):
        for name, (x, y, w, h) in self.placement["pads"].items():
            for layer in LAYERS:
                self.close(layer, x, y, x + w, y + h)

    def fence(self):
        """Signals stay inside the supply ring. Only wires to the pads cross its right side, at a price."""
        ring = self.fp["ring"]
        (_, x0), (x1, _) = covered(0, ring["x0"], 0), covered(ring["x1"], self.fp["die"][0], 0)
        (_, y0), (y1, _) = covered(0, ring["y0"], 0), covered(ring["y1"], self.fp["die"][1], 0)
        for part in (self.own[:, :y0], self.own[:, y1:], self.own[:, :, :x0]):
            part[:] = BLOCKED
        self.extra[:, :, x1:] = OUTSIDE_RING

    def keep_lines(self):
        """The grid points of the register lines belong to their nets."""
        for net, line in self.lines.items():
            for layer, *box in line["rects"]:
                l, x0, y0, x1, y1 = self.points(layer, *box)
                part = self.own[l, y0:y1 + 1, x0:x1 + 1]
                assert ((part == FREE) | (part == net)).all(), \
                    f"{self.netlist['nets'][net]}: something is in the way of its line on {layer} at {box}"
                part[:] = net

    @staticmethod
    def points(layer, x0, y0, x1, y1):
        """The grid points on the centre line of a wire: (layer index, first x, first y, last x, last y)."""
        index = lambda v: (v - PITCH // 2) // PITCH
        return LAYERS.index(layer), index(x0 + HALF), index(y0 + HALF), index(x1 - HALF), index(y1 - HALF)

    def reserve(self, layer, ix, iy, net):
        """A macro pin: keep its point for the net, the shorter straight way out of the closed area,
        and the first point outside, because the net has no other way."""
        own = self.own[layer]
        assert own[iy, ix] in (BLOCKED, FREE, net), f"two pins at {LAYERS[layer]} {ix},{iy}"
        ways = []
        for step in (-1, 1):
            way, x, y = [], ix, iy
            while 0 <= x < self.nx and 0 <= y < self.ny and own[y, x] == BLOCKED:
                way.append((y, x))
                x, y = (x + step, y) if layer & 1 else (x, y + step)
            if 0 <= x < self.nx and 0 <= y < self.ny and own[y, x] in (FREE, net):
                ways.append([*way, (y, x)])
        above_free = layer + 1 < len(LAYERS) and self.own[layer + 1, iy, ix] == FREE
        if ways and not above_free:
            for y, x in min(ways, key=len):
                own[y, x] = net
        assert ways or above_free, f"pin at {LAYERS[layer]} {ix},{iy} cannot be reached"
        own[iy, ix] = net

    def find_pins(self):
        point = lambda x, y: ((x - PITCH // 2) // PITCH, (y - PITCH // 2) // PITCH)
        h = self.abstract["row_h"]
        kind = {m["name"]: m["kind"] for m in self.netlist["macros"]}
        for m in self.netlist["macros"]:
            x, y, o = self.placement["macros"][m["name"]]
            a = self.abstract["macros"][m["kind"]]
            pins = [(net, [pts]) for net, pts in ((net, a["pins"][p]) for p, net in m["pins"].items())]
            pins += [(self.id[p], [[q] for q in a["pins"][p]]) for p in ("vdd", "gnd") if p in a["pins"]]
            for net, terms in pins:
                for pts in terms:
                    term = []
                    for layer, px, py in pts:
                        tx, ty = turned(px, py, a["w"], a["h"], o)
                        assert (x + tx) % PITCH == PITCH // 2 == (y + ty) % PITCH, f"{m['name']}: pin off the grid"
                        ix, iy = point(x + tx, y + ty)
                        self.reserve(LAYERS.index(layer), ix, iy, net)
                        term.append((LAYERS.index(layer), ix, iy))
                    self.terms.setdefault(net, []).append(term)
        for name, typ, nets, _, _ in self.netlist["cells"]:
            x, y, o = self.placement["cells"][name]
            c = self.abstract["cells"][typ]
            for p, net in zip(CELLS[typ].pins, nets):
                if net in self.lines and (name, p) in self.lines[net]["pins"]:
                    continue
                term = []
                for px, py in c["pins"][p]:
                    ix, iy = point(*[a + b for a, b in zip((x, y), turned(px, py, c["w"], h, o))])
                    if self.own[0, iy, ix] == FREE:
                        term.append((-1, ix, iy))
                assert term, f"pin {p} of {name} ({typ}) is covered by other metal"
                self.terms.setdefault(net, []).append(term)
        for name, net in self.netlist["ports"].items():
            x, y, w, ph = self.placement["pads"][name]
            ix, iy = point(x + PITCH, y + ph // 2)
            layer = LAYERS.index("m5")
            term = [(layer, ix, iy + k - PAD_POINTS // 2) for k in range(PAD_POINTS)]
            for _, px, py in term:
                self.reserve(layer, px, py, net)
            self.terms.setdefault(net, []).append(term)

    def strap_points(self, net):
        """Grid rectangles on the m4 straps, m5 straps and ring where supply wires may begin.

        A strap covers two tracks except for the last lambda at each side, so a via there
        gets a pad of its own (see to_shapes)."""
        out = []
        for layer, x0, y0, x1, y1 in self.supply[net]["rects"]:
            if layer in ("m4", "m5"):
                (a, b), (c, d) = covered(x0, x1, -WIRE + 2), covered(y0, y1, -WIRE + 2)
                if b > a and d > c:
                    out.append((LAYERS.index(layer), a, c, b - 1, d - 1))
                    self.own[LAYERS.index(layer), c:d, a:b] = self.id[net]
        return out

    @staticmethod
    def near(rects, term):
        """The parts of the straps that are not far from a pin. The router need not look at the others."""
        ix, iy = term[0][1:]
        out = []
        for layer, x0, y0, x1, y1 in rects:
            a, b, c, d = max(x0, ix - STRAP_REACH), max(y0, iy - STRAP_REACH), min(x1, ix + STRAP_REACH), min(y1, iy + STRAP_REACH)
            if a <= c and b <= d:
                out.append((layer, a, b, c, d))
        assert out, f"no supply strap within {STRAP_REACH * PITCH} of the pin at grid point {ix},{iy}"
        return out

    def problem(self):
        """The input of route.cpp. Each supply pin is a task of its own, from the pin to a strap.
        As tasks may not share a point, no two pins hang on the same thin wire."""
        drawn = {net: [self.points(*r) for r in line["rects"]] for net, line in self.lines.items()}
        tasks = [(net, terms, drawn.get(net, [])) for net, terms in self.terms.items() if self.netlist["nets"][net] not in self.supply]
        for n in self.supply:
            straps = self.strap_points(n)
            tasks += [(self.id[n], [t], self.near(straps, t)) for t in self.terms.get(self.id[n], [])]
        out = []
        for net, terms, start in sorted(tasks, key=lambda t: t[0]):
            if len(terms) + bool(start) < 2:
                continue
            out.append(f"net {net} {len(terms)}")
            for t in terms:
                out.append(f"{len(t)} " + " ".join(f"{l} {x} {y}" for l, x, y in t))
            out.append(f"{len(start)} " + " ".join(" ".join(map(str, r)) for r in start))
        return "\n".join(out) + "\n"


def compile_router(outdir):
    src, exe = os.path.join(HERE, "route.cpp"), os.path.join(outdir, "route")
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(src):
        subprocess.run(["g++", "-O2", "-march=native", "-Wall", "-o", exe, src], check=True)
    return exe


def route(netlist, abstract, fp, placement, workdir, settings=None, quiet=False):
    grid = Grid(netlist, abstract, fp, placement)
    body = grid.problem()
    exe = compile_router(workdir)
    head = "".join(f"set {k} {v}\n" for k, v in (settings or {}).items())
    with tempfile.NamedTemporaryFile(dir=workdir, suffix=".own") as f:
        grid.own.tofile(f)
        grid.extra.tofile(f)
        f.flush()
        done = subprocess.run([exe], input=f"grid {grid.nx} {grid.ny} {f.name}\n{head}{body}", text=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE if quiet else None)
    if done.returncode not in (0, 1):
        raise RuntimeError(f"the router stopped with code {done.returncode}" + (": " + done.stderr if quiet else ""))
    return to_shapes(grid, done.stdout), done.returncode


def to_shapes(grid, text):
    """Router output to rectangles and vias, and the statistics."""
    nets = {}
    at = lambda i: PITCH // 2 + PITCH * int(i)
    length, vias, shared = dict.fromkeys(LAYERS, 0), {}, []
    for line in text.splitlines():
        word, *v = line.split()
        if word == "net":
            name = grid.netlist["nets"][int(v[0])]
            cur = nets.setdefault(name, {"rects": [], "vias": []})
        elif word == "seg":
            layer = LAYERS[int(v[0])]
            x0, y0, x1, y1 = map(at, v[1:])
            cur["rects"].append([layer, x0 - HALF, y0 - HALF, x1 + HALF, y1 + HALF])
            length[layer] += x1 - x0 + y1 - y0
        elif word == "via":
            cut = f"v{int(v[0]) + 1}"
            cur["vias"].append([cut, at(v[1]), at(v[2])])
            vias[cut] = vias.get(cut, 0) + 1
        elif word == "landing" and name in grid.supply:
            x, y = at(v[1]), at(v[2])
            cur["rects"].append([LAYERS[int(v[0])], x - HALF, y - HALF, x + HALF, y + HALF])
        elif word == "shared":
            shared.append([grid.netlist["nets"][int(v[0])], LAYERS[int(v[1])], at(v[2]), at(v[3])])
    drawn = [*grid.supply.items(), *((grid.netlist["nets"][n], line) for n, line in grid.lines.items())]
    for name, (x, y, w, h) in grid.placement["pads"].items():      # the pads themselves are plates of m5
        net = name if name in grid.supply else grid.netlist["nets"][grid.netlist["ports"][name]]
        drawn.append((net, {"rects": [["m5", x, y, x + w, y + h]], "vias": []}))
    for line in grid.lines.values():
        for layer, x0, y0, x1, y1 in line["rects"]:
            length[layer] += x1 - x0 + y1 - y0 - 2 * WIRE
        for cut, _, _ in line["vias"]:
            vias[cut] += 1
    for net, shapes in drawn:
        cur = nets.setdefault(net, {"rects": [], "vias": []})
        cur["rects"] = shapes["rects"] + cur["rects"]
        cur["vias"] = shapes["vias"] + cur["vias"]
    return {"nets": nets, "stats": {"length": length, "vias": vias, "nets": len(nets), "shared": shared}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", default=BUILD)
    a = ap.parse_args()
    data = {}
    for n in ("floorplan", "placement"):
        with open(os.path.join(a.build, n + ".json")) as f:
            data[n] = json.load(f)
    routes, code = route(*load(a.build), data["floorplan"], data["placement"], a.build)
    with open(os.path.join(a.build, "routes.json"), "w") as f:
        json.dump(routes, f)
    s = routes["stats"]
    print("wire length", s["length"], "total", sum(s["length"].values()), "vias", s["vias"])
    for net, layer, x, y in s["shared"]:
        print(f"NOT LEGAL: {net} shares {layer} at {x},{y}")
    sys.exit(code)
