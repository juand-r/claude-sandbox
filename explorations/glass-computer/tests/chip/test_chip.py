"""The whole chip as one drawing: does every check find what it is there for?

    .venv/bin/python -m pytest -q tests/chip          a little more than a minute on a quiet core

A small chip (small.py) goes the same way as the real one, with the same programs. Then it is damaged
on purpose, and each damage must be found, at the right place:

    a cut wire, a bridge between neighbours, a missing via, a missing contact inside a gate, a wrong
    program bit, a gate moved by one track, two gates exchanged, a transistor that is too wide

There are three independent finders. The design rules (layout/check.py), the comparison made by KLayout with
all names written into the drawing (layout/check.py, layout/chip.py), and the comparison that starts from
the pads only and uses nothing of KLayout but the reader of the file (layout/extract.py, layout/compare.py).
The page data have their own check (page_data.py), and their own damages.
"""
import base64
import copy
import gzip
import json
import os
import random
import shutil
import sys

import klayout.db as kdb
import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import page_data                                                       # noqa: E402
import small                                                           # noqa: E402  (also finds layout/, hw/, tsim/, pnr/, web/)
import chip                                                            # noqa: E402
import compare                                                         # noqa: E402
import export                                                          # noqa: E402
import extract                                                         # noqa: E402
import flatten                                                         # noqa: E402
import ram                                                             # noqa: E402
import stdcells                                                        # noqa: E402
from check import drc, extract as klayout_extract                      # noqa: E402
from process import diffusion_ff, gate_ff, wire_ff                     # noqa: E402
from rules import GRID as TRACK, WIRE                                  # noqa: E402
from shapes import draw, layer_info, new_layout                        # noqa: E402

SUPPLY = ("gnd", "vdd")


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    """The small chip with all its files, made by the same steps as build/ (layout/build.sh)."""
    path = str(tmp_path_factory.mktemp("small"))
    program = small.write(path)
    chip.do_draw(path, program)
    assert extract.main(path, program) == 0
    for end in (".tnet", ".tnet.json"):
        shutil.copy(os.path.join(path, "extracted" + end), os.path.join(path, "chip" + end))
    export.main(path, "layout")
    return path


@pytest.fixture(scope="module")
def parts(folder):
    return chip.load(folder, os.path.join(folder, "program.json"))


# ---- damages ----------------------------------------------------------------------------------
# Each takes the parts of the chip and changes them. It returns names that must appear in the findings.

def signals(routes):
    return [n for n in sorted(routes["nets"]) if n not in SUPPLY]


def cut_wire(parts):
    """Takes 4 lambda out of a long wire on m3, where no via stands. That is far enough apart for the rules."""
    for name in signals(parts["routes"]):
        net = parts["routes"]["nets"][name]
        for k, (layer, x0, y0, x1, y1) in enumerate(net["rects"]):
            at = (x0 + x1) // 2
            if layer == "m3" and x1 - x0 > 10 * TRACK and not any(abs(x - at) < TRACK and y0 < y < y1 for _, x, y in net["vias"]):
                net["rects"][k:k + 1] = [[layer, x0, y0, at - 2, y1], [layer, at + 2, y0, x1, y1]]
                return [name]


def bridge(parts):
    """Joins two wires on m3 that lie on neighbouring tracks."""
    wires = [(name, r) for name in signals(parts["routes"]) for r in parts["routes"]["nets"][name]["rects"] if r[0] == "m3"]
    at = {(r[2], x): name for name, r in wires for x in range(r[1], r[3], WIRE)}
    for name, (layer, x0, y0, x1, y1) in wires[len(wires) // 2:]:
        x = x0 + (x1 - x0) // (2 * TRACK) * TRACK
        other = at.get((y0 + TRACK, x))
        if other and other != name:
            parts["routes"]["nets"][name]["rects"].append([layer, x, y1, x + WIRE, y0 + TRACK])
            return [name, other]


def missing_via(parts):
    """Takes away a via between m2 and m3 of a signal in the middle of the list."""
    names = signals(parts["routes"])
    for name in names[len(names) // 3:]:
        vias = parts["routes"]["nets"][name]["vias"]
        k = next((k for k, v in enumerate(vias) if v[0] == "v2"), None)
        if k is not None:
            del vias[k]
            return [name]


def wrong_bit(parts):
    """Turns over bit 9 of word 5 of bank 1. The memory of the program is changed, not the program."""
    parts["image"]["rom"][256 + 5] ^= 1 << 9
    return ["rom1.r[5]", "rom1.bl[9]"]


def moved_gate(parts):
    """Moves a gate one track to the right, into a gap, so that it does not run into another gate."""
    gaps = {(x, y) for x, y, *_ in parts["placement"]["fill"]}
    for name, kind, *_ in parts["netlist"]["cells"]:
        x, y, _ = place = parts["placement"]["cells"][name]
        if (x + stdcells.cell_shapes(kind)[0], y) in gaps:
            place[0] += TRACK
            return [name]


def exchanged_gates(parts):
    """Exchanges two gates of one kind on paper. The drawing stays the same, but the wires now lead to the other one."""
    kinds = {}
    for name, kind, *_ in parts["netlist"]["cells"]:
        x, y, turn = parts["placement"]["cells"][name]
        if (kind, turn) in kinds:
            other = kinds[kind, turn]
            cells = parts["placement"]["cells"]
            cells[name], cells[other] = cells[other], cells[name]
            return [parts["netlist"]["nets"][p] for c in parts["netlist"]["cells"] if c[0] in (name, other) for p in c[2]]
        kinds[kind, turn] = name


def changed_tile(top, kind, change):
    """Gives the first gate of this kind a drawing of its own, on which change(cell) works. Returns its place."""
    layout = top.layout()
    inst = next(i for i in top.each_inst() if i.cell.name == kind)
    own = layout.create_cell(kind + "_damaged")
    own.copy_shapes(inst.cell)
    inst.cell_index = own.cell_index()
    change(own)
    return inst.trans.disp


def gate_at(parts, place, kind):
    """Name and nets of the gate of this kind whose drawing was put there."""
    for name, k, pins, *_ in parts["netlist"]["cells"]:
        if k == kind:
            x, y, turn = parts["placement"]["cells"][name]
            w, h = stdcells.cell_shapes(kind)[0], parts["placement"]["row_h"]
            if (x + w * bool(turn & chip.MIRROR), y + h * bool(turn & chip.FLIP)) == (place.x, place.y):
                return name, [parts["netlist"]["nets"][p] for p in pins]


def missing_contact(top, parts):
    """An inverter without the contact between its input and its gates."""
    _, x0, y0, x1, y1, _ = next(s for s in stdcells.cell_shapes("INV")[1] if s[0] == "cont" and s[5] == "A")

    def change(cell):
        shapes = cell.shapes(cell.layout().layer(layer_info("cont")))
        here = [s for s in shapes.each() if s.bbox() == kdb.Box(x0, y0, x1, y1)]
        assert len(here) == 1
        shapes.erase(here[0])
    name, nets = gate_at(parts, changed_tile(top, "INV", change), "INV")
    return [nets[0]]


def wide_transistor(top, parts):
    """An INV4 whose n transistors are one lambda wider than they should be."""
    def change(cell):
        shapes = cell.shapes(cell.layout().layer(layer_info("ndiff")))
        top_edge = max(s.bbox().top for s in shapes.each())
        for s in list(shapes.each()):
            if s.bbox().top == top_edge:
                b = s.bbox()
                shapes.insert(kdb.Box(b.left, b.top, b.right, b.top + 1))
    name, nets = gate_at(parts, changed_tile(top, "INV4", change), "INV4")
    return nets


ON_PAPER = (cut_wire, bridge, missing_via, wrong_bit, moved_gate)      # these change the parts before the chip is drawn
IN_THE_DRAWING = (missing_contact, wide_transistor)                    # and these the drawing


def damaged(parts, *damages):
    """Draws the chip with these damages. Returns (drawing, {damage: names that must be found})."""
    changed, expected = copy.deepcopy(parts), {}
    for d in damages:
        if d in ON_PAPER:
            expected[d] = d(changed)
    top = chip.draw_chip(new_layout(), **changed)
    for d in damages:
        if d in IN_THE_DRAWING:
            expected[d] = d(top, parts)
    assert all(expected[d] for d in damages), f"nothing to damage: {expected}"
    return top, expected


def findings(top, parts, tmp_path):
    """What layout/extract.py says about a drawing."""
    path = str(tmp_path / "damaged.oas")
    chip.save(top, path)
    try:
        return extract.compare(path, **parts)[2]
    except extract.Wrong as e:                  # the drawing cannot even be read as transistors
        return [str(e)]


# ---- the comparison that starts from the pads -----------------------------------------------------

@pytest.mark.parametrize("damage", [cut_wire, bridge, missing_via, missing_contact, wide_transistor], ids=lambda d: d.__name__)
def test_extraction_finds(parts, tmp_path, damage):
    top, expected = damaged(parts, damage)
    found = findings(top, parts, tmp_path)
    print(len(found), "findings, for example", found[:3])
    assert all(any(name in line for line in found) for name in expected[damage]), (expected, found[:10])
    assert len(found) < 60, "one damage must not make the rest of the chip unknown"


def test_extraction_finds_the_wrong_bit_and_nothing_else(parts, tmp_path):
    top, _ = damaged(parts, wrong_bit)
    found = findings(top, parts, tmp_path)
    was_one = parts["image"]["rom"][256 + 5] >> 9 & 1
    assert len(found) == 1 and found[0].startswith("only in the circuit: " if was_one else "only drawn: "), found[:5]
    assert "n from gnd to rom1.bl[9], gate rom1.r[5] 4/2" in found[0]


def test_extraction_finds_a_moved_gate(parts, tmp_path):
    """The vias of the wires miss the pins by a track. Some of them end in nothing, others on another pin."""
    top, _ = damaged(parts, moved_gate)
    assert findings(top, parts, tmp_path)


def test_extraction_finds_exchanged_gates(parts, folder):
    """The drawing is right, but the page would show wrong names. Only the places can tell."""
    paper = copy.deepcopy(parts)
    names = exchanged_gates(paper)
    found = extract.compare(os.path.join(folder, chip.FILE), **paper)[2]
    assert found and all("should be on" in line for line in found), found[:5]
    assert all(any(line.startswith(f"{name} should") for name in names) for line in found if "." not in line.split()[0]), found[:5]


# ---- the rules and KLayout's comparison ------------------------------------------------------------

def test_rules_find_a_gate_in_its_neighbour(parts):
    """The rest of the chip must be clean."""
    crowded = copy.deepcopy(parts)
    name, x, y = run_into(crowded)
    violations = drc(chip.draw_chip(new_layout(), **crowded))
    print(len(violations), "violations, for example", violations[:3])
    assert violations, "a gate stands on another one and no rule is broken"
    assert all(abs(v.x0 - x) < 200 and abs(v.y0 - y) < 100 for v in violations), violations[:5]


def test_klayout_finds_every_damage(parts):
    """All damages at once, and nothing else may be reported."""
    top, expected = damaged(parts, cut_wire, bridge, missing_via, wrong_bit, missing_contact, wide_transistor)
    report = chip.compare(top, **parts)
    text = "\n".join(report.differences)
    print(expected)
    print(text)
    for damage in (cut_wire, missing_via):
        assert f"open: {expected[damage][0]} is in 2 separate pieces" in text, damage
    without_gate = expected[missing_contact][0]                          # the gates have no name in the drawing now
    assert f"only in the schematic: n transistor, gate {without_gate} " in text
    a, b = sorted(expected[bridge])
    assert f"short: {a} and {b} are connected" in text
    assert any("rom1.r[5]" in d and "rom1.bl[9]" in d for d in report.differences)
    gate, output = expected[wide_transistor]
    assert f"wrong size: n transistor, gate {gate} 36/2, from gnd to {output} at " in text


def run_into(parts):
    """Moves a gate by one track into its neighbour. Returns its name and place."""
    starts = {(x, y): name for name, (x, y, _) in parts["placement"]["cells"].items()}
    for name, kind, *_ in parts["netlist"]["cells"]:
        x, y, _ = place = parts["placement"]["cells"][name]
        if (x + stdcells.cell_shapes(kind)[0], y) in starts:
            place[0] += TRACK
            return name, x, y


# ---- the comparison itself ---------------------------------------------------------------------------

def shuffled(names, fets, r):
    """The same circuit, as if it came out of a drawing: other numbers, other order, wide transistors as two fingers."""
    n = len(fets["type"])
    twice = np.concatenate([np.arange(n), np.flatnonzero(fets["width"] >= 16)])
    r.shuffle(twice)
    out = {k: fets[k][twice].astype(np.int64) for k in ("type", "gate", "source", "drain", "width", "length")}
    out["width"] = np.where(out["width"] >= 16, out["width"] // 2, out["width"])
    new = np.array(r.sample(range(len(names)), len(names)))
    for k in ("gate", "source", "drain"):
        out[k] = new[out[k]]
    turn = np.array([r.random() < 0.5 for _ in twice])
    out["source"], out["drain"] = np.where(turn, out["drain"], out["source"]), np.where(turn, out["source"], out["drain"])
    return out, new


def change_one(fets, r, how):
    """One small change to a list of transistors."""
    n = len(fets["type"])
    k, other = r.sample(range(n), 2)
    if how == "missing":
        return {name: np.delete(v, k) for name, v in fets.items()}
    fets = {name: v.copy() for name, v in fets.items()}
    if how in ("width", "length"):
        fets[how][k] += 2
    elif how == "type":
        fets["type"][k] ^= 1
    elif how in ("gate", "drain"):                       # led to another net
        fets[how][k] = next(net for net in fets[how][r.sample(range(n), n)] if net != fets[how][k])
    elif how == "short":
        a, b = fets["gate"][k], next(net for net in fets["gate"][r.sample(range(n), n)] if net != fets["gate"][k])
        for name in ("gate", "source", "drain"):
            fets[name][fets[name] == b] = a
    elif how == "open":                                  # one gate comes off its net
        fets["gate"][k] = max(fets[name].max() for name in ("gate", "source", "drain")) + 1
    return fets


@pytest.fixture(scope="module")
def gates_only(parts):
    """The circuit of the small chip without its memories."""
    names, fets = flatten.flatten({**parts["netlist"], "macros": []})
    used = np.unique(np.concatenate([fets[k] for k in ("gate", "source", "drain")]))
    return names, fets, [n for n in ("gnd", "vdd", *parts["netlist"]["ports"]) if names.index(n) in used]


def match_shuffled(gates_only, r, how=None):
    names, fets, ports = gates_only
    drawn, new = shuffled(names, fets, r)
    if how:
        drawn = change_one(drawn, r, how)
    pads = {p: int(new[names.index(p)]) for p in ports}
    places = {name: int(new[i]) for i, name in enumerate(names)}
    return compare.match(drawn, fets, names, pads, np.zeros((len(drawn["type"]), 4), int), places), new


def test_a_shuffled_circuit_is_recognised(gates_only):
    result, new = match_shuffled(gates_only, random.Random(1))
    assert result.differences == []
    names, fets, _ = gates_only
    used = np.unique(np.concatenate([fets[k] for k in ("gate", "source", "drain")]))
    wrong = [(names[i], result.names[new[i]]) for i in used if result.names[new[i]] != names[i]]
    # Only nets inside a stack may have changed places, because the order in a stack does not count.
    works = set(fets["gate"].tolist())
    assert not [w for w in wrong if names.index(w[0]) in works], wrong[:5]


@pytest.mark.parametrize("how", ["missing", "width", "length", "type", "gate", "drain", "short", "open"])
def test_any_single_change_is_a_difference(gates_only, how):
    for seed in range(3):
        result, _ = match_shuffled(gates_only, random.Random(100 + seed), how)
        assert result.differences, f"{how}, seed {seed}: nobody noticed"


# ---- capacitances --------------------------------------------------------------------------------------

def klayout_capacitance(top, found, net):
    """Capacitance of a net from the areas and edges that KLayout measures, with the same constants."""
    def drawn(layer):
        return kdb.Region(top.begin_shapes_rec(top.layout().layer(layer_info(layer))))

    def shapes(layer):
        return found.l2n.shapes_of_net(net, found.regions[layer], True).merged()
    channels, total = {kind: (drawn(kind + "diff") & drawn("poly")).merged() for kind in "np"}, 0.0
    along = lambda region, others: (region.edges() & others.edges()).length()
    for layer in ("m1", "m2", "m3", "m4", "m5", "poly"):
        r, cut = shapes(layer), kdb.Region()
        if layer == "poly":
            cut = channels["n"] + channels["p"]
            r -= cut
        plate = wire_ff(layer, 1, 2) - wire_ff(layer, 1, 1)                 # of one square lambda
        edge = (wire_ff(layer, 1, 1) - plate) / 2                           # of one lambda of edge: a wire has two
        total += r.area() * plate + (r.perimeter() - along(r, cut)) * edge
    for kind, channel in channels.items():
        r = shapes(kind + "diff")
        gated = along(r, channel)
        total += diffusion_ff(kind, r.area(), r.perimeter() - gated, gated)
    return total


@pytest.mark.parametrize("what", ["DFF", "XOR2", "ram"])
def test_capacitance_agrees_with_klayout(what, tmp_path):
    """Areas and edges are measured by counting points. KLayout measures the same polygons in its own way."""
    layout = new_layout()
    if what == "ram":
        top = ram.draw_ram(layout, rows=2, cols=32)
        places = ram.ram_names(2, 32)
    else:
        top = draw(layout, what, stdcells.cell_shapes(what)[1])
        places = [(layer, x, y, node) for node, layer, x, y in chip.cell_names(what)]
    found = klayout_extract(top)
    assert not found.problems
    path = str(tmp_path / "part.oas")
    chip.save(top, path)
    boxes, _ = extract.read_boxes(path)
    boxes = {layer: b + TRACK for layer, b in boxes.items()}                # away from the edge of the sheet
    asked = extract.by_layer([(layer, x + TRACK, y + TRACK, name) for layer, x, y, name in places])
    drawn = extract.extract(boxes, {layer: (x, y) for layer, (x, y, _) in asked.items()})
    nets = {n.expanded_name(): n for n in found.l2n.netlist().circuit_by_name(top.name).each_net()}
    ours = {name: int(net) for layer, (_, _, names) in asked.items() for name, net in zip(names, drawn.seen[layer])}
    ends = np.zeros(len(drawn.cap))
    for k, kind in enumerate("np"):
        of_kind = drawn.type == k
        ends += np.bincount(drawn.gate[of_kind], gate_ff(kind, drawn.width[of_kind], drawn.length[of_kind]), len(ends))
    compared = 0
    for name, net in ours.items():
        if name in nets:
            assert drawn.cap[net] - ends[net] == pytest.approx(klayout_capacitance(top, found, nets[name]), rel=1e-6, abs=1e-6), name
            compared += 1
    print(compared, "nets compared")
    assert compared == len(ours), sorted(set(ours) - set(nets))[:5]


# ---- strengths ------------------------------------------------------------------------------------------

def test_a_finger_has_the_strength_of_the_whole_transistor():
    """Nets: 1 gnd, 2 vdd, 3 to 5 signals. (type, gate, source, drain, width, length) -> strength."""
    wanted = [((0, 3, 1, 4, 4, 2), 3), ((0, 3, 4, 1, 4, 2), 3),       # two fingers of 4, one turned over: 8 wide
              ((0, 3, 4, 5, 4, 2), 2),                                # 4 wide and alone: the way to a memory cell
              ((1, 1, 2, 4, 4, 8), 1), ((1, 1, 2, 4, 4, 8), 1),       # two loads side by side stay weak
              ((1, 3, 2, 4, 16, 2), 3)]
    columns = np.array([t for t, _ in wanted]).T
    drawn = extract.Drawn(*columns, box=np.zeros((len(wanted), 4), int), cap=np.zeros(6), seen={})
    names, arrays = extract.simulator_file(drawn, ["", "gnd", "vdd", "a", "b", "c"])
    assert names == ["gnd", "vdd", "a", "b", "c"]
    assert arrays["strength"].tolist() == [s for _, s in wanted]


# ---- the page ---------------------------------------------------------------------------------------------

def test_the_page_shows_the_drawing(folder):
    wrong, numbers = page_data.check(folder, os.path.join(folder, "program.json"))
    print(numbers)
    assert wrong == []


def test_damaged_page_data_are_found(folder, parts):
    """Several damages at once, each at another place. Every one must be in the list."""
    page = page_data.page_shapes(folder)
    r, t, layers = page["rects"], page["transistors"], page["layers"]
    first = {layer: r["layerOf"].index(k) for k, layer in enumerate(layers)}

    def box(k):
        return [r[c][k] for c in ("x0", "y0", "x1", "y1")]
    expected = []
    r["x1"][first["m4"]] += 1                                     # a wire that is one lambda too long
    expected.append("m4: 0 points of the drawing are missing on the page and ")
    r["net"][first["m2"] + 7] = page["nets"].index("clk")         # a wire in the colour of another net
    expected.append(f"m2 {box(first['m2'] + 7)} is clk on the page, but ")
    t["net"][100] = page["nets"].index("clk")                     # a transistor with the wrong gate net
    expected.append(f"transistor only on the page: {'np'[t['kind'][100]]} at {tuple(t[c][100] for c in ('x0', 'y0', 'x1', 'y1'))} with gate clk")
    lost = page["nets"].index("reset")
    page["netT"][lost] += 1                                       # a net that leads to the wrong place in the simulator
    expected.append("net reset of the page leads to number")
    ones = next(a for a in page["arrays"] if a["template"] == "rom_bit" and a["block"] == "rom0")
    ones["flips"] = [0, 0]                                        # an array whose odd rows are not turned over
    expected.append("m1: ")
    page["cells"][3][2] += TRACK                                  # a gate in the wrong place
    expected.append("the list of gates on the page is not that of the placement")
    gone = first["v3"]                                            # a via that is not there
    for column in r.values():
        del column[gone]
    expected.append("v3: 4 points of the drawing are missing on the page and 0 are too many")
    wrong, _ = page_data.check(folder, os.path.join(folder, "program.json"), page)
    missing = [e for e in expected if not any(line.startswith(e) for line in wrong)]
    assert not missing, (missing, wrong[:10])


def test_files_that_do_not_belong_together_are_found(folder, parts, tmp_path):
    for name in [chip.FILE, "origin.json"] + [kind + end for kind in ("chip", "extracted") for end in (".tnet", ".tnet.json")]:
        shutil.copy(os.path.join(folder, name), tmp_path)

    def checked(ok, file, image=parts["image"]):
        with open(tmp_path / chip.CHECKED_FILE, "w") as f:
            json.dump({"ok": ok, "file": file}, f)
        return page_data.other_files(str(tmp_path), image)
    good = chip.fingerprint(tmp_path / chip.FILE)
    assert checked(True, good) == []
    assert checked(False, good) == checked(True, "another") == [f"{chip.FILE} is not the drawing that passed layout/chip.py check"]
    other = copy.deepcopy(parts["image"])
    other["tables"][0] ^= 1
    assert len(checked(True, good, other)) == 1
    with open(tmp_path / "chip.tnet", "r+b") as f:                 # the strength of one transistor
        f.seek(5000)
        byte = f.read(1)[0]
        f.seek(5000)
        f.write(bytes([byte ^ 1]))
    assert checked(True, good) == ["chip.tnet is not extracted.tnet"]


def test_a_finished_page_with_other_files_is_found(folder, tmp_path):
    """Packed as web/build.mjs does it."""
    program, inside = os.path.join(folder, "program.json"), {}
    for name in ("chip.json", "chip.bin", "chip.tnet", "origin.json", "netlist.json", "program.json"):
        with open(os.path.join(folder, name), "rb") as f:
            inside[name] = f.read()

    def look(**other):
        packed = {name: base64.b64encode(gzip.compress(data)).decode() for name, data in (inside | other).items()}
        (tmp_path / "page.html").write_text(f"<script>globalThis.GLASS_FILES = {json.dumps(packed)};\nglobalThis.GLASS_WORKER = \"{{}};\";</script>")
        return page_data.finished_page(str(tmp_path / "page.html"), folder, program)
    assert look() == []
    for name in inside:
        found = look(**{name: inside[name][:-1] + b" "})
        assert len(found) == 1 and found[0].startswith(name)


def test_the_page_with_another_program_is_found(folder, parts, tmp_path):
    """The page takes the bits from the program, the drawing has them as transistors."""
    image = copy.deepcopy(parts["image"])
    image["rom"][7] ^= 1 << 3
    path = str(tmp_path / "other.json")
    with open(path, "w") as f:
        json.dump(image, f)
    wrong, _ = page_data.check(folder, path)
    assert any("rom0.r[7]" in line for line in wrong), wrong[:5]
