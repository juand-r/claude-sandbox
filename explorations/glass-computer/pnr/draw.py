"""Pictures of the placement and the routing.

    python pnr/draw.py [--build DIR] [--out FILE.png] [--window x0,y0,x1,y1] [--size PIXELS] [--what place|route|both]

placement: every cell in the colour of its unit, macros grey.
routing: m2 blue, m3 red, m4 green, m5 yellow, vias white, supply wires dimmed.
"""
import argparse
import colorsys
import json
import os

from PIL import Image, ImageDraw, ImageFont

from floorplan import BUILD, load

LAYER_COLOR = {"m1": (90, 90, 110), "m2": (70, 130, 255), "m3": (255, 80, 80), "m4": (60, 200, 110), "m5": (240, 200, 60)}


def unit_colors(units):
    """Well separated hues, neighbours in the list far apart on the colour wheel."""
    return {u: tuple(int(255 * v) for v in colorsys.hsv_to_rgb((k * 0.381966) % 1, 0.55 + 0.25 * (k % 2), 0.95))
            for k, u in enumerate(units)}


class Canvas:
    def __init__(self, window, size):
        x0, y0, x1, y1 = self.window = window
        self.scale = size / max(x1 - x0, y1 - y0)
        self.w, self.h = int((x1 - x0) * self.scale) + 1, int((y1 - y0) * self.scale) + 1
        self.image = Image.new("RGB", (self.w, self.h), (14, 16, 22))
        self.draw = ImageDraw.Draw(self.image, "RGBA")

    def rect(self, x0, y0, x1, y1, fill, outline=None):
        wx0, wy0, wx1, wy1 = self.window
        if x1 < wx0 or x0 > wx1 or y1 < wy0 or y0 > wy1:
            return
        s = self.scale
        self.draw.rectangle([(x0 - wx0) * s, (wy1 - y1) * s, max((x1 - wx0) * s - 1, (x0 - wx0) * s),
                             max((wy1 - y0) * s - 1, (wy1 - y1) * s)], fill=fill, outline=outline)

    def text(self, x, y, s, size=12, fill=(255, 255, 255)):
        wx0, wy0, wx1, wy1 = self.window
        self.draw.text(((x - wx0) * self.scale, (wy1 - y) * self.scale), s, fill=fill, font=ImageFont.load_default(size))


def draw_placement(c, netlist, abstract, placement, dim=1.0, labels=True):
    units = [u["id"] for u in netlist["units"]]
    color = {u: tuple(int(v * dim) for v in rgb) for u, rgb in unit_colors(units).items()}
    kind = {m["name"]: m["kind"] for m in netlist["macros"]}
    for name, (x, y, o) in placement["macros"].items():
        m = abstract["macros"][kind[name]]
        c.rect(x, y, x + m["w"], y + m["h"], (48, 52, 64), (120, 124, 140))
        if labels:
            c.text(x + 20, y + m["h"] - 20, name)
    for name, (x, y, w, h) in placement["pads"].items():
        c.rect(x, y, x + w, y + h, (150, 130, 70))
        if labels:
            c.text(x + 10, y + h - 10, name)
    line = abstract["row_h"] * c.scale > 12
    for name, typ, _, unit, bit in netlist["cells"]:
        x, y, o = placement["cells"][name]
        w = abstract["cells"][typ]["w"]
        c.rect(x, y, x + w, y + abstract["row_h"], color[unit], (0, 0, 0) if line else None)
    if labels:
        for u, (x, y, w, h) in placement.get("bands", {}).items():
            c.text(x, y + h + 30, u, 11)


def draw_routes(c, routes, alpha=150):
    for supply in (True, False):
        for name, net in routes["nets"].items():
            if (name in ("vdd", "gnd")) != supply:
                continue
            for layer, x0, y0, x1, y1 in net["rects"]:
                c.rect(x0, y0, x1, y1, (*LAYER_COLOR[layer], alpha // 3 if supply else alpha))
    if 2 * c.scale >= 1:
        for name, net in routes["nets"].items():
            for layer, x, y in net["vias"]:
                c.rect(x - 1, y - 1, x + 1, y + 1, (255, 255, 255, 220))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", default=BUILD)
    ap.add_argument("--out", default=None)
    ap.add_argument("--window", default=None)
    ap.add_argument("--size", type=int, default=1600)
    ap.add_argument("--what", choices=["place", "route", "both"], default="both")
    a = ap.parse_args()
    netlist, abstract = load(a.build)
    with open(os.path.join(a.build, "placement.json")) as f:
        placement = json.load(f)
    window = [int(v) for v in a.window.split(",")] if a.window else [0, 0, *placement["die"]]
    canvas = Canvas(window, a.size)
    draw_placement(canvas, netlist, abstract, placement, 1.0 if a.what == "place" else 0.35, a.what == "place")
    if a.what != "place":
        with open(os.path.join(a.build, "routes.json")) as f:
            draw_routes(canvas, json.load(f))
    out = a.out or os.path.join(a.build, "pnr.png")
    canvas.image.save(out)
    print(out, canvas.image.size)
