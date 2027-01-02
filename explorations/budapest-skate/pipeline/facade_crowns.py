"""What stands above the cornice of a designed house: gables over the front, turrets at corners, dormers.  "crown" in facades_ref/designed/*.json (facade_designs.py).

A list of these; lengths in metres, "at" = place on the front from left to right as seen from the street, 0 to 1 (default 0.5), one number or several:
    {"kind": "gable", "side": 135, "at": 0.5, "width": 6, "height": 3, "form": "curved", "eye": true}
        a flat wall in the colour of the house with a border in the colour of the trim.  form: one of GABLES; eye: a round window in it; "out": how far it stands before the wall (0.05)
    {"kind": "turret", "side": 135, "at": 1.0, "width": 3.6, "height": 2.5, "cap": "dome", "cap_height": 3, "mat": "metal_green"}
        a round drum on the roof with windows and a cap.  cap: one of CAPS; mat: covering of the cap (packlib.ROOF_MATS; default: that of the house); "sides": number of sides (12), "windows": how many around (6)
    {"kind": "dormer", "side": 135, "at": [0.2, 0.5, 0.8], "width": 1.3, "height": 1.7, "form": "gabled", "up": 0.3, "back": 0.8}
        windows in the roof.  form: gabled, flat, round; up: foot above the eave; back: distance behind the front
"part" says which stretch of the side, as in the fronts.  The bodies become triangles of the roof, so they can be seen from every distance; kinds of faces as in roofFs of shaders.js.
"""
import math

import numpy as np

import packlib as P

ROOF, TRIM, WALL, PANE, CAP = 0, 3, 4, 5, 6                         # kinds of faces: covering of the house, its trim, its wall, glass, covering of a cap (colour of its material)
KEYS = {"gable": {"side", "part", "at", "width", "height", "form", "eye", "out"}, "turret": {"side", "part", "at", "width", "height", "cap", "cap_height", "mat", "sides", "windows"},
        "dormer": {"side", "part", "at", "width", "height", "form", "up", "back"}}
_arc = lambda n, f: [f(math.radians(90 * i / n)) for i in range(n + 1)]
# right half of the outline from the foot to the top: (share of half the width, share of the height)
GABLES = {"triangle": [(1, 0), (0, 1)], "pediment": [(1, 0), (1, 0.5), (1.08, 0.5), (0, 1)], "round": [(1, 0), (1, 0.3), *_arc(5, lambda a: (math.cos(a), 0.3 + 0.7 * math.sin(a)))],
          "block": [(1, 0), (1, 1), (0, 1)], "stepped": [(1, 0), (1, 0.3), (0.68, 0.3), (0.68, 0.62), (0.36, 0.62), (0.36, 1), (0, 1)],
          "curved": [(1, 0), (1, 0.2), (0.93, 0.34), (0.8, 0.39), (0.66, 0.46), (0.56, 0.6), (0.46, 0.78), (0.32, 0.92), (0.16, 0.985), (0, 1)],
          "bell": [(1, 0), (1, 0.22), (0.86, 0.24), (0.72, 0.34), (0.62, 0.52), (0.55, 0.7), (0.42, 0.72), (0.34, 0.86), (0.18, 0.96), (0, 1)]}
# outline of a cap from its foot to the top: (share of the radius, share of the height)
CAPS = {"cone": [(1.12, 0), (0, 1)], "dome": [(1.1, 0), *_arc(5, lambda a: (1.02 * math.cos(a), math.sin(a)))], "helm": [(1.15, 0), (0.95, 0.12), (0.66, 0.3), (0.42, 0.42), (0.2, 0.62), (0.08, 0.85), (0, 1)],
        "onion": [(1.05, 0), (1.12, 0.12), (1.1, 0.24), (0.9, 0.38), (0.5, 0.52), (0.22, 0.64), (0.1, 0.8), (0, 1)], "flat": [(1.1, 0), (1.1, 0.999), (0, 1)]}
DORMERS = {"gabled": [(1, 0), (0, 0.45)], "flat": [(1, 0), (1, 0.12), (0, 0.12)], "round": [(1, 0), *_arc(4, lambda a: (math.cos(a), 0.4 * math.sin(a)))]}          # the height is a share of the width
DEEP, BORDER, EYE = 0.35, 0.28, 0.42                                # of a gable: thickness, width of its border, radius of its window
LONGEST = 3.5                                                       # a dormer goes so far back; the rest lies in the roof


def checked(entries, where):
    for c in entries:
        if c.get("kind") not in KEYS:
            raise ValueError(f"{where}: crown is a list of {', '.join(KEYS)}, not {c.get('kind')!r}")
        wrong = set(c) - KEYS[c["kind"]] - {"kind"}
        if wrong or not {"side", "width", "height"} <= set(c):
            raise ValueError(f"{where}: a {c['kind']} has side, width, height and nobody reads {sorted(wrong)}")
        for key, names in (("form", GABLES if c["kind"] == "gable" else DORMERS), ("cap", CAPS), ("mat", P.ROOF_MATS)):
            if key in c and c[key] not in names:
                raise ValueError(f"{where}: {key} of a {c['kind']} is one of {', '.join(names)}, not {c[key]!r}")
    return list(entries)


class Body:
    """Triangles on one side of a house: x along the front from left to right, o outwards, z up"""

    def __init__(self, origin, right, out):
        self.origin, self.right, self.out, self.v, self.f, self.kind, self.mat = np.asarray(origin, float), right, out, [], [], [], []

    def face(self, points, kind, mat=None):
        """A flat face, counter-clockwise as seen from outside"""
        n = len(self.v)
        for x, o, z in points:
            e, north = self.origin + self.right * x + self.out * o
            self.v.append((e, north, z))
        for i in range(1, len(points) - 1):
            self.f.append((n, n + i, n + i + 1)); self.kind.append(kind); self.mat.append(mat)

    def sheet(self, outline, o, kind, mat=None, back=False):
        """A flat shape [(x, z), ...] in the plane o, star-shaped seen from the middle of its foot; its points run counter-clockwise"""
        xs = [x for x, _ in outline]
        mid = ((min(xs) + max(xs)) / 2, min(z for _, z in outline))
        for a, b in zip(outline, outline[1:]):
            if abs((a[0] - mid[0]) * (b[1] - mid[1]) - (a[1] - mid[1]) * (b[0] - mid[0])) > 1e-6:
                p = [(mid[0], o, mid[1]), (a[0], o, a[1]), (b[0], o, b[1])]
                self.face(p[::-1] if back else p, kind, mat)

    def edge(self, outline, o0, o1, kind, mat=None):
        """The narrow side of the shape between the planes o0 (behind) and o1"""
        for a, b in zip(outline, outline[1:]):
            self.face([(a[0], o1, a[1]), (a[0], o0, a[1]), (b[0], o0, b[1]), (b[0], o1, b[1])], kind, mat)


def whole(half, x, z, w, h):
    """Outline of a symmetrical shape, counter-clockwise from its right foot to its left foot"""
    right = [(x + a * w / 2, z + b * h) for a, b in half]
    return right + [(2 * x - a, b) for a, b in right[::-1] if abs(a - x) > 1e-6]


def gable(s, c, x, eave):
    w, h, o = c["width"], c["height"], c.get("out", 0.05)
    line = whole(GABLES[c.get("form", "curved")], x, eave - 0.05, w, h)
    s.sheet(line, o, WALL)
    s.sheet(line, o - DEEP, WALL, back=True)
    s.edge(line, o - DEEP - 0.04, o + 0.1, TRIM)
    top, k = eave - 0.05 + h, 1 - 2 * BORDER / w                    # the border: a band along the outline that stands out a little
    inner = [(x + (a - x) * k, min(b, top - BORDER * 1.2) if b > eave else b) for a, b in line]
    for a, b, p, q in zip(line, line[1:], inner, inner[1:]):
        s.face([(a[0], o + 0.1, a[1]), (b[0], o + 0.1, b[1]), (q[0], o + 0.1, q[1]), (p[0], o + 0.1, p[1])], TRIM)
    if c.get("eye"):
        ring = lambda r: [(x + r * math.cos(t), eave + 0.45 * h + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)]
        for r, out, kind in ((EYE + 0.14, o + 0.03, TRIM), (EYE, o + 0.05, PANE)):
            p = ring(r)
            for a, b in zip(p, p[1:]):
                s.face([(x, out, eave + 0.45 * h), (a[0], out, a[1]), (b[0], out, b[1])], kind)


def turret(s, c, x, eave):
    r, h, n, many = c["width"] / 2, c["height"], c.get("sides", 12), c.get("windows", 6)
    o = -0.8 * r                                                    # its middle: it stands a little before the front
    at = lambda share, z, k: (x + share * r * math.cos(2 * math.pi * k / n), o + share * r * math.sin(2 * math.pi * k / n), z)
    def band(p0, z0, p1, z1, kind, mat=None):
        for k in range(n):                                          # k runs counter-clockwise in (x, out), which is clockwise seen from above
            q = [at(p0, z0, k + 1), at(p0, z0, k), at(p1, z1, k), at(p1, z1, k + 1)]
            s.face(q if p1 > 1e-6 else q[:3], kind, mat)
    top = eave + h
    band(1, eave - 1.0, 1, top, WALL)
    for p0, z0, p1, z1 in ((1, -0.3, 1.12, -0.18), (1.12, -0.18, 1.12, 0.0), (1.05, -h + 0.12, 1.05, -h + 0.3), (1, -h + 0.0, 1.05, -h + 0.12)):
        band(p0, top + z0, p1, top + z1, TRIM)
    line = CAPS[c.get("cap", "dome")]
    for (p0, z0), (p1, z1) in zip(line, line[1:]):
        band(p0, top + z0 * c.get("cap_height", 1.6 * r), p1, top + z1 * c.get("cap_height", 1.6 * r), CAP if c.get("mat") else ROOF, c.get("mat"))
    half = 0.3 * 2 * math.pi * r / max(many, 1)                     # windows
    if h > 1.2:
        for i in range(many):
            a = 2 * math.pi * (i + 0.5) / many
            dx, do = math.cos(a), math.sin(a)
            for grow, out, kind in ((0.12, 0.05, TRIM), (0, 0.08, PANE)):
                w, z0, z1 = min(half, 0.55) + grow, eave + 0.45 - grow, top - 0.5 + grow
                p = lambda side: (x + dx * (r + out) - do * side * w, o + do * (r + out) + dx * side * w)
                (x0, o0), (x1, o1) = p(1), p(-1)
                s.face([(x0, o0, z0), (x1, o1, z0), (x1, o1, z1), (x0, o0, z1)], kind)


def dormer(s, c, x, eave):
    w, h, o, z = c["width"], c["height"], -c.get("back", 0.8), eave + c.get("up", 0.3)
    form = DORMERS[c.get("form", "gabled")]
    box = [(x + w / 2, z), (x + w / 2, z + h), (x - w / 2, z + h), (x - w / 2, z)]
    s.sheet(box, o, TRIM)
    s.edge([box[0], box[1]], o - LONGEST, o, WALL); s.edge([box[2], box[3]], o - LONGEST, o, WALL)
    lid = whole([(a * 1.12, b) for a, b in form], x, z + h, w, w)
    s.sheet(lid, o + 0.12, TRIM)
    s.edge(lid, o - LONGEST, o + 0.12, ROOF)
    for side in (-1, 1):                                            # two leaves
        x0, x1 = sorted((x + side * 0.03, x + side * (w / 2 - 0.16)))
        s.face([(x0, o + 0.02, z + 0.18), (x1, o + 0.02, z + 0.18), (x1, o + 0.02, z + h - 0.12), (x0, o + 0.02, z + h - 0.12)], PANE)


MAKE = {"gable": gable, "turret": turret, "dormer": dormer}


def added(roof, design, walls, eave):
    """The roof of a house ({"v", "f", "kind"}, or None) with what its design puts on top; "mat": for each face the name of its covering, None: that of the house"""
    if not design.crown:
        return roof
    import facade_designs as D
    parts = [roof] if roof else []
    for c in design.crown:
        side = D.stretches(walls, c["side"])
        side = [side[c["part"]]] if "part" in c else side
        if not side:
            raise ValueError(f"{design.where}, {c['kind']}: no wall of the house looks to {c['side']}; its sides look to {[s[0] for s in D.sides(walls)]}")
        d = math.radians(D.looks(walls[max((k for _, ks in side for k in ks), key=lambda k: math.dist(walls[k][:2], walls[k][2:4]))]))
        out, right = np.array([math.sin(d), math.cos(d)]), np.array([-math.cos(d), math.sin(d)])
        p = np.array([q for _, ks in side for k in ks for q in (walls[k][:2], walls[k][2:4])], float)
        left, length = (p @ right).min(), np.ptp(p @ right)
        s = Body(right * left + out * (p @ out).max(), right, out)
        for at in np.atleast_1d(c.get("at", 0.5)):
            MAKE[c["kind"]](s, c, float(at) * length, eave)
        parts.append(dict(v=np.array(s.v), f=np.array(s.f), kind=np.array(s.kind), mat=s.mat))
    first = np.cumsum([0] + [len(q["v"]) for q in parts])
    return dict(v=np.concatenate([np.asarray(q["v"], float) for q in parts]), f=np.concatenate([np.asarray(q["f"], int) + n for q, n in zip(parts, first)]), kind=np.concatenate([np.asarray(q["kind"], int) for q in parts]),
                mat=[m for q in parts for m in q.get("mat", [None] * len(q["f"]))])
