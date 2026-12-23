"""Placement and routing on a small stand-in chip, and the checker on damaged results.

The stand-in has 8 bits, 3 registers, 4 ROM banks and a tiny RAM, but the same
structure as the real chip. The whole flow runs in a few seconds.
"""
import copy
import importlib.util
import os
import random
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
sys.path.insert(0, os.path.join(ROOT, "pnr"))
import check  # noqa: E402
import floorplan  # noqa: E402
import place  # noqa: E402
import route  # noqa: E402
import standin  # noqa: E402
from cells import CELLS  # noqa: E402

quiet = lambda *a: None


@pytest.fixture(scope="module")
def chip(tmp_path_factory):
    work = str(tmp_path_factory.mktemp("pnr"))
    netlist, abstract = standin.write(work, **standin.SMALL)
    fp = floorplan.make(netlist, abstract)
    placement = place.place(netlist, abstract, fp, effort=0.05, log=quiet)
    routes, code = route.route(netlist, abstract, fp, placement, work, quiet=True)
    return dict(netlist=netlist, abstract=abstract, fp=fp, placement=placement, routes=routes, code=code, work=work)


def problems(chip, **changed):
    c = {**chip, **changed}
    return check.check(c["netlist"], c["abstract"], c["placement"], c["routes"])


def test_flow_is_clean(chip):
    assert chip["code"] == 0
    assert chip["routes"]["stats"]["shared"] == []
    assert problems(chip) == {}


def signal(chip, pins=3):
    """A net with some wires of its own."""
    nets = chip["routes"]["nets"]
    return next(n for n in sorted(nets) if n not in ("vdd", "gnd") and len(nets[n]["rects"]) >= pins and len(nets[n]["vias"]) >= pins)


@pytest.mark.parametrize("seed", range(6))
def test_checker_finds_a_missing_piece(chip, seed):
    """Taking away any single wire or via must open the net."""
    rng, routes = random.Random(seed), copy.deepcopy(chip["routes"])
    name = rng.choice([n for n in sorted(routes["nets"]) if n not in ("vdd", "gnd") and routes["nets"][n]["vias"]])
    part = rng.choice([p for p in ("rects", "vias") if routes["nets"][name][p]])
    pieces = routes["nets"][name][part]
    gone = pieces.pop(rng.randrange(len(pieces)))
    found = problems(chip, routes=routes)
    assert found, f"{gone} was taken from {name} and nobody noticed"


def test_checker_finds_a_short(chip):
    routes = copy.deepcopy(chip["routes"])
    a = signal(chip)
    layer, x0, y0, x1, y1 = routes["nets"][a]["rects"][0]
    other = next(n for n in sorted(routes["nets"]) if n not in (a, "vdd", "gnd"))
    routes["nets"][other]["rects"].append([layer, x0, y0, x0 + 4, y0 + 4])
    assert "shorts" in problems(chip, routes=routes)


def test_checker_finds_wires_too_close(chip):
    """A wire of another net two lambda beside a wire."""
    routes = copy.deepcopy(chip["routes"])
    a = signal(chip)
    layer, x0, y0, x1, y1 = routes["nets"][a]["rects"][0]
    other = next(n for n in sorted(routes["nets"]) if n not in (a, "vdd", "gnd"))
    routes["nets"][other]["rects"].append([layer, x1 + 2, y0, x1 + 6, y1])
    assert "spacing" in problems(chip, routes=routes)


def test_checker_finds_wire_in_macro(chip):
    routes = copy.deepcopy(chip["routes"])
    x, y, _ = chip["placement"]["macros"]["ram"]
    routes["nets"][signal(chip)]["rects"].append(["m3", x + 100, y + 100, x + 140, y + 104])
    assert "blocked" in problems(chip, routes=routes)


@pytest.mark.parametrize("pad", ["key[0]", "vdd"])
def test_checker_finds_a_pad_without_metal(chip, pad):
    routes, (x, y, w, h) = copy.deepcopy(chip["routes"]), chip["placement"]["pads"][pad]
    for net in routes["nets"].values():
        net["rects"] = [r for r in net["rects"] if r != ["m5", x, y, x + w, y + h]]
    assert any(f"pad {pad}" in text for text in problems(chip, routes=routes)["open nets"])


def test_checker_finds_a_strap_without_vias(chip):
    """Without the vias on the rails the rows have no supply."""
    routes = copy.deepcopy(chip["routes"])
    net = routes["nets"]["vdd"]
    net["vias"] = [v for v in net["vias"] if v[0] != "v1"]
    assert "supply" in problems(chip, routes=routes)


def macro_pins(chip, wanted):
    """[(macro, pin, layer, x, y)] on the chip, for the pins whose name passes `wanted`."""
    out = []
    for m in chip["netlist"]["macros"]:
        a, (x, y, turn) = chip["abstract"]["macros"][m["kind"]], chip["placement"]["macros"][m["name"]]
        out += [(m["name"], p, layer, x + px, y + (a["h"] - py if turn else py))
                for p, points in a["pins"].items() if wanted(p) for layer, px, py in points]
    return out


def test_checker_finds_supply_pins_on_one_thin_wire(chip):
    """The current of a whole memory must not come in through a single thin wire from its neighbour."""
    routes = copy.deepcopy(chip["routes"])
    pins = macro_pins(chip, lambda p: p == "vdd")
    (one, _, layer, x0, y), (two, _, _, x1, _) = [next(q for q in pins if q[0] == bank) for bank in ("rom0", "rom1")]
    assert layer == "m3"
    routes["nets"]["vdd"]["rects"].append([layer, x0 - 2, y - 2, x1 + 2, y + 2])
    assert any("one thin wire" in text and one in text and two in text for text in problems(chip, routes=routes)["supply"])


def test_checker_finds_overlapping_cells(chip):
    placement = copy.deepcopy(chip["placement"])
    a, b = sorted(placement["cells"])[:2]
    placement["cells"][a] = list(placement["cells"][b])
    assert "placement" in problems(chip, placement=placement)


def test_checker_finds_a_turned_cell(chip):
    """A cell in the wrong flip would join vdd and gnd rails."""
    placement = copy.deepcopy(chip["placement"])
    a = sorted(placement["cells"])[0]
    placement["cells"][a][2] ^= 2
    assert "supply" in problems(chip, placement=placement)


def wires_for_klayout(chip, routes):
    """All wires and vias as shapes of layout/shapes.py. The m1 pads of the cell pins are added,
    because they belong to the cells and not to the wires."""
    out, rails = [], []
    for name, net in routes["nets"].items():
        out += [(layer, *box, name) for layer, *box in net["rects"]]
        rails += [box for layer, *box in net["rects"] if layer == "m1"]
        for cut, x, y in net["vias"]:
            out.append((cut, x - 1, y - 1, x + 1, y + 1, name))
            if cut == "v1" and not any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in rails):
                out.append(("m1", x - 2, y - 2, x + 2, y + 2, name))
    return out


def klayout_check():
    """layout/check.py under another name, because pnr/ has a check.py too."""
    spec = importlib.util.spec_from_file_location("layout_check", os.path.join(ROOT, "layout", "check.py"))
    module = sys.modules["layout_check"] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_klayout_agrees_that_the_wires_are_legal(chip):
    """A second opinion on widths, distances and vias, with no code in common with pnr/check.py."""
    drc = klayout_check().drc
    assert drc(wires_for_klayout(chip, chip["routes"])) == []
    broken = copy.deepcopy(chip["routes"])
    layer, x0, y0, x1, y1 = broken["nets"][signal(chip)]["rects"][0]
    broken["nets"][signal(chip)]["rects"].append([layer, x1 + 2, y0, x1 + 6, y1])
    assert drc(wires_for_klayout(chip, broken)) != []


def test_columns_are_straight(chip):
    """Bit i stands in row i of its block, and every register column in one x position."""
    place_of = chip["placement"]["cells"]
    rows = {}
    for name, typ, _, unit, bit in chip["netlist"]["cells"]:
        if unit == "regs" and bit >= 0:
            rows.setdefault(bit, set()).add(place_of[name][1])
            if typ == "REGBIT":
                rows.setdefault(name.split("[")[0], set()).add(place_of[name][0])
    assert all(len(v) == 1 for v in rows.values())
    ys = [next(iter(rows[b])) for b in range(8)]
    assert ys == [ys[0] + 80 * b for b in range(8)]


def test_register_lines_are_straight(chip):
    """Inside the register array every net runs in one straight line: word and read-select lines up,
    the others along the row, on the same track in every cell."""
    nets, row_h, wide = chip["netlist"]["nets"], chip["abstract"]["row_h"], chip["abstract"]["cells"]["REGBIT"]["w"]
    lines, spots = {}, []
    for name, typ, pins, _, _ in chip["netlist"]["cells"]:
        if typ == "REGBIT":
            lines.update((nets[net], p) for p, net in zip(CELLS[typ].pins, pins))
            spots.append(chip["placement"]["cells"][name])
    x0, x1 = min(x for x, _, _ in spots), max(x for x, _, _ in spots) + wide
    y0, y1 = min(y for _, y, _ in spots), max(y for _, y, _ in spots) + row_h
    flipped = {y: o & 2 for _, y, o in spots}
    tracks = {}
    for net, p in lines.items():
        for layer, a0, b0, a1, b1 in chip["routes"]["nets"][net]["rects"]:
            if p in ("WL", "RA", "RB") and min(b1, y1) - max(b0, y0) > row_h:
                tracks.setdefault((p, net), set()).add((a0 - x0) % wide)
            elif p not in ("WL", "RA", "RB") and min(a1, x1) - max(a0, x0) > wide:
                row = y0 + (b0 - y0) // row_h * row_h
                tracks.setdefault((p, net), set()).add(row + row_h - b1 if flipped[row] else b0 - row)
    assert {net for _, net in tracks} == lines.keys()
    for p in CELLS["REGBIT"].pins:
        used = set.union(*(t for (q, _), t in tracks.items() if q == p))
        assert len(used) == 1, f"{p} lines use the tracks {sorted(used)}"


def test_register_lines_keep_away_from_metal_inside_the_cell(chip):
    """A bar of metal 2 on the first track of WL: the line must take the other track, or refuse."""
    abstract = copy.deepcopy(chip["abstract"])
    cell = abstract["cells"]["REGBIT"]
    assert cell["m2"] == [] and {x for x, _ in cell["pins"]["WL"]} == {4}
    cell["m2"], cell["pins"]["WL"] = [[2, 20, 6, 60]], [[4, 28], [36, 28]]
    lines = route.array_lines(chip["netlist"], abstract, chip["placement"])
    for name, typ, pins, _, _ in chip["netlist"]["cells"]:
        if typ == "REGBIT":
            layer, x0, _, x1, _ = lines[pins[CELLS[typ].pins.index("WL")]]["rects"][0]
            assert (layer, x0, x1) == ("m2", *(chip["placement"]["cells"][name][0] + x for x in (34, 38)))
    cell["pins"]["WL"] = [[4, 28]]
    with pytest.raises(RuntimeError, match="no straight lines"):
        route.array_lines(chip["netlist"], abstract, chip["placement"])


def test_every_pad_is_a_plate_of_its_net(chip):
    ports = {n: chip["netlist"]["nets"][i] for n, i in chip["netlist"]["ports"].items()} | {"vdd": "vdd", "gnd": "gnd"}
    assert ports.keys() == chip["placement"]["pads"].keys()
    for name, (x, y, w, h) in chip["placement"]["pads"].items():
        assert ["m5", x, y, x + w, y + h] in chip["routes"]["nets"][ports[name]]["rects"], name


def test_no_signal_runs_over_a_memory(chip):
    """The page shows the screen and the program there. Wires may only touch the rim, where the pins are."""
    kind = {m["name"]: m["kind"] for m in chip["netlist"]["macros"]}
    inner = []
    for name, (x, y, _) in chip["placement"]["macros"].items():
        m = chip["abstract"]["macros"][kind[name]]
        rim = 2 + max(min(px, py, m["w"] - px, m["h"] - py) for pts in m["pins"].values() for _, px, py in pts)
        inner.append((name, x + rim, y + rim, x + m["w"] - rim, y + m["h"] - rim))
    for net, shapes in chip["routes"]["nets"].items():
        for layer, x0, y0, x1, y1 in shapes["rects"]:
            for name, a0, b0, a1, b1 in inner:
                assert x0 >= a1 or x1 <= a0 or y0 >= b1 or y1 <= b0, f"{net} runs over {name} on {layer}"


def test_rows_are_full(chip):
    """Cells and fill together cover every row without holes or overlaps."""
    p, width = chip["placement"], {t: c["w"] for t, c in chip["abstract"]["cells"].items()}
    kind = {c[0]: c[1] for c in chip["netlist"]["cells"]}
    pieces = {}
    for name, (x, y, o) in p["cells"].items():
        pieces.setdefault(y, []).append((x, x + width[kind[name]]))
    for x, y, w, o in p["fill"]:
        pieces.setdefault(y, []).append((x, x + w))
    for row in chip["fp"]["rows"]:
        here = sorted(pieces.pop(row["y"]))
        for x0, x1 in row["x"]:
            part = [q for q in here if x0 <= q[0] < x1]
            assert [q[1] for q in part[:-1]] == [q[0] for q in part[1:]] and (part[0][0], part[-1][1]) == (x0, x1)
    assert not pieces


def test_macro_pins_keep_their_way_out(chip):
    """The points from a pin to the first one outside the memory belong to its net, because there is no other way."""
    grid = route.Grid(chip["netlist"], chip["abstract"], chip["fp"], chip["placement"])
    kind = {m["name"]: m["kind"] for m in chip["netlist"]["macros"]}
    net = {(m["name"], p): n for m in chip["netlist"]["macros"] for p, n in m["pins"].items()}
    for name, p, layer, x, y in macro_pins(chip, lambda p: p not in ("vdd", "gnd")):
        x0, y0, _ = chip["placement"]["macros"][name]
        x1, y1 = x0 + chip["abstract"]["macros"][kind[name]]["w"], y0 + chip["abstract"]["macros"][kind[name]]["h"]
        near = 4 + 2                                                       # metal spacing and half a wire: closed around the memory
        l, along = route.LAYERS.index(layer), (8, 0) if layer in ("m3", "m5") else (0, 8)
        outside = []
        for step in (-1, 1):
            a, b = x, y
            while grid.own[l, b // 8, a // 8] == net[name, p]:
                a, b = a + step * along[0], b + step * along[1]
            a, b = a - step * along[0], b - step * along[1]                # the last point that belongs to the net
            outside.append(not (x0 - near < a < x1 + near and y0 - near < b < y1 + near))
        assert any(outside), f"{name}.{p}"


def test_copies_of_a_tile_are_equal(chip):
    """The address gates of all ROM banks stand alike, those of the lower banks upside down; so do those of the tables."""
    place_of, macros = chip["placement"]["cells"], chip["placement"]["macros"]
    strip = [r["y"] for r in chip["fp"]["rows"] if any(a[2] == "strip" for a in r["areas"])]
    top_bank = max(y for n, (_, y, _) in macros.items() if n.startswith("rom"))
    tiles = {}
    for name, typ, _, unit, bit in chip["netlist"]["cells"]:
        bank, _, rest = name.partition(".")
        if bank in macros and bank != "ram" and bit < 0:
            x, y, turn = place_of[name]
            if bank.startswith("rom") and macros[bank][1] < top_bank:
                y = strip[0] + strip[-1] - y
            tiles.setdefault(bank, {})[rest] = (x - macros[bank][0], y, turn & 1)
    assert len(tiles) == 6 and len(tiles["rom0"]) > 30                       # 4 banks and 2 tables here
    for family in ("rom", "tab"):
        first, *others = [t for b, t in sorted(tiles.items()) if b.startswith(family)]
        assert others and all(t == first for t in others)


def test_loads_of_the_tables_stand_above_them_in_bit_order(chip):
    loads = sorted((bit, *chip["placement"]["cells"][n][:2]) for n, _, _, unit, bit in chip["netlist"]["cells"] if unit == "tabsel" and bit >= 0)
    assert [b for b, _, _ in loads] == list(range(8)) and [x for _, x, _ in loads] == sorted(x for _, x, _ in loads)
    top = chip["placement"]["macros"]["tab0"][1] + chip["abstract"]["macros"]["rom"]["h"]
    (y,) = {y for _, _, y in loads}
    assert top <= y < top + 2 * chip["abstract"]["row_h"]


def test_small_units_stay_together(chip):
    """The outlines of timer, tone, keys, table gates and RAM control do not overlap: each has a place of its own."""
    width, boxes = {t: c["w"] for t, c in chip["abstract"]["cells"].items()}, {}
    for name, typ, _, unit, bit in chip["netlist"]["cells"]:
        if unit in ("timer", "tone", "keys", "tabsel") or (unit == "memctl" and bit < 0):
            x, y, _ = chip["placement"]["cells"][name]
            a = boxes.setdefault(unit, [x, y, x, y])
            boxes[unit] = [min(a[0], x), min(a[1], y), max(a[2], x + width[typ]), max(a[3], y + 80)]
    assert len(boxes) == 5
    for u, a in boxes.items():
        for v, b in boxes.items():
            assert u == v or a[0] >= b[2] or b[0] >= a[2] or a[1] >= b[3] or b[1] >= a[3], f"{u} {a} and {v} {b}"


def test_unit_boxes(chip):
    """The page flies to these boxes, so most cells of a unit must be inside its box."""
    p, inside = chip["placement"], {}
    for name, typ, _, unit, bit in chip["netlist"]["cells"]:
        x, y, _ = p["cells"][name]
        bx, by, bw, bh = p["units"][unit]
        inside.setdefault(unit, []).append(bx <= x < bx + bw and by <= y < by + bh)
    assert inside.keys() == p["units"].keys()
    assert {u: sum(v) for u, v in inside.items() if sum(v) * 2 < len(v)} == {}
