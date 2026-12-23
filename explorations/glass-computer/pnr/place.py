"""Placement of the standard cells.

    python pnr/place.py                    build/{netlist,abstract,floorplan}.json -> build/placement.json
    python pnr/place.py --search-order 12  looks for a better order of the units, writes nothing

Three kinds of cells are treated differently:

1. Cells of the structured units (one row per bit). Cells that do the same job
   for different bits form a column. The order of the columns inside a unit is
   improved by simulated annealing; the columns stay straight. The order of the
   units is part of the floorplan. See search_order.
2. Address gates of the ROM banks and of the tables. The gates of one bank form a
   tile, and every bank gets the same tile (the lower row of banks its mirror image).
   The two tables share another tile.
3. All other control cells. They sit in the rows above and below the datapath and
   at the bottom, and move freely.

2 and 3 are moved by the same annealer: an object is one cell, or the copies of a
cell in all tiles, and the cost is the wire length, measured for each net as half
the outline of its pins. No overlap is ever allowed, so every state is legal.
"""
import argparse
import collections
import json
import os
import re
import sys

import numpy as np
from numba import njit

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hw"))
from cells import CELLS  # noqa: E402
from floorplan import ACROSS, BUILD, CELL_ROOM, PITCH, area_of, columns, is_free, load, write  # noqa: E402

MIRROR, FLIP = 1, 2          # orientation bits: mirrored in x, flipped in y
TILED = {"rom": "strip", "tab": "tabsel"}      # memories (first letters of the name) -> area of their address gates

BAND_GAP = 2                 # sites between units (a site is 8 lambda)


class Design:
    """The netlist as flat arrays, plus current positions."""

    def __init__(self, netlist, abstract, fp):
        self.netlist, self.abstract, self.fp = netlist, abstract, fp
        self.names = [c[0] for c in netlist["cells"]]
        self.index = {n: i for i, n in enumerate(self.names)}
        cells = netlist["cells"]
        n = len(cells)
        self.w = np.array([abstract["cells"][c[1]]["w"] // PITCH for c in cells], np.int32)
        self.row = np.full(n, -1, np.int32)
        self.site = np.zeros(n, np.int32)
        self.mir = np.zeros(n, np.int32)

        # pins: one representative point each, the middle one of the allowed points
        pin_cell, pin_net, ox, oy = [], [], [], []
        for i, (name, typ, nets, _, _) in enumerate(cells):
            for p, net in zip(CELLS[typ].pins, nets):
                pts = sorted(abstract["cells"][typ]["pins"][p])
                x, y = pts[len(pts) // 2]
                pin_cell.append(i), pin_net.append(net), ox.append(x), oy.append(y)
        self.n_cell_pins = len(pin_cell)
        for m in netlist["macros"]:
            x0, y0, o = fp["macros"][m["name"]]
            a = abstract["macros"][m["kind"]]
            for p, net in m["pins"].items():
                _, x, y = a["pins"][p][len(a["pins"][p]) // 2]
                pin_cell.append(-1), pin_net.append(net), ox.append(x0 + x), oy.append(y0 + (a["h"] - y if o == FLIP else y))
        for p, net in netlist["ports"].items():
            x, y, w, h = fp["pads"][p]
            pin_cell.append(-1), pin_net.append(net), ox.append(x), oy.append(y + h // 2)
        self.pin_cell, self.pin_net = np.array(pin_cell, np.int32), np.array(pin_net, np.int32)
        self.ox, self.oy = np.array(ox, np.int32), np.array(oy, np.int32)
        self.px, self.py = self.ox.copy(), self.oy.copy()

        used = np.bincount(self.pin_net, minlength=len(netlist["nets"]))
        self.net_start, self.net_pin = csr(self.pin_net, len(netlist["nets"]))
        self.live = used > 1                      # nets with something to connect
        # the same without the pins of free cells, for the time when these have no place yet
        fixed = np.array([k for k, i in enumerate(pin_cell) if i < 0 or not is_free(*cells[i][3:])], np.int32)
        start, member = csr(self.pin_net[fixed], len(netlist["nets"]))
        self.fixed_start, self.fixed_pin = start, fixed[member]
        self.cell_start, self.cell_pin = csr(self.pin_cell[:self.n_cell_pins], n)

        self.row_y = np.array([r["y"] for r in fp["rows"]], np.int32)
        self.row_flip = np.array([r["flip"] for r in fp["rows"]], np.int32)
        self.row_h = fp["row_h"]
        self.cw = np.array([abstract["cells"][c[1]]["w"] for c in cells], np.int32)
        self.areas = {a: k + 1 for k, a in enumerate(sorted({a for r in fp["rows"] for _, _, a in r["areas"]}))}
        self.zone = np.zeros((len(fp["rows"]), fp["die"][0] // PITCH + 1), np.int8)      # 0: closed to free cells
        for i, r in enumerate(fp["rows"]):
            for a, b, name in r["areas"]:
                self.zone[i, a // PITCH:b // PITCH] = self.areas[name]
        self.occ = np.zeros(self.zone.shape, np.int32)      # cell index + 1

    def update(self, cells=None):
        """Recompute pin positions from cell positions."""
        c = self.pin_cell[:self.n_cell_pins]
        k = np.arange(self.n_cell_pins)
        k = k[self.row[c] >= 0]
        c = c[k]
        x = np.where(self.mir[c] == 1, self.cw[c] - self.ox[k], self.ox[k])
        y = np.where(self.row_flip[self.row[c]] == 1, self.row_h - self.oy[k], self.oy[k])
        self.px[k] = self.site[c] * PITCH + x
        self.py[k] = self.row_y[self.row[c]] + y

    def put(self, i, row, site):
        s = slice(site, site + self.w[i])
        assert (self.occ[row, s] == 0).all(), f"{self.names[i]} would overlap another cell"
        self.occ[row, s] = i + 1
        self.row[i], self.site[i] = row, site

    def length(self):
        """Half outline summed over all nets, in lambda."""
        return int(net_lengths(self.net_start, self.net_pin, self.px, self.py)[self.live].sum())


def lower_banks(fp):
    """ROM banks below the strip with their address gates."""
    ys = {n: p[1] for n, p in fp["macros"].items() if n.startswith("rom")}
    return {n for n, y in ys.items() if y < max(ys.values())}


def csr(keys, n):
    """Start offsets and members, grouped by key."""
    order = np.argsort(keys, kind="stable").astype(np.int32)
    start = np.zeros(n + 1, np.int32)
    np.cumsum(np.bincount(keys, minlength=n), out=start[1:])
    return start, order


@njit(cache=True)
def net_length(net, net_start, net_pin, px, py):
    a, b = net_start[net], net_start[net + 1]
    if b - a < 2:
        return 0
    p = net_pin[a]
    x0 = x1 = px[p]
    y0 = y1 = py[p]
    for k in range(a + 1, b):
        p = net_pin[k]
        x, y = px[p], py[p]
        if x < x0:
            x0 = x
        elif x > x1:
            x1 = x
        if y < y0:
            y0 = y
        elif y > y1:
            y1 = y
    return x1 - x0 + y1 - y0


@njit(cache=True)
def net_lengths(net_start, net_pin, px, py):
    return np.array([net_length(n, net_start, net_pin, px, py) for n in range(len(net_start) - 1)])


# ---------------------------------------------------------------- columns

def make_columns(d, units):
    """Columns of one block: [{unit, w (sites), cells: [(cell, bit, dx)]}], register bits as one array."""
    cols = columns(d.netlist, d.abstract, units)
    typ = {c[0]: c[1] for c in d.netlist["cells"]}
    out = []
    for u in units:
        array = [c for c in cols[u] if all(typ[n] == "REGBIT" for n in c["cells"].values())]
        natural = lambda c: [int(s) for s in re.findall(r"\d+", next(iter(c["cells"].values())))]
        if array:
            array.sort(key=natural)
            w = array[0]["w"] // PITCH
            out.append({"unit": u, "w": w * len(array),
                        "cells": [(d.index[n], b, k * w) for k, c in enumerate(array) for b, n in c["cells"].items()]})
        out += [{"unit": u, "w": c["w"] // PITCH, "cells": [(d.index[n], b, 0) for b, n in c["cells"].items()]}
                for c in cols[u] if c not in array]
    return out


@njit(cache=True)
def _span_cost(order, col_w, gap, x0, mir, cell_col, cell_dx, cw, site, pin_cell, ox, cmir, px, nets, net_start, net_pin):
    """Place the columns in the given order and return the total width of all nets."""
    x = x0
    colx = np.empty(len(order), np.int64)
    for c in order:
        colx[c] = x
        x += col_w[c] + gap[c]
    for k in range(len(pin_cell)):
        i = pin_cell[k]
        if i < 0:
            continue
        c = cell_col[i]
        if c < 0:
            continue
        s = colx[c] + (col_w[c] - cell_dx[i] - cw[i] // 8 if mir[c] else cell_dx[i])
        site[i] = s
        cmir[i] = mir[c]
        px[k] = s * 8 + (cw[i] - ox[k] if mir[c] else ox[k])
    total = 0
    for n in nets:
        lo, hi = 1 << 30, -1
        for q in range(net_start[n], net_start[n + 1]):
            v = px[net_pin[q]]
            lo, hi = min(lo, v), max(hi, v)
        total += hi - lo
    return total


@njit(cache=True)
def _order_anneal(seed, moves, t0, t1, keep_bands, order, band, col_w, gap, x0, mir, frozen, cell_col, cell_dx, cw, site, pin_cell,
                  ox, cmir, px, nets, net_start, net_pin):
    np.random.seed(seed)
    n = len(order)
    args = (cell_col, cell_dx, cw, site, pin_cell, ox, cmir, px, nets, net_start, net_pin)
    cost = _span_cost(order, col_w, gap, x0, mir, *args)
    best, best_order, best_mir = cost, order.copy(), mir.copy()
    for step in range(moves):
        t = t0 * (t1 / t0) ** (step / moves)
        old_order, old_mir = order.copy(), mir.copy()
        kind = np.random.random()
        a = np.random.randint(n)
        if kind < 0.25:
            if frozen[order[a]]:
                continue
            mir[order[a]] ^= 1
        elif kind < 0.9:                       # move or swap inside a unit
            lo = a
            while lo > 0 and band[order[lo - 1]] == band[order[a]]:
                lo -= 1
            hi = a
            while hi < n - 1 and band[order[hi + 1]] == band[order[a]]:
                hi += 1
            if hi == lo:
                continue
            b = np.random.randint(lo, hi + 1)
            if a == b:
                continue
            if kind < 0.6:
                order[a], order[b] = order[b], order[a]
            else:
                c = order[a]
                if a < b:
                    for k in range(a, b):
                        order[k] = order[k + 1]
                else:
                    for k in range(a, b, -1):
                        order[k] = order[k - 1]
                order[b] = c
        else:                                  # exchange two neighbouring units
            if keep_bands:
                continue
            k = a
            while k < n - 1 and band[order[k + 1]] == band[order[k]]:
                k += 1
            if k == n - 1:
                continue
            lo = k
            while lo > 0 and band[order[lo - 1]] == band[order[k]]:
                lo -= 1
            hi = k + 1
            while hi < n - 1 and band[order[hi + 1]] == band[order[k + 1]]:
                hi += 1
            order[lo:hi + 1] = np.concatenate((old_order[k + 1:hi + 1], old_order[lo:k + 1]))
        new = _span_cost(order, col_w, gap, x0, mir, *args)
        if new <= cost or np.random.random() < np.exp((cost - new) / t):
            cost = new
            if cost < best:
                best, best_order, best_mir = cost, order.copy(), mir.copy()
        else:
            order[:], mir[:] = old_order, old_mir
    order[:], mir[:] = best_order, best_mir
    return _span_cost(order, col_w, gap, x0, mir, *args)


class Block:
    """A group of units with one row per bit."""

    def __init__(self, d, spec):
        self.d, self.spec = d, spec
        cols = self.cols = make_columns(d, spec["units"])
        n = len(cols)
        self.col_w = np.array([c["w"] for c in cols], np.int64)
        self.band = np.array([spec["units"].index(c["unit"]) for c in cols], np.int64)
        self.order = np.arange(n)
        self.mir = np.zeros(n, np.int64)
        self.x0, self.x1 = spec["x0"] // PITCH, spec["x1"] // PITCH
        self.cell_col = np.full(len(d.names), -1, np.int64)
        self.cell_dx = np.zeros(len(d.names), np.int64)
        for k, c in enumerate(cols):
            for i, bit, dx in c["cells"]:
                self.cell_col[i], self.cell_dx[i] = k, dx
                d.row[i] = spec["row0"] + bit
        self.gap = np.zeros(n, np.int64)
        self.spread()
        touched = np.unique(d.pin_net[:d.n_cell_pins][self.cell_col[d.pin_cell[:d.n_cell_pins]] >= 0])
        self.nets = touched[d.live[touched]].astype(np.int64)
        self.cost()

    def spread(self):
        """Hand out the free width: first a gap after every unit, then evenly between columns."""
        room = self.x1 - self.x0 - int(self.col_w.sum())
        last = {self.band[c]: c for c in self.order}
        self.gap[:] = 0
        for c in list(last.values())[:-1]:
            step = min(BAND_GAP, room)
            self.gap[c] += step
            room -= step
        k = 0
        while room > 0:
            self.gap[self.order[k % len(self.order)]] += 1
            room, k = room - 1, k + 1
        assert room == 0, f"block {self.spec['name']} is wider than its place"

    def _args(self, only_fixed=False):
        d, nets = self.d, self.nets
        start, pin = (d.fixed_start, d.fixed_pin) if only_fixed else (d.net_start, d.net_pin)
        return (self.cell_col, self.cell_dx, d.cw, d.site, d.pin_cell, d.ox, d.mir, d.px, nets[np.diff(start)[nets] > 1], start, pin)

    def cost(self):
        return _span_cost(self.order, self.col_w, self.gap, self.x0, self.mir, *self._args())

    def anneal(self, seed, moves, t0, t1, keep_bands, only_fixed=False):
        """only_fixed: pay no attention to the free cells."""
        frozen = np.array([len(c["cells"]) > 4 * self.spec["bits"] for c in self.cols])
        cost = _order_anneal(seed, moves, t0, t1, keep_bands, self.order, self.band, self.col_w, self.gap, self.x0, self.mir,
                             frozen, *self._args(only_fixed))
        self.spread()
        self.cost()                                # also sets the positions
        return cost

    def occupy(self):
        for c in self.cols:
            for i, _, _ in c["cells"]:
                self.d.put(i, self.d.row[i], self.d.site[i])

    def bands(self):
        """x range of every unit, in lambda."""
        x, out = self.x0, {}
        for c in self.order:
            u = self.cols[c]["unit"]
            lo = out.get(u, (x, x))[0]
            x += self.col_w[c]
            out[u] = (lo, x)
            x += self.gap[c]
        return {u: (int(a) * PITCH, int(b) * PITCH) for u, (a, b) in out.items()}


def place_across(d):
    """Bit cells that stand side by side in one row: equal shares of the width, bit 0 at the left."""
    for spec in d.fp["across"]:
        by_bit = collections.defaultdict(list)
        for i, (_, typ, _, unit, bit) in enumerate(d.netlist["cells"]):
            if unit == spec["unit"] and bit >= 0:
                by_bit[bit].append((typ != "LOAD", i))
        share = (spec["x1"] - spec["x0"]) // len(by_bit) // PITCH
        for bit, cells in by_bit.items():
            wide = sum(d.w[i] for _, i in cells)
            assert wide <= share, f"{spec['unit']}: the cells of bit {bit} need {wide} sites, there are {share}"
            s = spec["x0"] // PITCH + bit * share + (share - wide) // 2
            for _, i in sorted(cells):
                d.put(i, spec["row0"], s)
                s += d.w[i]


# ---------------------------------------------------------------- free cells

def bank_tiles(d, family):
    """Gates that serve exactly one bank of a family, matched between banks: [{bank: cell}, ...].

    Found by walking back from the pins of each bank, so it does not depend on
    cell names. Two gates match when the same path leads to them.
    """
    cells = d.netlist["cells"]
    driver = {}
    for i, (_, typ, nets, unit, _) in enumerate(cells):
        for p, net in zip(CELLS[typ].pins, nets):
            if p in CELLS[typ].outputs and unit in ACROSS:
                driver[net] = i
    paths = collections.defaultdict(dict)          # cell -> bank -> shortest path from a pin of the bank
    banks = [m for m in d.netlist["macros"] if m["name"].startswith(family)]
    for m in banks:
        todo = [(net, (p,)) for p, net in sorted(m["pins"].items())]
        while todo:
            net, path = todo.pop(0)
            i = driver.get(net)
            if i is None or m["name"] in paths[i]:
                continue
            paths[i][m["name"]] = path
            typ, nets = cells[i][1], cells[i][2]
            todo += [(q, path + (p,)) for p, q in zip(CELLS[typ].pins, nets) if p in CELLS[typ].inputs]
    tiles = collections.defaultdict(dict)
    for i, by_bank in paths.items():
        if len(by_bank) == 1 and is_free(*cells[i][3:]):
            (bank, path), = by_bank.items()
            tiles[(path, cells[i][1])][bank] = i
    return [t for _, t in sorted(tiles.items()) if len(t) == len(banks)]


@njit(cache=True)
def _fits(o, r, s, obj_start, obj_cell, obj_dx, obj_dr, obj_sign, obj_mask, w, room, occ, zone, other):
    """Can object o stand with its base at row r, site s? Sites of object `other` count as free."""
    nrow, nsite = occ.shape
    for k in range(obj_start[o], obj_start[o + 1]):
        i = obj_cell[k]
        rr = obj_dr[k] + obj_sign[k] * r
        ss = s + obj_dx[k]
        if rr < 0 or rr >= nrow or ss < 0 or ss + w[i] + room > nsite:
            return False
        for q in range(ss, ss + w[i] + room):
            if zone[rr, q] != obj_mask[o]:
                return False
            c = occ[rr, q]
            if c and c != -(o + 2) and c != -(other + 2):
                return False
    return True


@njit(cache=True)
def _first_fit(o, rows, obj_start, obj_cell, obj_dx, obj_dr, obj_sign, obj_mask, w, room, occ, zone):
    for r in rows:
        for s in range(occ.shape[1]):
            if _fits(o, r, s, obj_start, obj_cell, obj_dx, obj_dr, obj_sign, obj_mask, w, room, occ, zone, -9):
                return r, s
    return -1, 0


@njit(cache=True)
def _move(o, r, s, m, obj_start, obj_cell, obj_dx, obj_dr, obj_sign, w, cw, row, site, mir, row_y, row_flip, row_h,
          cell_start, cell_pin, ox, oy, px, py):
    """Set the position of object o (without the occupancy map)."""
    for k in range(obj_start[o], obj_start[o + 1]):
        i = obj_cell[k]
        row[i], site[i], mir[i] = obj_dr[k] + obj_sign[k] * r, s + obj_dx[k], m
        for q in range(cell_start[i], cell_start[i + 1]):
            p = cell_pin[q]
            px[p] = site[i] * 8 + (cw[i] - ox[p] if m else ox[p])
            py[p] = row_y[row[i]] + (row_h - oy[p] if row_flip[row[i]] else oy[p])


@njit(cache=True)
def _mark(o, r, s, value, obj_start, obj_cell, obj_dx, obj_dr, obj_sign, w, room, occ):
    for k in range(obj_start[o], obj_start[o + 1]):
        rr = obj_dr[k] + obj_sign[k] * r
        ss = s + obj_dx[k]
        occ[rr, ss:ss + w[obj_cell[k]] + room] = value


@njit(cache=True)
def _touch(o, tick, stamp, found, count, obj_start, obj_cell, cell_start, cell_pin, pin_net):
    for k in range(obj_start[o], obj_start[o + 1]):
        i = obj_cell[k]
        for q in range(cell_start[i], cell_start[i + 1]):
            n = pin_net[cell_pin[q]]
            if stamp[n] != tick:
                stamp[n] = tick
                found[count] = n
                count += 1
    return count


@njit(cache=True)
def _free_anneal(seed, moves, t0, t1, reach0, reach1, room, base_r, base_s, base_m, choices, choice_start, obj_start,
                 obj_cell, obj_dx, obj_dr, obj_sign, obj_mask, w, cw, row, site, mir, row_y, row_flip, row_h, cell_start,
                 cell_pin, pin_net, ox, oy, px, py, net_start, net_pin, occ, zone):
    """Move free objects. choices: rows an object may use, grouped by its mask."""
    np.random.seed(seed)
    n = len(base_r)
    lens = net_lengths(net_start, net_pin, px, py)
    stamp = np.zeros(len(lens), np.int64)
    found = np.zeros(4096, np.int64)
    new = np.zeros(4096, np.int64)
    shape = (obj_start, obj_cell, obj_dx, obj_dr, obj_sign)
    pos = (w, cw, row, site, mir, row_y, row_flip, row_h, cell_start, cell_pin, ox, oy, px, py)
    accepted = 0
    for step in range(moves):
        f = step / moves
        t = t0 * (t1 / t0) ** f
        reach = reach0 * (reach1 / reach0) ** f          # lambda
        o = np.random.randint(n)
        r0, s0, m0 = base_r[o], base_s[o], base_m[o]
        r, s, m = r0, s0, m0
        p, r2, s2, m2 = -1, 0, 0, 0
        if np.random.random() < 0.1:
            m = 1 - m0
        else:
            a, b = choice_start[obj_mask[o]], choice_start[obj_mask[o] + 1]
            r = choices[np.random.randint(a, b)]
            if abs(row_y[r] - row_y[r0]) > reach:
                continue
            s = s0 + int((np.random.random() * 2 - 1) * reach / 8)
            if s < 0 or s >= occ.shape[1]:
                continue
            m = np.random.randint(2)
            c = occ[obj_dr[obj_start[o]] + obj_sign[obj_start[o]] * r, s + obj_dx[obj_start[o]]]
            if c < -1 and -(c + 2) != o:                  # another object stands there: exchange the two
                p = -(c + 2)
                r, s = base_r[p], base_s[p]
                if obj_mask[p] != obj_mask[o] or obj_start[p + 1] - obj_start[p] != obj_start[o + 1] - obj_start[o]:
                    continue
                r2, s2, m2 = r0, s0, base_m[p]
            if not _fits(o, r, s, *shape, obj_mask, w, room, occ, zone, p):
                continue
            if p >= 0 and not _fits(p, r2, s2, *shape, obj_mask, w, room, occ, zone, o):
                continue
        tick = step + 1
        count = _touch(o, tick, stamp, found, 0, obj_start, obj_cell, cell_start, cell_pin, pin_net)
        if p >= 0:
            count = _touch(p, tick, stamp, found, count, obj_start, obj_cell, cell_start, cell_pin, pin_net)
            old_p = (base_r[p], base_s[p], base_m[p])
            _mark(o, r0, s0, 0, *shape, w, room, occ)
            _mark(p, old_p[0], old_p[1], 0, *shape, w, room, occ)
            _mark(o, r, s, -(o + 2), *shape, w, room, occ)
            ok = _fits(p, r2, s2, *shape, obj_mask, w, room, occ, zone, p)     # the two must not overlap each other
            if not ok:
                _mark(o, r, s, 0, *shape, w, room, occ)
                _mark(o, r0, s0, -(o + 2), *shape, w, room, occ)
                _mark(p, old_p[0], old_p[1], -(p + 2), *shape, w, room, occ)
                continue
            _mark(p, r2, s2, -(p + 2), *shape, w, room, occ)
            _move(p, r2, s2, m2, *shape, *pos)
        _move(o, r, s, m, *shape, *pos)
        delta = 0
        for k in range(count):
            new[k] = net_length(found[k], net_start, net_pin, px, py)
            delta += new[k] - lens[found[k]]
        if delta <= 0 or np.random.random() < np.exp(-delta / t):
            for k in range(count):
                lens[found[k]] = new[k]
            if p < 0 and (r != r0 or s != s0):
                _mark(o, r0, s0, 0, *shape, w, room, occ)
                _mark(o, r, s, -(o + 2), *shape, w, room, occ)
            base_r[o], base_s[o], base_m[o] = r, s, m
            if p >= 0:
                base_r[p], base_s[p], base_m[p] = r2, s2, m2
            accepted += 1
        else:
            _move(o, r0, s0, m0, *shape, *pos)
            if p >= 0:
                _move(p, old_p[0], old_p[1], old_p[2], *shape, *pos)
                _mark(o, r, s, 0, *shape, w, room, occ)
                _mark(p, r2, s2, 0, *shape, w, room, occ)
                _mark(o, r0, s0, -(o + 2), *shape, w, room, occ)
                _mark(p, old_p[0], old_p[1], -(p + 2), *shape, w, room, occ)
    return accepted


class FreeCells:
    """Everything that does not stand in a column."""

    def __init__(self, d):
        self.d = d
        fp, cells = d.fp, d.netlist["cells"]
        strip = np.flatnonzero((d.zone == d.areas["strip"]).any(axis=1))
        objs, masks, seen = [], [], set()
        low = lower_banks(fp)
        x_of = {n: p[0] // PITCH for n, p in fp["macros"].items()}
        self.tiles = {area: bank_tiles(d, family) for family, area in TILED.items()}
        for area, tiles in self.tiles.items():
            for t in tiles:
                home = min(t, key=lambda b: (b in low, x_of[b]))
                order = [home] + [b for b in t if b != home]
                objs.append([(t[b], x_of[b] - x_of[home], strip[0] + strip[-1] if b in low else 0, -1 if b in low else 1)
                             for b in order])
                masks.append(d.areas[area])
                seen |= set(t.values())
        for i in range(len(cells)):
            if is_free(*cells[i][3:]) and i not in seen:
                objs.append([(i, 0, 0, 1)])
                masks.append(d.areas[area_of(cells[i][3])])
        flat = np.array([m for o in objs for m in o], np.int64).reshape(-1, 4)
        self.start = np.cumsum([0] + [len(o) for o in objs])
        self.cell, self.dx, self.dr, self.sign = flat.T.copy()
        self.mask = np.array(masks, np.int64)
        self.r = np.zeros(len(objs), np.int64)
        self.s = np.zeros(len(objs), np.int64)
        self.m = np.zeros(len(objs), np.int64)
        by_mask = [[]] + [list(np.flatnonzero((d.zone == m).any(axis=1))) for m in sorted(d.areas.values())]
        self.choice_start = np.cumsum([0] + [len(c) for c in by_mask])
        self.choices = np.array([i for c in by_mask for i in c], np.int64)

    def pack(self, seed):
        """A legal start: every object on the first free sites, the wide ones first.

        Packing without holes matters: cells thrown in at random would block each
        other when the rows are three quarters full.
        """
        rng, d = np.random.default_rng(seed), self.d
        shape = (self.start, self.cell, self.dx, self.dr, self.sign)
        size = [-(self.start[o + 1] - self.start[o]) * 1000 - d.w[self.cell[self.start[o]]] for o in range(len(self.r))]
        for o in np.argsort(size, kind="stable"):
            rows = self.choices[self.choice_start[self.mask[o]]:self.choice_start[self.mask[o] + 1]]
            r, s = _first_fit(o, rng.permutation(rows), *shape, self.mask, d.w, CELL_ROOM, d.occ, d.zone)
            if r < 0:
                raise RuntimeError(f"no room for {d.names[self.cell[self.start[o]]]}")
            self.r[o], self.s[o] = r, s
            _mark(o, r, s, -(o + 2), *shape, d.w, CELL_ROOM, d.occ)
            _move(o, r, s, 0, *shape, *self._pos())

    def _pos(self):
        d = self.d
        return (d.w, d.cw, d.row, d.site, d.mir, d.row_y, d.row_flip, d.row_h, d.cell_start, d.cell_pin, d.ox, d.oy, d.px, d.py)

    def anneal(self, seed, moves, t0, t1, reach0, reach1):
        d = self.d
        return _free_anneal(seed, moves, t0, t1, reach0, reach1, CELL_ROOM, self.r, self.s, self.m, self.choices,
                            self.choice_start, self.start, self.cell, self.dx, self.dr, self.sign, self.mask, d.w, d.cw,
                            d.row, d.site, d.mir, d.row_y, d.row_flip, d.row_h, d.cell_start, d.cell_pin, d.pin_net,
                            d.ox, d.oy, d.px, d.py, d.net_start, d.net_pin, d.occ, d.zone)


def search_order(netlist, abstract, fp, seeds):
    """Orders of the datapath units, the best first: [(length, units from left to right)].

    Every seed starts from another shuffled order, and whole units may change places. Only the columns are
    looked at: the gates without a bit number are left out, so the lengths are smaller than those of place()."""
    out = []
    for seed in range(1, seeds + 1):
        d = Design(netlist, abstract, fp)
        shuffled = [str(u) for u in np.random.default_rng(seed).permutation(fp["blocks"][0]["units"])]
        datapath = [Block(d, b) for b in [{**fp["blocks"][0], "units": shuffled}] + fp["blocks"][1:]][0]
        place_across(d)
        d.update()
        length = datapath.anneal(seed, 200_000, 6000, 30, keep_bands=False, only_fixed=True)
        out.append((length, sorted(datapath.bands(), key=lambda u: datapath.bands()[u])))
    return sorted(out)


def place(netlist, abstract, fp, effort=1.0, seed=1, log=print):
    d = Design(netlist, abstract, fp)
    blocks = [Block(d, b) for b in fp["blocks"]]
    place_across(d)
    free = FreeCells(d)
    free.pack(seed)
    d.update()
    log(f"start: length {d.length()}, {len(free.r)} free objects, gates per tile: { {a: len(t) for a, t in free.tiles.items()} }")
    rounds = 3
    for k in range(rounds):
        hot = 1.0 / 4 ** k
        for b in blocks:
            b.anneal(seed + k, int(effort * (60000 if b is blocks[0] else 4000)), 3000 * hot, 30, keep_bands=True, only_fixed=k == 0)
        d.update()
        log(f"round {k}: columns, length {d.length()}")
        free.anneal(seed + k, int(effort * 6_000_000), 2000 * hot, 10, 6000 * hot, 80)
        log(f"round {k}: free cells, length {d.length()}")
    return finish(d, blocks, log)


def row_use(d, rows):
    """Share of the length of these rows that is covered by cells."""
    return PITCH * sum((d.occ[r] > 0).sum() for r in rows) / sum(b - a for r in rows for a, b in d.fp["rows"][r]["x"])


def gaps(d):
    """Free pieces of the rows, to be filled with cells that only continue well and rails: [[x, y, w, orientation]]."""
    out = []
    for r, spec in enumerate(d.fp["rows"]):
        for a, b in spec["x"]:
            used = d.occ[r, a // PITCH:b // PITCH] != 0
            edge = np.flatnonzero(np.diff(np.concatenate(([1], used, [1]))))
            out += [[int(a + lo * PITCH), spec["y"], int(hi - lo) * PITCH, spec["flip"] * FLIP]
                    for lo, hi in zip(edge[::2], edge[1::2])]
    return out


def unit_boxes(d, blocks):
    """One rectangle [x, y, w, h] per unit, for labels and camera.

    It holds the larger part of the unit: either its columns, all rows high, or the
    outline of its free cells. (memctl, for example, has a single column beside the
    RAM and most of its gates further down.)
    """
    bands = {u: (x0, int(d.row_y[b.spec["row0"]]), x1 - x0, b.spec["bits"] * d.row_h)
             for b in blocks for u, (x0, x1) in b.bands().items()}
    cells = d.netlist["cells"]
    unit = np.array([c[3] for c in cells])
    free = np.array([is_free(*c[3:]) for c in cells])
    out = {}
    for u in sorted(set(unit)):
        k = np.flatnonzero((unit == u) & free)
        if u in bands and 2 * len(k) < (unit == u).sum():
            out[u] = list(bands[u])
        else:
            x0, x1 = d.site[k].min() * PITCH, (d.site[k] + d.w[k]).max() * PITCH
            y0, y1 = d.row_y[d.row[k]].min(), d.row_y[d.row[k]].max() + d.row_h
            out[u] = [int(v) for v in (x0, y0, x1 - x0, y1 - y0)]
    return out


def finish(d, blocks, log):
    """Independent look at overlaps, then the output format (see README.md)."""
    d.occ[:] = 0
    for i in range(len(d.names)):
        d.put(i, d.row[i], d.site[i])
    cells = {n: [int(d.site[i]) * PITCH, int(d.row_y[d.row[i]]),
                 int(d.mir[i]) * MIRROR + int(d.row_flip[d.row[i]]) * FLIP] for i, n in enumerate(d.names)}
    fp, datapath = d.fp, blocks[0].spec
    use = row_use(d, range(len(fp["rows"]))), row_use(d, range(datapath["row0"], datapath["row0"] + datapath["bits"]))
    log(f"length {d.length()}, row use {use[0]:.2f}, in the datapath {use[1]:.2f}")
    return {"cells": cells, "macros": fp["macros"], "pads": fp["pads"], "die": fp["die"], "row_h": fp["row_h"],
            "units": unit_boxes(d, blocks), "fill": gaps(d)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", default=BUILD)
    ap.add_argument("--effort", type=float, default=1.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--search-order", type=int, metavar="N", help="only print the orders of the datapath units that N seeds find")
    a = ap.parse_args()
    with open(os.path.join(a.build, "floorplan.json")) as f:
        floor = json.load(f)
    if a.search_order:
        for length, units in search_order(*load(a.build), floor, a.search_order):
            print(length, *units)
    else:
        write(a.build, "placement", place(*load(a.build), floor, a.effort, a.seed))
