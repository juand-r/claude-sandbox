"""Compares what the page shows with the drawing that was checked.

    .venv/bin/python tests/chip/page_data.py PROGRAM.json [--build FOLDER] [--page dist/index.html]

page_shapes.mjs loads chip.json and chip.bin with the page's own modules. Here the parts are put
together again: the rectangles of gates and wires, the wires of the memory blocks, and every
tile of every array, turned and left out as the page does it. Then

- every layer must cover exactly the same points as in build/glass.oas,
- every rectangle with a net must lie on that net, as extracted from the drawing,
- the page must have exactly the transistors of build/extracted.tnet: same place, same type,
  same net at the gate, the ones in the memory blocks included,
- the numbers that lead from the nets of the page to those of the simulator must be right,
- the page must have every gate of the netlist where placement.json puts it,
- build/glass.oas must be the file that passed "layout/chip.py check", and chip.tnet, which the page
  simulates, must be extracted.tnet, taken from this file with this program.

With --page it also looks into the finished page (web/build.mjs) and makes sure that the files inside
are the ones that were compared here. This is the last thing to do before the page is published.
"""
import argparse
import base64
import gzip
import json
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path[:0] = [os.path.join(ROOT, d) for d in ("layout", "hw", "tsim")]
import flatten                                                         # noqa: E402
import ram                                                             # noqa: E402
import rom                                                             # noqa: E402
from chip import CHECKED_FILE, FILE, LETTERS_FILE, bank_words, fingerprint, load      # noqa: E402
from extract import extract, image_crc, paint, read_boxes, sheet_size  # noqa: E402

NOTHING = -1                       # net of a rectangle without one
SILENT = ("nwell", "ndiff", "pdiff")        # layers with rectangles that belong to no net: wells and channels


def page_shapes(folder):
    done = subprocess.run(["node", os.path.join(HERE, "page_shapes.mjs"), folder], capture_output=True)
    assert done.returncode == 0, done.stderr.decode()
    return json.loads(done.stdout)


def tiles(array, words):
    """Which tiles of an array are drawn: (i, j, mirrored in x, flipped in y), one number for each tile."""
    i, j = (v.ravel() for v in np.meshgrid(np.arange(array["nx"]), np.arange(array["ny"]), indexing="ij"))
    when = array.get("when")
    if when == "bit":
        keep = (np.array(words, np.int64)[j] >> i) & 1 == 1
    else:
        keep = (j >> i) & 1 == {"row0": 0, "row1": 1}[when] if when else np.ones(len(i), bool)
    i, j = i[keep], j[keep]
    turned = [{0: 0 * k, 1: k % 2, 2: 1 - k % 2, 3: 0 * k + 1}[how].astype(bool) for how, k in zip(array["flips"], (i, j))]
    return i, j, *turned


def in_tiles(array, box, i, j, mirrored, flipped):
    """The same box of all these tiles, on the chip."""
    x0, y0, x1, y1 = box
    left, right = np.where(mirrored, array["w"] - x1, x0), np.where(mirrored, array["w"] - x0, x1)
    low, high = np.where(flipped, array["h"] - y1, y0), np.where(flipped, array["h"] - y0, y1)
    x, y = array["x"] + i * array["dx"], array["y"] + j * array["dy"]
    return np.stack([x + left, y + low, x + right, y + high], 1)


def without(box, holes):
    """The rectangles that are left of a box when the holes are cut out of it."""
    left = [tuple(box)]
    for a, b, c, d in holes:
        cut = []
        for x0, y0, x1, y1 in left:
            if a >= x1 or c <= x0 or b >= y1 or d <= y0:
                cut.append((x0, y0, x1, y1))
                continue
            low, high = max(b, y0), min(d, y1)
            cut += [p for p in ((x0, y0, x1, low), (x0, high, x1, y1), (x0, low, max(a, x0), high), (min(c, x1), low, x1, high))
                    if p[0] < p[2] and p[1] < p[3]]
        left = cut
    return left


class Page:
    """Everything the page draws. Nets are the numbers of the simulator, from their names."""

    def __init__(self, page, netlist, image, number):
        self.boxes = {layer: [] for layer in page["layers"]}
        self.nets = {layer: [] for layer in page["layers"]}
        self.gates = []                                          # (boxes, type, net)
        self.wrong = []
        names = page["nets"]
        to = np.array([number.get(n, NOTHING) for n in names] + [NOTHING] * (page["noNet"] + 1 - len(names)))
        r = {k: np.array(v) for k, v in page["rects"].items()}
        for k, layer in enumerate(page["layers"]):
            here = r["layerOf"] == k
            self.add(layer, np.stack([r[c][here] for c in ("x0", "y0", "x1", "y1")], 1), to[r["net"][here]])
        t = {k: np.array(v) for k, v in page["transistors"].items()}
        self.gates.append((np.stack([t[c] for c in ("x0", "y0", "x1", "y1")], 1), t["kind"], to[t["net"]]))
        for name, at in zip(names, page["netT"]):
            if at != number.get(name, -1):
                self.wrong.append(f"net {name} of the page leads to number {at} of the simulator instead of {number.get(name)}")
        blocks = {m["name"]: m for m in netlist["macros"]}
        # Some wires of the memory blocks belong to a line inside the block. The page has no number for
        # such a net, but the file has its name.
        self.inner = {}                                          # (layer, box) -> net
        for m in page["macros"]:
            for layer, x0, y0, x1, y1, node in m["rects"]:
                if node not in (None, "gnd", "vdd") and node not in blocks[m["name"]]["pins"]:
                    self.inner[layer, m["x"] + x0, m["y"] + y0, m["x"] + x1, m["y"] + y1] = number.get(f"{m['name']}.{node}", NOTHING)
        for a in page["arrays"]:
            self.add_array(a, page["templates"][a["template"]], blocks[a["block"]], netlist["nets"], image, number)

    def add(self, layer, boxes, nets):
        self.boxes[layer].append(boxes)
        self.nets[layer].append(nets)

    def add_array(self, a, template, block, nets, image, number):
        name = a["block"]
        turned = tiles(a, bank_words(image, name) if a["kind"] != "ram" else [])
        i, j = (v.tolist() for v in turned[:2])
        pins, known = {pin: nets[n] for pin, n in block["pins"].items()}, {}

        def net(role):
            """The net of a role of the template in each of the tiles."""
            if role not in known:
                if role is None:
                    known[role] = np.full(len(i), NOTHING)
                elif role in ("gnd", "vdd"):
                    known[role] = np.full(len(i), number[role])
                else:
                    node = ram.node if a["kind"] == "ram" else lambda role, i, j: rom.ROLES[role](i, j) if role in rom.ROLES else role
                    nodes = [node(role, *at) for at in zip(i, j)]
                    known[role] = np.array([number.get(pins.get(n, f"{name}.{n}"), NOTHING) for n in nodes], np.int64)
            return known[role]

        for layer, *box, role in template["rects"]:
            # The plate of a stripe has holes, which the template lists beside it.
            for part in without(box, template.get("slots", ())) if layer == "m5" else [box]:
                self.add(layer, in_tiles(a, part, *turned), net(role))
        for *box, role, is_p in a["gates"]:
            self.gates.append((in_tiles(a, box, *turned), np.full(len(i), is_p, np.int64), net(role)))


def check(folder, program, page=None):
    """Returns (list of everything that is wrong, line with numbers). page: instead of what page_shapes() reads."""
    parts = load(folder, program)
    names, arrays = flatten.read(os.path.join(folder, "extracted.tnet"))
    number = {n: i for i, n in enumerate(names)}
    raw = page or page_shapes(folder)
    page = Page(raw, parts["netlist"], parts["image"], number)
    boxes, _ = read_boxes(os.path.join(folder, FILE))
    shown = {layer: np.concatenate(b).astype(np.int32) for layer, b in page.boxes.items()}
    wrong, size = list(page.wrong), sheet_size({k: np.concatenate([boxes[k], shown[k]]) for k in boxes})

    # The same points in every layer.
    for layer in boxes:
        a, b = paint(boxes[layer], *size), paint(shown[layer], *size)
        if (a != b).any():
            y, x = (int(v[0]) for v in np.nonzero(a != b))
            wrong.append(f"{layer}: {int((a > b).sum())} points of the drawing are missing on the page and {int((a < b).sum())} are too many, the first at ({x},{y})")
        del a, b

    # The nets, at the middle of every rectangle.
    middle = {layer: ((b[:, 0] + b[:, 2]) // 2, (b[:, 1] + b[:, 3]) // 2) for layer, b in shown.items()}
    drawn = extract(boxes, middle)
    own = own_numbers(drawn, arrays, os.path.join(folder, "extracted.npz"))
    with open(os.path.join(folder, LETTERS_FILE)) as f:
        letters = {tuple(r) for r in json.load(f)["rects"]}
    with_net = 0
    for layer, seen in drawn.seen.items():
        there, wanted = own[seen], np.concatenate(page.nets[layer])
        for k in np.flatnonzero(wanted == NOTHING).tolist() if layer != "nwell" else []:
            place = (layer, *shown[layer][k].tolist())
            if place in letters and there[k] != NOTHING:
                wrong.append(f"the letters touch {names[there[k]]} at {place}")
            wanted[k] = page.inner.get(place, NOTHING)
            if wanted[k] == NOTHING and layer not in SILENT and place not in letters:
                wrong.append(f"{place} has no net on the page")
        with_net += int((wanted != NOTHING).sum())
        for k in np.flatnonzero((there != wanted) & (wanted != NOTHING)).tolist():
            wrong.append(f"{layer} {shown[layer][k].tolist()} is {names[wanted[k]]} on the page, but {names[there[k]] if there[k] >= 0 else 'nothing'} in the drawing")

    # The transistors.
    on_page = np.concatenate([np.column_stack(g) for g in page.gates])
    in_drawing = np.column_stack([drawn.box, drawn.type, own[drawn.gate]])
    on_page, in_drawing = ({tuple(t) for t in a.tolist()} for a in (on_page, in_drawing))
    assert len(in_drawing) == len(drawn.type), "two transistors in one place"
    for text, some in (("only on the page", on_page - in_drawing), ("only in the drawing", in_drawing - on_page)):
        wrong += [f"transistor {text}: {'np'[t[4]]} at {t[:4]} with gate {names[t[5]]}" for t in sorted(some)]
    placed = sorted([name, kind, *parts["placement"]["cells"][name]] for name, kind, *_ in parts["netlist"]["cells"])
    if sorted(raw["cells"]) != placed:
        wrong.append("the list of gates on the page is not that of the placement")
    count = sum(map(len, shown.values()))
    return wrong, (f"{count} rectangles on the page, {with_net} of them with a net, and {len(on_page)} transistors, "
                   f"compared with {sum(map(len, boxes.values()))} rectangles and {len(in_drawing)} transistors of the drawing")


def other_files(folder, image):
    """What is wrong with the files: the page must simulate the transistors of the drawing that passed the checks."""
    def of(name):
        return fingerprint(os.path.join(folder, name))

    def read(name):
        with open(os.path.join(folder, name)) as f:
            return json.load(f)
    checked, origin, wrong = read(CHECKED_FILE), read("origin.json"), []
    if not checked["ok"] or checked["file"] != of(FILE):
        wrong.append(f"{FILE} is not the drawing that passed layout/chip.py check")
    if origin != {"transistorsFrom": "drawing", "drawing": of(FILE), "image_crc32": image_crc(image)}:
        wrong.append(f"the page says that its transistors come from {origin}")
    return wrong + [f"chip{end} is not extracted{end}" for end in (".tnet", ".tnet.json") if of("chip" + end) != of("extracted" + end)]


def finished_page(html, folder, program):
    """What is wrong with the files inside a finished page."""
    with open(html) as f:
        inside = json.loads(re.search(r"globalThis\.GLASS_FILES = (\{[^}]*\});", f.read())[1])
    wrong = []
    for name in ("chip.json", "chip.bin", "chip.tnet", "origin.json", "netlist.json", "program.json"):
        checked = program if name == "program.json" else os.path.join(folder, name)
        with open(checked, "rb") as f:
            if gzip.decompress(base64.b64decode(inside[name])) != f.read():
                wrong.append(f"{name} in {html} is not {checked}")
    return wrong


def own_numbers(drawn, arrays, places):
    """For each net of the fresh extraction its number in extracted.tnet. Also makes sure that the file belongs to this drawing."""
    with np.load(places) as f:
        assert np.array_equal(f["box"], drawn.box), "extracted.npz belongs to another drawing: run layout/extract.py again"
    for key in ("type", "width", "length"):
        assert np.array_equal(getattr(drawn, key), arrays[key]), f"extracted.tnet belongs to another drawing: {key}"
    own = np.full(len(drawn.cap), NOTHING, np.int64)
    for key in ("gate", "source", "drain"):
        own[getattr(drawn, key)] = arrays[key]
    for key in ("gate", "source", "drain"):
        assert np.array_equal(own[getattr(drawn, key)], arrays[key]), f"extracted.tnet belongs to another drawing: {key}"
    return own


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("program")
    p.add_argument("--build", default=os.path.join(ROOT, "build"))
    p.add_argument("--page", help="the finished page, one HTML file")
    a = p.parse_args()
    wrong, numbers = check(a.build, a.program)
    wrong += other_files(a.build, load(a.build, a.program)["image"])
    wrong += finished_page(a.page, a.build, a.program) if a.page else []
    print("\n".join(wrong[:40]) + f"\n{len(wrong)} things are wrong" if wrong else "The page shows the checked drawing.")
    print(numbers)
    sys.exit(1 if wrong else 0)
