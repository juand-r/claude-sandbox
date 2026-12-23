"""Routing: builds the grid, calls the router in route.cpp, writes the wires.

    python pnr/route.py            build/{netlist,abstract,floorplan,placement}.json -> build/routes.json

The grid has its points at x = 4 + 8i, y = 4 + 8j on the layers m2 to m5. A point
is closed when a wire there would come too close to something that is not on the
grid: metal inside cells and macros, supply wires, pads.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "hw"), os.path.join(HERE, "..", "layout")]
from cells import CELLS  # noqa: E402
from floorplan import BUILD, PITCH, load  # noqa: E402
from rules import METAL_SPACE, WIDE, WIDE_SPACE, WIRE  # noqa: E402
from supply import supply  # noqa: E402

LAYERS = ("m2", "m3", "m4", "m5")
FREE, BLOCKED = -1, -2
HALF = WIRE // 2
KEEP_CLEAR = {"rom": ("m4", "m5")}      # nothing runs over the program: the page shows its bits and text there
OUTSIDE_RING = 3             # extra cost of a step between the ring and the pads
PAD_POINTS = 5               # landing points on the inner edge of a bond pad


def covered(lo, hi, reach):
    """Grid indices whose wire comes closer than `reach` to the interval lo..hi."""
    first = (lo - reach - HALF - PITCH // 2) // PITCH + 1
    last = -((-(hi + reach + HALF - PITCH // 2)) // PITCH) - 1
    return max(first, 0), last + 1


def turned(x, y, w, h, o):
    """Point of a cell after mirroring (bit 0) and flipping (bit 1)."""
    return (w - x if o & 1 else x), (h - y if o & 2 else y)


class Grid:
    def __init__(self, netlist, abstract, fp, placement):
        self.netlist, self.abstract, self.fp, self.placement = netlist, abstract, fp, placement
        self.nx, self.ny = fp["die"][0] // PITCH, fp["die"][1] // PITCH
        self.own = np.full((len(LAYERS), self.ny, self.nx), FREE, np.int32)
        self.extra = np.zeros_like(self.own, np.float32)
        self.id = {n: i for i, n in enumerate(netlist["nets"])}
        self.supply = supply(fp)
        self.terms = {}              # net id -> [terminal: [(layer index or -1 for m1, ix, iy)]]
        self.close_macros()
        self.close_cells()
        self.close_supply()
        self.close_pads()
        self.fence()
        self.find_pins()

    def close(self, layer, x0, y0, x1, y1, net=BLOCKED):
        if layer not in LAYERS:
            return
        wide = min(x1 - x0, y1 - y0) > WIDE
        reach = int((WIDE_SPACE if wide else METAL_SPACE)[layer])
        (a, b), (c, d) = covered(x0, x1, reach), covered(y0, y1, reach)
        self.own[LAYERS.index(layer), c:d, a:b] = net

    def close_macros(self):
        kind = {m["name"]: m["kind"] for m in self.netlist["macros"]}
        for name, (x, y, o) in self.placement["macros"].items():
            m = self.abstract["macros"][kind[name]]
            closed = {**m["blocked"], **{l: [[0, 0, m["w"], m["h"]]] for l in KEEP_CLEAR.get(kind[name], ())}}
            for layer, rects in closed.items():
                for x0, y0, x1, y1 in rects:
                    (a, c), (b, d) = turned(x0, y0, m["w"], m["h"], o), turned(x1, y1, m["w"], m["h"], o)
                    self.close(layer, x + min(a, b), y + min(c, d), x + max(a, b), y + max(c, d))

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

    def reserve(self, layer, ix, iy, net):
        """A macro pin: keep its point for the net, and a straight way out of the closed area."""
        own = self.own[layer]
        assert own[iy, ix] in (BLOCKED, FREE, net), f"two pins at {LAYERS[layer]} {ix},{iy}"
        ways = []
        for step in (-1, 1):
            way, x, y = [], ix, iy
            while 0 <= x < self.nx and 0 <= y < self.ny and own[y, x] == BLOCKED:
                way.append((y, x))
                x, y = (x + step, y) if layer & 1 else (x, y + step)
            if 0 <= x < self.nx and 0 <= y < self.ny and own[y, x] in (FREE, net):
                ways.append(way)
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
        """Grid rectangles on the m4 straps, m5 straps and ring where supply wires may begin."""
        out = []
        for layer, x0, y0, x1, y1 in self.supply[net]["rects"]:
            if layer in ("m4", "m5"):
                (a, b), (c, d) = covered(x0, x1, -WIRE + 1), covered(y0, y1, -WIRE + 1)
                if b > a and d > c:
                    out.append((LAYERS.index(layer), a, c, b - 1, d - 1))
                    self.own[LAYERS.index(layer), c:d, a:b] = self.id[net]
        return out

    def problem(self):
        fixed = {self.id[n]: self.strap_points(n) for n in ("vdd", "gnd")}
        out = []
        for net, terms in sorted(self.terms.items()):
            start = fixed.get(net, [])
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
            cur = nets.setdefault(grid.netlist["nets"][int(v[0])], {"rects": [], "vias": []})
        elif word == "seg":
            layer = LAYERS[int(v[0])]
            x0, y0, x1, y1 = map(at, v[1:])
            cur["rects"].append([layer, x0 - HALF, y0 - HALF, x1 + HALF, y1 + HALF])
            length[layer] += x1 - x0 + y1 - y0
        elif word == "via":
            cut = f"v{int(v[0]) + 1}"
            cur["vias"].append([cut, at(v[1]), at(v[2])])
            vias[cut] = vias.get(cut, 0) + 1
        elif word == "shared":
            shared.append([grid.netlist["nets"][int(v[0])], LAYERS[int(v[1])], at(v[2]), at(v[3])])
    for net, shapes in grid.supply.items():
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
