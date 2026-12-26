"""Buses and trolleybuses of Budapest: one parametric body with the noses, tails, window lines and roofs of the families.

    python vehicles/road_bus.py                    all types          (from pipeline/)
    python vehicles/road_bus.py citaro c2g         some of them
    python vehicles/road_bus.py citaro_a preview <folder>   quick picture without a browser
    python vehicles/road_bus.py info               writes only the "info" of the models anew

Lengths, widths, heights and axles come from transit.pkl["types"] (docs/sources/transit.md); the shapes were taken from the photographs in RAW/ref/vehicles.
Frame: x across, front of the body at y = 0 looking to -y, z = 0 the road. The door side is x < 0, the driver sits at x > 0.
"""
import json
import math
import pickle
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
from kit import export  # noqa: E402
from kit import kit as kitkit  # noqa: E402
from kit.kit import preview  # noqa: E402
from vehicles import road_parts as parts  # noqa: E402
from vehicles.road_noses import NOSES, line, plate  # noqa: E402
from vehicles.road_pack import squeeze  # noqa: E402
from vehicles.road_shell import Shell, both, disc, sym  # noqa: E402

DOOR, LEFT = -1, 1                                                 # sides of the body
FLOOR = 0.37                                                       # low floor above the road
WIRE = 5.6                                                         # trolley wires above the road, docs/sources/transit.md

BLUE, RED, WHITE = "#2271b3", "#9b2321", "#e9e8e2"


class Family:
    """What a make of bus looks like. Heights in metres above the road."""
    def __init__(self, nose, waist=0.98, top=2.98, eave=2.74, band=2.74, glass_top=2.55, z0=0.3, tumble=0.05, wheel=0.478, sashes=True, **more):
        self.nose, self.waist, self.top, self.eave, self.band, self.glass_top, self.z0, self.tumble, self.wheel, self.sashes = nose, waist, top, eave, band, glass_top, z0, tumble, wheel, sashes
        self.pods, self.tail, self.mirror, self.paint, self.more = more.pop("pods", ()), more.pop("tail", "plain"), more.pop("mirror", "arm"), more.pop("paint", {}), more
        self.__dict__.update(more)


def side_layout(doors, y0, y1, pitch=1.5):
    """Panes of a side between y0 and y1 that leave out the doors: [(from, to), ...] of about `pitch` metres."""
    free, at = [], y0
    for c, w in sorted(doors):
        free.append((at, c - w / 2 - 0.05)); at = c + w / 2 + 0.05
    free.append((at, y1))
    out = []
    for a, b in free:
        if b - a < 0.35:
            continue
        n = max(1, round((b - a) / pitch))
        out += [(a + (b - a) * i / n, a + (b - a) * (i + 1) / n) for i in range(n)]
    return out


def skin(k, t, body):
    """The painted skin of one body at level 0 or 1. t: Family; body: dict(length, wheels, doors, first, last). Returns the shell and the displays."""
    L, W, lod = body["length"], body["width"], k.lod
    first, last = body["first"], body["last"]
    nose = NOSES[t.nose]
    w0, w1 = W / 2, W / 2 - t.tumble
    profile = [(t.z0, w0 - 0.012), (t.z0 + 0.14, w0), (t.waist, w0), (t.eave, w1), (t.top, w1)]
    front = nose.front if first else [(0, 0.0), (9, 0.0)]
    rear = [(t.z0, 0.06), (t.z0 + 0.3, 0.0), (t.waist + 0.2, 0.0), (t.top, 0.10)] if last else [(0, 0.0), (9, 0.0)]
    if lod:                                                          # each bend cuts the whole drawing: keep only those that one sees from 200 m
        profile = [(t.z0, w0), *profile[2:]]
        front = [front[0], front[2], front[-1]] if first else front
        rear = rear[1:] if last else rear
    corner = nose.corner if first else (0.05, 0.05)
    sh = Shell(W, L, profile, front, rear, z0=t.z0, eave=t.eave, top=t.top, rf=corner[0], rf_deep=corner[1], bulge=nose.bulge if first else 0.0,
               rr=0.2 if last else 0.05, rbulge=0.04 if last else 0.0, detail=lod, inset=nose.inset)
    sh.number = t.number
    see = "glass" if lod == 0 else "glassfar"
    sh.paint("paint", sh.all())
    if t.paint.get("upper"):
        sh.paint("upper", sh.band(t.waist + 0.08, t.top))
    if t.paint.get("roof") and t.nose != "ik280":
        sh.paint("roof", sh.band(t.eave, t.top))
    y0, y1 = (sh.y_front if first else 0.05), (sh.y_back if last else L - 0.05)
    # windows: one dark band, in it the panes
    band_from = nose.side if first else body.get("bellows", 0.0) + 0.06
    band_to = L - (0.3 if last else body.get("bellows", 0.0) + 0.08)
    for side in (DOOR, LEFT):
        sh.paint("black", sh.side(side, band_from, band_to, t.waist, t.band))
        if first:
            nose.quarter(sh, t, side, see, lod)
        doors = body["doors"] if side == DOOR else []
        start = band_from + (nose.driver if side == LEFT else 0.05) if first else band_from + 0.05
        stop = band_to - (t.engine if side == LEFT and last else 0.35 if last else 0.05)
        panes = side_layout(doors, start, stop, 1.5 if lod == 0 else 99)
        for i, (a, b) in enumerate(panes):
            sh.paint(see, sh.side(side, a + 0.035, b - 0.035, t.waist + 0.06, t.glass_top))
            if lod == 0 and t.sashes and i % 2 == 0 and b - a > 0.9:                                                         # pane that can be tilted
                sh.paint("black", sh.side(side, a + 0.035, b - 0.035, t.glass_top - 0.42, t.glass_top - 0.385))
        if side == LEFT and last:                        # air for the engine
            sh.paint("rubber", sh.side(side, stop + 0.1, band_to - 0.12, t.waist + 0.15, t.glass_top - 0.05))
            if lod == 0:
                for z in np.arange(t.waist + 0.22, t.glass_top - 0.12, 0.11):
                    sh.paint("grey", sh.side(side, stop + 0.14, band_to - 0.16, z, z + 0.028))
        for c, w in doors:
            a, b = c - w / 2, c + w / 2
            sh.paint("doorframe", sh.side(side, a, b, t.z0 + 0.02, t.glass_top + 0.1))
            leaves = [(a, c), (c, b)] if w > 0.8 and lod == 0 else [(a, b)]
            for p, q in leaves:
                sh.paint(see, sh.side(side, p + 0.055, q - 0.055, t.z0 + 0.22, t.glass_top - 0.02))
            if lod == 0:
                sh.paint("yellow", sh.side(side, a + 0.03, b - 0.03, t.z0 + 0.02, t.z0 + 0.05))
        if lod == 0:                                                 # joints of the panels under the windows
            sh.paint("seam", sh.side(side, y0, y1, t.waist - 0.36, t.waist - 0.351))
            edges = [c + w / 2 * u for c, w in doors for u in (-1, 1)]
            for y in np.arange(band_from + 0.9, y1 - 0.4, 1.47):
                if all(abs(y - wy) > 0.8 for wy in body["wheels"]) and all(not (c - w / 2 - 0.1 < y < c + w / 2 + 0.1) for c, w in doors) and all(abs(y - e) > 0.2 for e in edges):
                    sh.paint("seam", sh.side(side, y, y + 0.009, t.z0, t.waist - 0.355))
            if first:                                                # name of the city between the windows and the roof
                h = 0.65 * (t.band - t.glass_top)
                sh.paint("white", parts.number("BUDAPEST", side * float(sh.S(4.3)), t.glass_top + 0.27 * h, h=h, widest=0.9))
            for wy in body["wheels"]:                                # orange reflectors and lamps along the side
                sh.paint("amber", sh.side(side, wy + 0.72, wy + 0.82, 0.72, 0.755))
    displays = []
    if first:
        displays.append(nose.draw(sh, t, see, lod))
        y, z = body["doors"][0][0] + 1.55, t.glass_top - 0.30        # line number behind the first door
        sh.paint("display", sh.side(DOOR, y - 0.42, y + 0.42, z, z + 0.26))
        displays.append(("side", DOOR * float(sh.S(y)), z + 0.13, 0.80, 0.24))
    if last:
        displays.append(draw_tail(sh, t, see, lod))
    # wheel arches
    for wy in body["wheels"]:
        for side in (DOOR, LEFT):
            c = side * float(sh.S(wy))
            if t.more.get("arch"):
                t.arch(sh, t, side, wy, c)
            if lod == 0:
                sh.paint("rubber", disc(c, t.wheel, t.wheel + 0.105, 22))
            sh.hole(disc(c, t.wheel, t.wheel + 0.075, 22 if lod == 0 else 8))
    for side in (DOOR, LEFT):                                        # the skin ends where the bellows begin
        if not first:
            sh.hole(sh.side(side, -3.0, body["bellows"], 0.0, 9.0))
        if not last:
            sh.hole(sh.side(side, L - body["bellows"], L + 3.0, 0.0, 9.0))
    sh.build(k)
    return sh, displays


def slot(x0, x1, z0, z1):
    """Rectangle from its two edges, in any order, and its lower and upper edge."""
    return box(min(x0, x1), z0, max(x0, x1), z1)


def draw_tail(sh, t, see, lod):
    """The back: window, display, lamps, grille over the engine, plate."""
    kind = t.tail
    wide = sh.W / 2 - 0.12
    zw = t.waist + (0.42 if kind != "old" else 0.12)
    sh.paint("black", sh.back(box(-wide - 0.05, zw - 0.08, wide + 0.05, t.band)))
    sh.paint("glassfar", sh.back(box(-wide + 0.08, zw, wide - 0.08, t.glass_top - 0.05)))
    sh.paint("display", sh.back(box(-0.27, t.glass_top - 0.32, 0.27, t.glass_top - 0.08)))
    if kind == "old":
        for s in (-1, 1):
            sh.paint("tail", sh.back(slot(s * (wide - 0.02), s * (wide - 0.16), 0.72, 0.98)))
            sh.paint("amber", sh.back(slot(s * (wide - 0.02), s * (wide - 0.16), 1.0, 1.1)))
        sh.paint("rubber", sh.back(box(-0.75, 0.55, 0.75, 0.95)))
    else:
        round_ = kind == "round"
        for s in (-1, 1):
            x = s * (wide + 0.0)
            if round_:
                for i, m in enumerate(("tail", "tail", "amber", "lamphouse")):
                    sh.paint(m, sh.back(disc(x - s * 0.02, 0.86 + 0.17 * i, 0.068, 10 if lod == 0 else 5)))
            else:
                sh.paint("rubber", sh.back(slot(x + s * 0.02, x - s * 0.12, 0.76, 1.42)))
                sh.paint("tail", sh.back(slot(x + s * 0.005, x - s * 0.10, 0.78, 1.08)))
                sh.paint("amber", sh.back(slot(x + s * 0.005, x - s * 0.10, 1.10, 1.22)))
                sh.paint("tail", sh.back(slot(x + s * 0.005, x - s * 0.10, 1.24, 1.40)))
        sh.paint("rubber", sh.back(box(-0.82, 0.92, 0.82, 1.30)))
        if lod == 0:
            for z in np.arange(0.965, 1.28, 0.075):
                sh.paint("grey", sh.back(box(-0.78, z, 0.78, z + 0.02)))
    if lod == 0:
        lid = min(1.0, wide - 0.17)                                  # lid of the engine, bumper, third brake lamp, red reflectors
        for q in ([(-lid, 0.70), (-lid, zw - 0.11), (lid, zw - 0.11), (lid, 0.70), (-lid, 0.70)], [(-sh.W, 0.5), (sh.W, 0.5)]):
            sh.paint("seam", sh.back(line(q)))
        for x in (-0.62, 0.62):
            sh.paint("rubber", sh.back(box(x - 0.05, 0.725, x + 0.05, 0.755)))
        sh.paint("reflex", sh.back(box(-0.24, t.band + 0.045, 0.24, t.band + 0.075)))
        for x in (-wide + 0.06, wide - 0.06):
            sh.paint("reflex", sh.back(box(x - 0.055, 0.42, x + 0.055, 0.46)))
        if t.trolley:
            sh.paint("white", sh.back(parts.number(sh.number, 0, 0.555, h=0.11, back=True)))
        else:
            plate(sh, 0.555, back=True)
    return ("rear", None, t.glass_top - 0.20, 0.52, 0.22)


def corners(sh, d):
    """The corners of a display as the engine wants them, seen from outside: bottom left, bottom right, top right, top left. The front is bowed, so the flat rectangle is moved out until it
    lies 12 mm before the middle of the glass, and it is narrower than the glass."""
    what, s, z, w, h = d
    w = w * 0.82 if what == "front" else w
    rows = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    if what == "rear":
        p = [sh.point(np.array([sh.T]), np.array([z + v * h / 2]))[0] + [-u * w / 2, 0, 0] for u, v in rows]
    else:
        p = [sh.point(np.array([s + u * w / 2]), np.array([z + v * h / 2]))[0] for u, v in rows]
    out = np.cross(p[1] - p[0], p[3] - p[0])
    out /= np.linalg.norm(out)
    mid = sh.point(np.array([sh.T if what == "rear" else s]), np.array([z]))[0]
    return [[round(float(c), 3) for c in q + out * (0.012 + max(0.0, float((mid - np.mean(p, 0)) @ out)))] for q in p]


def lamp_places(sh, mat, tail=False):
    """Middle of the lamps on both sides: [[x, y, z], [x, y, z]]."""
    half = box(sh.s_back, -9, sh.T, 9) if tail else box(0, -9, sh.s_side + 1.0, 9)
    c = unary_union([p for m, p in sh.layers if m == mat]).intersection(half).centroid
    x, y, z = [round(float(v), 3) for v in sh.point(np.array([c.x]), np.array([c.y]))[0]]
    return [[-x, y, z], [x, y, z]]


def about(t, body, sh, displays):
    """What docs/VEHICLES.md promises about a body besides its shape."""
    L, W, r = body["length"], body["width"], t.wheel
    b0, b1 = (0 if body["first"] else body["bellows"]) + 0.3, L - (0 if body["last"] else body["bellows"]) - 0.3
    x = round(W / 2 - 0.21, 3)
    lights = {}
    if body["first"]:
        lights["head"] = lamp_places(sh, "lamp")
    if body["last"]:
        lights["tail"] = lamp_places(sh, "tail", tail=True)
    axles = [dict(at=[round(s * (W / 2 - 0.035), 3), wy, r], r=r, w=0.3, steer=body["first"] and j == 0, model="bus_wheel_front" if body["first"] and j == 0 else "bus_wheel_rear", scale=round(r / 0.478, 4))
             for j, wy in enumerate(body["wheels"]) for s in (-1, 1)]
    return dict(edges=[[[s * x, round(b0, 3), t.top], [s * x, round(b1, 3), t.top], "ledge"] for s in (-1, 1)],
                display=[corners(sh, d) for d in displays], shows=[{"front": "both", "side": "side", "rear": "line"}[d[0]] for d in displays],
                lights=lights, doors=[[round(y, 3), w] for y, w in body["doors"]], door_side=DOOR, wheels=axles)


def inside(k, t, sh, body):
    """Lining, floor, seats, handrails, passengers, driver; only at level 0."""
    L, first, last, half = body["length"], body["first"], body["last"], body["width"] / 2
    ceiling = t.glass_top + 0.06
    clear = [a for m, a in sh.regions() if m in ("glass", "glass_front")]
    from shapely.ops import unary_union
    room = sh.all(FLOOR, ceiling + 0.02).difference(unary_union(clear).buffer(0.0))
    if last:                                                         # the back wall over the engine
        room = room.intersection(box(-sh.S(L - 0.1), 0, sh.S(L - 0.1), 9))
    k.collide = False
    S = np.unique(np.concatenate([[-sh.T, -sh.s_back, -sh.s_side, -sh.s_corner, 0, sh.s_corner, sh.s_side, sh.s_back, sh.T], -np.interp([.5], [0, 1], [sh.s_corner, sh.s_side]), np.interp([.5], [0, 1], [sh.s_corner, sh.s_side])]))
    with k.use("lining"):
        sh.lift(k, room, inside=0.05, cuts=(S, np.array([FLOOR, t.waist, ceiling + 0.02])))
    ring = sh.ring(FLOOR, 0.04)
    b0, b1 = body.get("bellows", 0) if not first else 0.0, L - (body.get("bellows", 0) if not last else 0.0)
    with k.use("floor"):
        k.flat(Polygon(ring).buffer(0), FLOOR)
    with k.use("ceiling"):
        k.flat(Polygon(sh.ring(t.eave - 0.05, 0.05)).buffer(0), ceiling, up=False)
    ends = ([] if first else [(b0 + 0.02, 1)]) + ([] if last else [(b1 - 0.02, -1)])
    for y, d in ends:                                                # wall at the bellows
        with k.use("lining"):
            q = [(-half + 0.08, y, FLOOR), (half - 0.08, y, FLOOR), (half - 0.08, y, ceiling), (-half + 0.08, y, ceiling)]
            k.face(q if d < 0 else q[::-1])
    if last:
        with k.use("lining"):
            k.box(2 * half - 0.25, 0.9, 1.0, 0, L - 0.62, FLOOR)
    with k.use("strip"):
        for x in (-0.62, 0.62):
            a, b = (2.4 if first else b0 + 0.3), (b1 - 0.3 if not last else L - 0.6)
            k.box(0.12, b - a, 0.015, x, (a + b) / 2, ceiling - 0.02, bottom=True, top=False)
    for y in np.arange((3.7 if first else b0 + 0.8), b1 - 0.4, 2.1):                                                        # the driver sits in the dark
        k.lamp(0, float(y), ceiling - 0.25, 34.0)
    rng = np.random.default_rng(body["seed"])
    cloths, legs = ("cloth1", "cloth2", "cloth3"), ("cloth1", "cloth3")
    doors = body["doors"]
    # seats: rows of pairs, where neither door nor driver is
    seats = []
    for side in (DOOR, LEFT):
        y = (2.35 if side == LEFT else body["wheels"][0] + 0.1 if first else b0 + 0.75) if first else b0 + 0.75
        while y < b1 - (1.0 if last else 0.4):
            if side == LEFT or all(abs(y - c) > w / 2 + 0.36 for c, w in doors):
                up = 0.28 if any(abs(y - wy) < 0.75 for wy in body["wheels"]) or last and y > L - 3.1 else 0.0
                if not (side == LEFT and any(abs(y - c) < w / 2 for c, w in doors[1:2])):                                   # room for prams opposite the middle door
                    parts.seat(k, side * (half - 0.53), y, FLOOR + up, back=bool(rng.random() < 0.2))
                    seats.append((side, y, up))
                    if up:
                        with k.use("floor"):
                            k.box(0.88, 0.8, up, side * (half - 0.53), y, FLOOR)
            y += 0.76
    for side, y, up in seats:
        for x in (half - 0.74, half - 0.31):
            if rng.random() < 0.24:
                parts.person(k, side * x, y - 0.02, FLOOR + up, yaw=float(rng.uniform(-25, 25)), sits=True, cloth=cloths[rng.integers(3)], legs=legs[rng.integers(2)], h=float(rng.uniform(1.55, 1.8)))
    # handrails: posts at the doors and along the aisle
    top = ceiling - 0.02
    for c, w in doors[1:] if first else doors:
        for y in (c - w / 2 - 0.12, c + w / 2 + 0.12):
            if y < b1 - 0.2:
                parts.rail(k, [(-half + 0.28, y, FLOOR), (-half + 0.28, y, top)])
    for i, y in enumerate(np.arange((2.0 if first else b0 + 0.5), b1 - 0.9, 1.52)):
        x = 0.33 if i % 2 else -0.33
        parts.rail(k, [(x, float(y), FLOOR), (x, float(y), top)])
        if rng.random() < 0.55:
            s = 1 if x > 0 else -1
            parts.person(k, x - s * 0.3, float(y) + 0.15, FLOOR, yaw=float(rng.choice([90, -90, 20, 200])), cloth=cloths[rng.integers(3)], legs=legs[rng.integers(2)], h=float(rng.uniform(1.6, 1.85)))
    for x in (-0.33, 0.33):
        parts.rail(k, [(x, (1.9 if first else b0 + 0.2), top - 0.17), (x, b1 - (1.0 if last else 0.2), top - 0.17)])
    if first:
        cab(k, t, sh)


def cab(k, t, sh):
    """Dashboard, wheel, driver and the wall behind him."""
    y = NOSES[t.nose].dash
    with k.use("rubber"):
        parts.slab(k, [(y - 0.36, FLOOR), (y + 0.12, FLOOR), (y + 0.12, 0.98), (y - 0.1, 1.06), (y - 0.36, 0.98)], -1.12, 1.12)
        parts.slab(k, [(y + 0.66, 0.6), (y + 1.1, 0.6), (y + 1.2, 1.62), (y + 1.1, 1.62), (y + 1.02, 0.85), (y + 0.66, 0.85)], 0.42, 0.88)
        a = np.linspace(0, 2 * math.pi, 13)
        with k.at(0.65, y + 0.3, 1.09, pitch=22):
            k.tube([(0.23 * math.cos(b), 0.23 * math.sin(b), 0) for b in a], 0.018, 4, caps=False)
        k.box(0.03, 1.0, 1.2, 0.18, y + 0.75, FLOOR)
    with k.use("lining"):
        k.box(0.95, 0.04, ceil(t) - FLOOR, 0.72, y + 1.42, FLOOR)
    parts.person(k, 0.65, y + 0.86, 0.45, sits=True, cloth="cloth1", h=1.72, arm=(0.12, -0.5, 0.42))
    parts.rail(k, [(-0.95, y + 0.5, 0.95), (-0.35, y + 0.5, 0.95), (-0.35, y + 0.5, FLOOR)])


def ceil(t):
    return t.glass_top + 0.06


def roof_things(k, t, body):
    """Covers on the roof: air conditioning, batteries, gas bottles; the poles of a trolleybus."""
    for p in body["pods"]:
        if p[0] == "pod":
            u = min(1.0, max(0.0, (body["width"] / 2 - t.tumble - p[2]) / NOSES[t.nose].inset))                              # a wide cover starts lower, on the round edge of the roof
            z = t.eave + (t.top - t.eave) * math.sqrt(1 - (1 - u) ** 2) - 0.05
            parts.pod(k, p[1], -p[2], p[2], p[3], p[4], z, t.top + p[5] - z, **p[6])
        elif p[0] == "hatch":
            with k.use("grey"):
                k.box(0.72, 0.72, 0.05, 0, p[1], t.top - 0.01)
        elif p[0] == "poles":
            poles(k, t, p[1], p[2])


def poles(k, t, y, z):
    """Two poles that rise backwards to the wires, 0.6 m apart."""
    long = 6.0                                                      # metres behind the foot at which the shoes run on the wire
    with k.nocollide():
        with k.use("rubber"):
            k.box(1.0, 0.7, 0.12, 0, y, z)
            for x in (-0.3, 0.3):
                k.box(0.13, 0.6, 0.16, x, y + 0.12, z + 0.1)
        for x in (-0.3, 0.3):
            a, b = np.array([x, y, z + 0.28]), np.array([x, y + long, WIRE - 0.09])
            with k.use("pole" if t.more.get("yellow_poles") else "grey"):
                k.tube([a, a + (b - a) * 0.5, b], [0.042, 0.032, 0.02] if k.lod == 0 else 0.05, 6 if k.lod == 0 else 3)
            with k.use("rubber"):
                k.box(0.05, 0.16, 0.09, x, y + long, WIRE - 0.1, bottom=True)
                if k.lod == 0:                                       # springs, rope of the catcher
                    k.tube([(x, y - 0.25, z + 0.3), a + (b - a) * 0.12], 0.03, 5)


def build_body(name, t, body):
    def build(k):
        p = t.paint
        parts.materials(k, p.get("body", BLUE), p.get("upper"), p.get("roof"), door=p.get("door", "#101214"), seat=p.get("seat", "#33406e"), pole=p.get("pole", "#e0a800"),
                        plate="#e2b526" if t.yellow_plate else "#e9e9e4")
        k.collide = True
        L, W = body["length"], body["width"]
        if k.lod == 2:
            far_body(k, t, body)
            return
        sh, displays = skin(k, t, body)
        if k.lod == 0:
            body["info"].update(about(t, body, sh, displays))
        between = box(-9, -9 if body["first"] else body["bellows"], 9, L + 9 if body["last"] else L - body["bellows"])      # roof and floor end there too
        with k.use("roof" if p.get("roof") else "paint"):
            k.flat(Polygon(sh.ring(t.top)).buffer(0).intersection(between), t.top)
        with k.use("under"):
            k.flat(Polygon(sh.ring(t.z0)).buffer(0).intersection(between), t.z0 + 0.01, up=False)
        for i, wy in enumerate(body["wheels"]):
            rear = not (body["first"] and i == 0)
            for s in (-1, 1):
                x = s * (W / 2 - 0.035)
                parts.arch(k, s * (W / 2 - 0.01), wy, t.wheel, 0.62 if rear else 0.42, t.wheel + 0.075, t.z0)
                parts.wheel(k, x, wy, t.wheel, 0.3, rear)
        roof_things(k, t, body)
        if not body["first"]:
            parts.bellows(k, 0.0, body["bellows"] + 0.08, W / 2 - 0.07, 0.42, t.top - 0.05, 5, pivot=0.0)
        if not body["last"]:
            parts.bellows(k, L - body["bellows"] - 0.08, L, W / 2 - 0.07, 0.42, t.top - 0.05, 5)
        if body["first"]:
            NOSES[t.nose].extras(k, sh, t)
        if k.lod == 0:
            inside(k, t, sh, body)
    return build


def far_body(k, t, body):
    """Level 2: the body with its band of windows, at most 150 triangles."""
    L, W = body["length"], body["width"]
    b0, b1 = (0 if body["first"] else body["bellows"]), L - (0 if body["last"] else body["bellows"])
    x, w = W / 2, W / 2 - 0.06
    rows = [(t.z0, x), (t.waist, x), (t.glass_top + 0.1, w), (t.top, w - 0.15)]
    mats = ["paint", "glassfar", "upper" if t.paint.get("upper") else "roof" if t.paint.get("roof") else "paint"]
    for (z0, w0), (z1, w1), m in zip(rows[:-1], rows[1:], mats):
        d0, d1 = (0.0, 0.06) if m == "glassfar" else (0.06, 0.2) if m != "paint" or z0 > 2 else (0.0, 0.0)
        a = [(-w0, b0 + d0), (w0, b0 + d0), (w0, b1 - d0), (-w0, b1 - d0)]
        b = [(-w1, b0 + d1), (w1, b0 + d1), (w1, b1 - d1), (-w1, b1 - d1)]
        with k.use(m):
            for i in range(4):
                j = (i + 1) % 4
                k.face([(*a[i], z0), (*a[j], z0), (*b[j], z1), (*b[i], z1)])
    with k.use("roof" if t.paint.get("roof") else "paint"):
        k.face([(-w + 0.15, b0 + 0.2, t.top), (w - 0.15, b0 + 0.2, t.top), (w - 0.15, b1 - 0.2, t.top), (-w + 0.15, b1 - 0.2, t.top)])
    with k.use("doorframe"):
        for c, dw in body["doors"]:
            k.face([(-x - 0.012, c + dw / 2, t.z0 + 0.03), (-x - 0.012, c - dw / 2, t.z0 + 0.03), (-x - 0.012, c - dw / 2, t.waist), (-x - 0.012, c + dw / 2, t.waist)])
    with k.use("tyre"):
        for wy in body["wheels"]:
            for s in (-1, 1):
                q = [(s * (x + 0.012), wy + t.wheel * math.cos(a), t.wheel + t.wheel * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)]
                k.face(q if s > 0 else q[::-1])
    for m, s in ((("lamp", 1), ("lamp", -1)) if body["first"] else ()):
        with k.use(m):
            k.face([(s * 1.0 - 0.17, -0.012, 0.52), (s * 1.0 + 0.17, -0.012, 0.52), (s * 1.0 + 0.17, -0.012, 0.72), (s * 1.0 - 0.17, -0.012, 0.72)])
    if body["last"]:
        with k.use("tail"):
            for s in (-1, 1):
                k.face([(s * 1.08 + 0.09, L + 0.012, 0.75), (s * 1.08 - 0.09, L + 0.012, 0.75), (s * 1.08 - 0.09, L + 0.012, 1.3), (s * 1.08 + 0.09, L + 0.012, 1.3)])
    roof_things(k, t, body)
    for y0, y1 in ([] if body["first"] else [(0, body["bellows"])]) + ([] if body["last"] else [(L - body["bellows"], L)]):
        parts.bellows(k, y0, y1, W / 2 - 0.07, 0.42, t.top - 0.05, 1)


# ---- the types ----
def swoosh(sh, t, side, wy, c):
    """The new MAN: the paint of the skirt climbs round the wheel into the dark band."""
    sh.paint("paint", disc(c, t.wheel, t.wheel + 0.24, 24 if sh.detail == 0 else 10))


P = lambda y0, y1, half=0.85, h=0.2, mat="paint", **kw: ("pod", mat, half, y0, y1, h, kw)

FAMILIES = {
    "citaro": Family("citaro", waist=0.98, mirror="hang", tail="old"),
    "c2": Family("c2", waist=1.0, tail="new"),
    "conecto": Family("conecto", waist=1.0, tail="new"),
    "man": Family("man", waist=1.0, tail="round"),
    "man_new": Family("man_new", waist=0.86, tail="new", arch=swoosh),
    "volvo": Family("volvo", waist=0.98, band=2.44, glass_top=2.38, eave=2.76, tail="old"),
    "volvo7900": Family("c2", waist=1.0, tail="round"),
    "vanhool": Family("vanhool", waist=1.0, band=2.62, glass_top=2.48, eave=2.72, tail="round"),
    "modulo": Family("modulo", waist=0.98, tail="round"),
    "byd": Family("byd", waist=0.98, band=2.74, glass_top=2.50, eave=2.98, top=3.24, tail="new", sashes=False),
    "medio": Family("medio", waist=1.05, band=2.46, glass_top=2.38, eave=2.62, top=2.84, tail="round", wheel=0.40),
    "atak": Family("atak", waist=1.02, band=2.48, glass_top=2.40, eave=2.62, top=2.82, tail="round", wheel=0.385),
    "solaris": Family("solaris", waist=1.0, tail="round", paint=dict(body=RED, seat="#5a2a34")),
    "solaris4": Family("solaris4", waist=1.0, tail="new", paint=dict(body=RED, seat="#5a2a34")),
    "ik280": Family("ik280", waist=1.22, band=2.54, glass_top=2.48, eave=2.80, top=3.04, tail="old", z0=0.36, wheel=0.50,
                    paint=dict(body="#b82a22", roof=WHITE, door="#a9adb1", seat="#5b2f28", pole="#b9bcbf")),
    "ik412": Family("ik412", waist=1.0, band=2.44, glass_top=2.38, eave=2.74, tail="old", paint=dict(body="#a82421", upper=WHITE, roof=WHITE, seat="#33406e"), yellow_poles=True),
}
# number plates in the style of each year, invented; trolleybuses have a number instead.  Yellow plates: as in the photographs
NUMBERS = {"citaro": "NCZ-318", "c2": "MHU-742", "conecto": "PKD-207", "man": "LSF-415", "man_new": "AE KL-283", "volvo": "FKU-926", "volvo7900": "PEX-574", "vanhool": "KGX-138", "modulo": "MPV-561", "byd": "AI BD-196",
           "medio": "RNA-342", "atak": "SKC-815", "solaris": "8017", "solaris4": "9123", "ik280": "274", "ik412": "714"}
for name, f in FAMILIES.items():
    f.number, f.yellow_plate, f.trolley = NUMBERS[name], name == "volvo", NUMBERS[name].isdigit()
    f.engine = 1.35 if f.nose not in ("solaris", "solaris4", "ik412", "ik280", "byd") else 0.45

FAIR = dict(inset=0.16, front=0.55, back=0.35, r=0.22)               # high side covers of the Trollino
# type -> family, pods of the first body, pods of the second; doors behind the first one: y of their middle in each body
TYPES = {
    "citaro": ("citaro", [P(2.7, 6.1, 0.85, 0.2, front=0.5), P(10.3, 11.4, 0.75, 0.1)], [], [5.62, 9.96], []),
    "citaro_g": ("citaro", [P(2.7, 6.1, 0.85, 0.2, front=0.5)], [P(2.4, 4.4, 0.8, 0.18), P(5.9, 6.9, 0.7, 0.1)], [5.6], [2.0, 5.55]),
    "c2": ("c2", [P(2.6, 5.4, 0.9, 0.22, front=0.5), P(9.9, 11.5, 0.8, 0.16)], [], [5.75, 10.1], []),
    "c2g": ("c2", [P(2.6, 5.4, 0.9, 0.22, front=0.5)], [P(2.0, 4.0, 0.8, 0.2), P(5.6, 6.9, 0.8, 0.16)], [5.75], [2.05, 5.6]),
    "c2k": ("c2", [P(2.6, 5.4, 0.9, 0.22, front=0.5), P(8.4, 10.0, 0.8, 0.16)], [], [5.05], []),
    "conecto": ("conecto", [P(2.5, 5.6, 0.88, 0.2, front=0.45), P(10.3, 11.6, 0.95, 0.15)], [], [5.75, 10.05], []),
    "conecto_g": ("conecto", [P(2.5, 5.6, 0.88, 0.2, front=0.45)], [P(1.8, 3.9, 0.8, 0.18), P(5.7, 6.9, 0.95, 0.15)], [5.75], [2.0, 5.55]),
    "man12": ("man", [P(3.4, 7.0, 0.9, 0.2, front=0.6, back=0.5)], [], [5.75, 10.15], []),
    "man18": ("man_new", [P(2.0, 5.2, 0.95, 0.22, front=0.7)], [P(1.8, 4.2, 0.9, 0.2), P(5.8, 7.4, 0.9, 0.16)], [5.4], [2.35, 6.35]),
    "volvo12": ("volvo", [P(2.4, 5.4, 0.9, 0.24, "grey"), P(6.2, 8.6, 0.8, 0.16, "roof")], [], [5.7, 10.0], []),
    "volvo18": ("volvo", [P(2.2, 5.4, 0.9, 0.24), P(6.2, 8.2, 0.75, 0.14, "grey")], [P(1.9, 4.1, 0.8, 0.22), P(4.9, 7.0, 0.8, 0.2)], [5.3], [2.4, 6.2]),
    "volvo7900a": ("volvo7900", [P(2.2, 7.6, 1.05, 0.26, front=0.7)], [P(1.9, 5.6, 0.95, 0.24)], [5.3], [2.4, 6.2]),
    "vanhool": ("vanhool", [P(0.75, 7.4, 1.08, 0.42, "ceiling", inset=0.24, front=0.95, back=0.6), P(9.6, 11.2, 0.8, 0.14)], [], [5.6, 9.95], []),
    "vanhool_g": ("vanhool", [P(0.62, 5.3, 1.08, 0.36, inset=0.24, front=0.9, back=0.7)], [P(3.2, 5.0, 0.8, 0.16)], [5.45], [2.3, 6.05]),
    "modulo12": ("modulo", [P(3.3, 7.9, 0.95, 0.22, "ceiling", front=0.6, back=0.6), P(10.2, 11.3, 0.7, 0.1)], [], [5.65, 9.95], []),
    "modulo18": ("modulo", [P(2.4, 6.2, 0.95, 0.26, "ceiling", front=0.6)], [P(1.9, 4.6, 0.9, 0.24, "ceiling")], [5.6], [2.2, 5.95]),
    "byd12": ("byd", [P(1.3, 9.2, 1.0, 0.1, front=0.4), ("hatch", 10.6)], [], [5.75, 10.1], []),
    "byd19": ("byd", [P(1.3, 8.6, 1.0, 0.1, front=0.4)], [P(1.8, 6.8, 1.0, 0.1)], [5.75], [2.4, 6.2]),
    "medio": ("medio", [P(3.6, 6.6, 0.8, 0.2, "ceiling", front=0.4)], [], [4.2], []),
    "atak": ("atak", [P(2.6, 4.8, 0.75, 0.17, front=0.4)], [], [4.35], []),
    "trollino12": ("solaris", [("pod", "paint", 1.17, 0.95, 5.6, 0.42, FAIR), ("pod", "rubber", 0.85, 5.4, 7.2, 0.16, {}), ("pod", "paint", 1.17, 7.0, 11.4, 0.34, FAIR), ("poles", 5.9, 3.12)], [], [5.65, 9.95], []),
    "trollino18": ("solaris4", [("pod", "paint", 1.17, 1.05, 8.6, 0.42, dict(inset=0.16, front=1.1, back=0.5, r=0.22))], [("pod", "paint", 1.1, 2.6, 7.4, 0.3, FAIR), ("poles", 1.75, 2.99)], [5.25], [2.35, 6.1]),
    "ik280t": ("ik280", [("pod", "roof", 0.75, 2.0, 5.4, 0.16, {}), ("poles", 7.4, 3.05)], [], [5.25], [1.95, 5.65]),
    "ik412t": ("ik412", [("pod", "upper", 1.12, 0.9, 4.6, 0.42, dict(inset=0.10, front=0.35, back=0.4, r=0.14)), ("pod", "upper", 1.0, 5.9, 11.0, 0.30, dict(inset=0.12)), ("poles", 5.2, 3.0)], [], [5.65, 9.95], []),
}


def bodies(types, name):
    """The bodies of a type: length, axles, doors and roof in the frame of each."""
    d, (family, pods1, pods2, doors1, doors2) = types[name], TYPES[name]
    t = FAMILIES[family]
    out = []
    for i, b in enumerate(d["bodies"]):
        L, first, last = b["length"], i == 0, i == len(d["bodies"]) - 1
        axles = [round(g - b["start"], 3) for g in b["guides"]]
        if not first:
            axles = axles[1:]                                        # the first guide is the joint
        w = 1.3 if t.nose == "ik280" else 1.24
        a = NOSES[t.nose].side + 0.06
        doors = ([(a + (w if t.nose != "atak" else 1.0) / 2, w if t.nose != "atak" else 1.0)] if first else []) + [(y, w) for y in (doors1 if first else doors2)]
        out.append(dict(length=L, width=d["width"], wheels=axles, doors=doors, first=first, last=last, bellows=0.62, pods=pods1 if first else pods2, seed=sum(map(ord, name)) + i, info={}))
    return t, out


def main(argv):
    OUT = argv[argv.index("preview") + 1] if "preview" in argv else None
    with open(common.BUILD / "transit.pkl", "rb") as fh:
        types = pickle.load(fh)["types"]
    quick = "preview" in argv
    words = "info" in argv
    want = [a for a in argv if a not in ("preview", "info", OUT)]
    missing = [n for n, v in types.items() if v["mode"] in ("bus", "trolley") and n not in TYPES]
    if missing:
        raise ValueError(f"no shape for {missing}")
    for name in TYPES:
        if want and not any(w == name or w in (name + "_a", name + "_b") for w in want):
            continue
        t, bs = bodies(types, name)
        files = []
        for i, b in enumerate(bs):
            model = name + "_" + "ab"[i]
            files.append({"model": model, "turned": False})
            if want and name not in want and model not in want:
                continue
            build = build_body(model, t, b)
            if quick:
                W, L = b["width"], b["length"]
                views = [((-6.5, -5.5, 2.2), (0, 1.5, 1.5), 50), ((6.5, -5.5, 2.6), (0, 2.0, 1.4), 50), ((-10, L / 2, 2.0), (0, L / 2, 1.5), 62), ((9, L / 2 - 1, 6.5), (0, L / 2, 1.5), 62), ((5, L + 5, 2.6), (0, L - 2, 1.5), 50), ((0, -5.5, 1.7), (0, 0, 1.6), 42)]
                preview(build, f"{OUT}/{model}.png", views, size=(480, 330))
                continue
            if words:                                                # only what is told about the body, its shape stays
                kitkit._run(build, 0)
                squeeze(model, b["info"])
                print(model, len(b["info"]["display"]), "displays", b["info"]["lights"])
                continue
            export(model, build, group="vehicles", rays=(48, 24, 16), info=b["info"], solid_level=2)
            print(f"    {squeeze(model) / 1024:.0f} KB, displays {b['info']['shows']}")
        if not quick:
            path = common.DATA / "vehicles" / f"{name}.json"
            path.write_text(json.dumps({"bodies": files}, separators=(",", ":")))


if __name__ == "__main__":
    main(sys.argv[1:])
