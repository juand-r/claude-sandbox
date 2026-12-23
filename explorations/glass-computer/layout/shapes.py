"""Shapes: how every layout generator describes what it draws.

A drawing is a list of tuples (layer, x0, y0, x1, y1, node): rectangles with
integer corners in lambda, and the name of the electrical node each belongs to.
The node is None for n-wells and for the piece of diffusion under a gate, which
belong to no node. Transistors are not listed: they are where poly crosses ndiff
or pdiff.

Draw each source or drain as its own rectangle with its own node name; do not
run one named rectangle under a gate. finger() below does this.

Inside KLayout one database unit is one lambda, so coordinates are the same.
"""
import klayout.db as kdb
import klayout.lay as lay
from PIL import Image, ImageDraw

from rules import (CONT_IN_DIFF, CONT_SIZE, CUTS, DIFFCONT_TO_GATE, GATE_END, GDS, GRID, LABEL_DATATYPE,
                   LAMBDA_UM, LAYERS, WIRE)

CUT_OVER = {below: cut for cut, (belows, _) in CUTS.items() for below in belows}
# From the edge of a gate to the end of a source or drain that has a contact.
CONTACTED = DIFFCONT_TO_GATE + CONT_SIZE + CONT_IN_DIFF


# ---- making shapes ------------------------------------------------------------

def rect(layer, x0, y0, x1, y1, node=None):
    """One rectangle. Refuses anything that is not a proper integer rectangle."""
    assert layer in GDS, f"no such layer: {layer}"
    assert all(type(v) is int for v in (x0, y0, x1, y1)), f"not integers: {layer} {(x0, y0, x1, y1)}"
    assert x0 < x1 and y0 < y1, f"empty or reversed rectangle: {layer} {(x0, y0, x1, y1)}"
    return (layer, x0, y0, x1, y1, node)


def square(layer, x, y, size, node=None):
    """A square of even size centred on (x, y)."""
    h = size // 2
    return rect(layer, x - h, y - h, x + h, y + h, node)


def stack(bottom, top, x, y, node):
    """Everything needed to connect layer `bottom` to layer `top` at (x, y).

    bottom is a diffusion, a tap, poly or a metal; top a metal above it. Each
    layer gets a 4 x 4 pad, each cut is 2 x 2. stack("poly", "m2", ...) goes
    poly, cont, m1, v1, m2.
    """
    out = [square(bottom, x, y, WIRE, node)]
    while bottom != top:
        assert bottom in CUT_OVER, f"cannot go up from {bottom} to {top}"
        cut = CUT_OVER[bottom]
        bottom = CUTS[cut][1]
        out += [square(cut, x, y, CONT_SIZE, node), square(bottom, x, y, WIRE, node)]
    return out


def wire(layer, points, node, width=WIRE):
    """A wire along a path of (x, y) points, with square ends half a width long."""
    h, out = width // 2, []
    for (xa, ya), (xb, yb) in zip(points, points[1:]):
        assert xa == xb or ya == yb, f"wire is not straight: {(xa, ya)} to {(xb, yb)}"
        out.append(rect(layer, min(xa, xb) - h, min(ya, yb) - h, max(xa, xb) + h, max(ya, yb) + h, node))
    return out


def finger(kind, x, y0, y1, gate, left, right, l=2, reach_left=CONTACTED, reach_right=CONTACTED):
    """One transistor with a vertical gate centred on x, from y0 to y1 (so W = y1 - y0).

    kind is "n" or "p"; gate, left, right are node names. reach_* is how far the
    source or drain extends from the edge of the gate; the default leaves room
    for a contact centred l/2 + 3 from x. Contacts are not drawn.
    """
    assert kind in "np" and l % 2 == 0
    diff, h = kind + "diff", l // 2
    return [rect("poly", x - h, y0 - GATE_END, x + h, y1 + GATE_END, gate),
            rect(diff, x - h - reach_left, y0, x - h, y1, left),
            rect(diff, x - h, y0, x + h, y1),                     # the channel: no node
            rect(diff, x + h, y0, x + h + reach_right, y1, right)]


# ---- moving shapes ------------------------------------------------------------

def translate(shapes, dx, dy):
    return [(l, x0 + dx, y0 + dy, x1 + dx, y1 + dy, n) for l, x0, y0, x1, y1, n in shapes]


def mirror(shapes, width):
    """Left and right swapped, inside a cell of the given width."""
    return [(l, width - x1, y0, width - x0, y1, n) for l, x0, y0, x1, y1, n in shapes]


def flip(shapes, height):
    """Top and bottom swapped, inside a cell of the given height."""
    return [(l, x0, height - y1, x1, height - y0, n) for l, x0, y0, x1, y1, n in shapes]


def transpose(shapes):
    """x and y swapped: turns a vertical gate into a horizontal one."""
    return [(l, y0, x0, y1, x1, n) for l, x0, y0, x1, y1, n in shapes]


def rename(shapes, names):
    """Node names replaced: names is a dict (others stay) or a function."""
    new = names if callable(names) else lambda n: names.get(n, n)
    return [(l, x0, y0, x1, y1, None if n is None else new(n)) for l, x0, y0, x1, y1, n in shapes]


def bbox(shapes):
    return (min(s[1] for s in shapes), min(s[2] for s in shapes),
            max(s[3] for s in shapes), max(s[4] for s in shapes))


# ---- KLayout cells and files --------------------------------------------------

def layer_info(layer, label=False):
    n, d = GDS[layer]
    return kdb.LayerInfo(n, d + LABEL_DATATYPE, layer + " names") if label else kdb.LayerInfo(n, d, layer)


def new_layout():
    ly = kdb.Layout()
    ly.dbu = LAMBDA_UM
    for layer in LAYERS:
        ly.layer(layer_info(layer))
        ly.layer(layer_info(layer, label=True))
    return ly


def label(cell, layer, x, y, node):
    """Name the node that `layer` belongs to at (x, y)."""
    cell.shapes(cell.layout().layer(layer_info(layer, label=True))).insert(kdb.Text(node, kdb.Trans(x, y)))


def draw(layout, name, shapes):
    """A new cell holding the shapes. Every shape with a node gets its name as a label.

    draw(layout, "TOP", []) starts an empty cell, to be filled with place() and label().
    """
    assert layout.cell(name) is None, f"cell {name} exists already"
    cell = layout.create_cell(name)
    cell._keep = layout            # KLayout deletes a layout when only its cells are still in use
    index = {layer: layout.layer(layer_info(layer)) for layer in LAYERS}
    for s in shapes:
        layer, x0, y0, x1, y1, node = s
        cell.shapes(index[layer]).insert(kdb.Box(*rect(*s)[1:5]))
        if node is not None:
            label(cell, layer, (x0 + x1) // 2, (y0 + y1) // 2, node)
    return cell


def place(parent, child, x, y, w=0, h=0, mirrored=False, flipped=False, nx=1, ny=1, dx=0, dy=0):
    """Put `child` into `parent` with its lower left corner at (x, y).

    w and h are the size of the child; they matter only when it is mirrored
    (left and right swapped) or flipped (top and bottom swapped). nx, ny, dx, dy
    make an array of nx by ny copies at steps dx and dy.

    Labels inside the child are its own business: check.py reads only the labels
    of the cell it is given. Name nodes of the children in the parent with label().
    """
    assert not (mirrored and not w) and not (flipped and not h), "a turned cell needs its size"
    turn = {(False, False): kdb.Trans.R0, (True, False): kdb.Trans.M90,
            (False, True): kdb.Trans.M0, (True, True): kdb.Trans.R180}[mirrored, flipped]
    trans = kdb.Trans(turn, x + (w if mirrored else 0), y + (h if flipped else 0))
    parent.insert(kdb.CellInstArray(child.cell_index(), trans, kdb.Vector(dx, 0), kdb.Vector(0, dy), nx, ny))


def as_cell(what):
    """A KLayout cell for a cell or for a list of shapes."""
    if isinstance(what, kdb.Cell):
        assert abs(what.layout().dbu - LAMBDA_UM) < 1e-9, "one database unit must be one lambda"
        return what
    return draw(new_layout(), "TOP", what)


def write_gds(what, path):
    as_cell(what).write(str(path))


# ---- pictures -----------------------------------------------------------------

# Fill colour and KLayout fill pattern (0 solid, 1 hollow, others are hatches).
LOOK = {"nwell": (0xd8c8a0, 1), "ndiff": (0x33a02c, 0), "pdiff": (0xc98a1b, 0), "ntap": (0x9fdc8f, 0),
        "ptap": (0xf5cf7a, 0), "poly": (0xd62728, 5), "cont": (0x000000, 0), "m1": (0x1f5fd0, 9),
        "v1": (0x555555, 0), "m2": (0xb04fc8, 4), "v2": (0x777777, 0), "m3": (0x10a0a0, 6),
        "v3": (0x999999, 0), "m4": (0xe07010, 7), "v4": (0xbbbbbb, 0), "m5": (0x707070, 8)}
MARGIN = 34                    # pixels around the drawing for the scale


def render(what, path, box=None, size=1400, layers=LAYERS, names=True):
    """Write a PNG with a scale in lambda along the edges.

    box = (x0, y0, x1, y1) shows only that part; size is the longer side in
    pixels; layers picks what to show; names=False leaves out node names.
    """
    cell = as_cell(what)
    if box is None:
        b = cell.bbox()
        box = (b.left - 4, b.bottom - 4, b.right + 4, b.top + 4)
    x0, y0, x1, y1 = box
    zoom = size / max(x1 - x0, y1 - y0)
    w, h = round((x1 - x0) * zoom), round((y1 - y0) * zoom)

    view = lay.LayoutView()
    view.set_config("background-color", "#ffffff")
    view.set_config("grid-visible", "false")
    view.set_config("text-visible", "true" if names else "false")
    view.set_config("text-color", "#000000")
    view.set_config("text-font", "2")
    copy = cell.layout().dup()             # the view would take the layout for its own, and delete it at the end
    view.show_layout(copy, False)
    view.active_cellview().cell = copy.cell(cell.name)
    view.max_hier()
    view.clear_layers()
    for layer in layers:
        for is_label in (False, True):
            p = lay.LayerProperties()
            p.source_layer, p.source_datatype = GDS[layer][0], GDS[layer][1] + LABEL_DATATYPE * is_label
            p.fill_color = p.frame_color = LOOK[layer][0]
            p.dither_pattern = LOOK[layer][1]
            view.insert_layer(view.end_layers(), p)
    view.zoom_box(kdb.DBox(x0 * LAMBDA_UM, y0 * LAMBDA_UM, x1 * LAMBDA_UM, y1 * LAMBDA_UM))
    view.save_image(str(path), w, h)

    inner = Image.open(path).convert("RGB")
    out = Image.new("RGB", (w + 2 * MARGIN, h + 2 * MARGIN), "white")
    out.paste(inner, (MARGIN, MARGIN))
    pen = ImageDraw.Draw(out)
    step = next(s for k in range(20) for s in (GRID << k,) if s * zoom >= 36)      # room for a number
    for v in range(-(-x0 // step) * step, x1 + 1, step):
        px = MARGIN + (v - x0) * zoom
        pen.line([(px, MARGIN - 6), (px, MARGIN)], fill="black")
        pen.text((px, MARGIN - 18), str(v), fill="black", anchor="ma")
    for v in range(-(-y0 // step) * step, y1 + 1, step):
        py = MARGIN + (y1 - v) * zoom
        pen.line([(MARGIN - 6, py), (MARGIN, py)], fill="black")
        pen.text((MARGIN - 8, py), str(v), fill="black", anchor="rm")
    out.save(path)
