"""Placement and routing on a small stand-in chip, and the checker on damaged results.

The stand-in has 8 bits, 3 registers, 4 ROM banks and a tiny RAM, but the same
structure as the real chip. The whole flow runs in a few seconds.
"""
import copy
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
    """Move a whole net by two lambda: spacing or pins must complain."""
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


def test_checker_finds_a_strap_without_vias(chip):
    """Without the vias on the rails the rows have no supply."""
    routes = copy.deepcopy(chip["routes"])
    net = routes["nets"]["vdd"]
    net["vias"] = [v for v in net["vias"] if v[0] != "v1"]
    assert "supply" in problems(chip, routes=routes)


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
