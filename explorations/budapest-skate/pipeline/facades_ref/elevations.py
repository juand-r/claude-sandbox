"""Draws whole house fronts from docs/facades.json alone, one row for each style: the check that the rules give believable houses.

usage: elevations.py [style ...]      writes BUILD/preview/facades/elevation_<style>.png
"""
import json
import sys

import cv2
import numpy as np

import draw as D

LIB = json.loads(open(D.JSON).read())
PIECE = {p["name"]: p for p in LIB["pieces"]}
ZONE = dict(house="outer", shed="outer", villa="outer", industrial_shed="outer", glasshouse="outer", box="outer", panel="outer", slab60="side", new_res="side")
SHOWN = 4               # house types in one picture
AXES = 5
MARGIN = 0.8
D.S = 40                # pixels for one metre


def pick(r, pairs):
    n, w = zip(*pairs)
    return n[r.choice(len(n), p=np.array(w, float) / sum(w))]


def mean(v):
    return v["mean"] if isinstance(v, dict) else v


def drawn(name, cache={}):
    """Height and material of one piece on its own small canvas."""
    if name not in cache:
        p = PIECE[name]
        c = D.Canvas(*p["cell"], margin=(MARGIN, MARGIN, MARGIN))
        first = [q for q in p["parts"] if D.under(q, p)]
        for q in first:
            D.draw_part(c, q, None)
        for ahead in (False, True):                 # windows of bay windows stand in front of the wall and come last
            for o in p["openings"]:
                if (o["depth_cm"] < 0) == ahead:
                    D.joinery(c, o, c.mask(D.shape(o["shape"], o["x"], o["sill"], o["w"], o["h"], o["rise"])), o["depth_cm"])
            if not ahead:
                for q in p["parts"]:
                    if q not in first:
                        D.draw_part(c, q, None)
        cache[name] = c
    return cache[name]


def put(items, name, x, z, squeeze=1.0):
    items.append((name, x, z))


def paste(big, name, x, z):
    """Copies what the piece changes on the plain wall."""
    c = drawn(name)
    px, py = big.px(x - c.w / 2 - MARGIN, z + c.h + MARGIN)
    x0, y0 = int(round(px)), int(round(py))
    u0, v0 = max(0, -x0), max(0, -y0)
    u1, v1 = min(c.W, big.W - x0), min(c.H, big.H - y0)
    cz, cm = c.z[v0:v1, u0:u1], c.m[v0:v1, u0:u1]
    k = (cz != 0) | (cm != 0)
    bz, bm = big.z[y0 + v0:y0 + v1, x0 + u0:x0 + u1], big.m[y0 + v0:y0 + v1, x0 + u0:x0 + u1]
    bz[k], bm[k] = cz[k], cm[k]


def front(style, t, r):
    s, z = LIB["styles"][style], ZONE.get(style, "main")
    lo, hi = s["levels"][z]
    levels = 1 if s.get("one_field") else int(r.integers(lo, hi + 1))
    storey, ground = mean(s["storey"]), mean(s["ground"])
    frieze = mean(s["frieze"]) if s.get("frieze") else .3
    if levels == 1 and style == "eclectic":
        ground = 3.9                       # low houses of the outer districts, see the note in rules.py
    names = {}
    for k in range(1, levels):
        names[k] = pick(r, t["pieces"]["main" if k == 1 and levels > 2 else "top" if k == levels - 1 else "upper"])
    first = PIECE[names.get(1, "blank")]["cell"][0] if levels > 1 else mean(s["bay"])
    bay = max([PIECE[n]["cell"][0] for n in [q for k in ("main", "upper") for q, _ in t["pieces"][k]] if n in names.values()] + [2.2 if levels > 1 else mean(s["bay"])])
    n = AXES if bay < 3.6 else 3 if bay > 5.5 else 4
    end = mean(s["end_pier"]) * .6 if s.get("end_pier") else .5
    kind = pick(r, t["cornice"]) if isinstance(t["cornice"], list) else t["cornice"] if t["cornice"] is not None else pick(r, s["cornice"]["kinds"])
    ch, out = mean(s["cornice"]["height"]), mean(s["cornice"]["out"])
    w, eave = n * bay + 2 * end, ground + (levels - 1) * storey + max(0, frieze) + ch
    c = D.Canvas(w, eave + .4, margin=(1.0, .2, .4))
    items, g = [], s["ground_floor"]
    X = [(i - (n - 1) / 2) * bay for i in range(n)]
    gate = n // 2 if r.random() < .6 else n - 1
    kinds = s["balcony"]["pieces"] if t["balcony"] is None else t["balcony"]
    bal = {gate} if kinds and r.random() < s["balcony"]["houses"][z] else set()
    floors = s["balcony"]["floors"]
    high = {k for k in range(1, levels) if r.random() < floors.get(str(k), floors.get("all", 0))} or {1}
    pair = {k: [q for q, _ in t["pieces"]["main"]] for k in range(1, levels) if (k == 1 and levels > 2 and "main" in t["alternate"]) or (levels == 2 and "top" in t["alternate"])}
    for i, x in enumerate(X):
        shop = r.random() < g["shops"][z] and g["shop_pieces"]
        name = pick(r, g["gate_pieces"]) if i == gate else pick(r, g["shop_pieces"]) if shop else pick(r, g["window_pieces"]) if g["window_pieces"] else names.get(1, t["pieces"]["main"][0][0])
        put(items, name, x, 0, min(1, bay / PIECE[name]["cell"][0]))
        for k in range(1, levels):
            nm = names[k]
            if k in pair:
                nm = pair[k][i % 2]
            if i in bal and k in high:
                nm = kinds[0][0]
            put(items, nm, x, ground + (k - 1) * storey, min(1, bay / PIECE[nm]["cell"][0]))
    # mouldings of the wall come first, the pieces are set on top
    rustic, bits = pick(r, t["rustic"]), pick(r, t["courses"])
    Y = (c.h + c.mt) - np.arange(c.H)[:, None] / D.S
    gx = np.arange(c.W)[None] / D.S - c.w / 2 - c.mx
    wall = c.mask(D.rect(0, 0, w, eave))
    R = LIB["profiles"]["rustic"][rustic]
    if rustic:
        zone = wall & np.broadcast_to(Y < (eave if rustic == 4 else ground - .3), wall.shape)
        q = Y / R["course"]
        row = np.floor(q)
        j = np.broadcast_to(np.abs(q - np.round(q)) * R["course"] < R["joint_cm"] / 200, wall.shape).copy()
        if R["block"]:
            u = gx / R["block"] + .5 * (row % 2)
            j |= np.abs(u - np.round(u)) * R["block"] < R["joint_cm"] / 200
        c.put(zone & j, -R["depth_cm"], "wall")
    pl = mean(s["plinth"]) if s.get("plinth") else .3
    c.put(c.mask(D.rect(0, 0, w, pl)), 6, "stone")
    for k in range(1, levels):
        if bits & 2 or (bits & 1 and k == 1) or (bits & 4 and k == levels - 1):
            D.draw_part(c, dict(k="band", x=0, z=ground + (k - 1) * storey - .2, w=w, h=.24, out=11, mat="trim", profile="string"), None)
    if kind:
        for z0, h, o in ((0, .16, .12), (.16, .24, .2), (.40, .26, .72), (.66, .34, 1.0)):
            c.put(c.mask(D.rect(0, eave - ch + z0 * ch, w + (1.2 * out if z0 > .3 else .2), h * ch)), 100 * out * o, "trim" if kind != 4 else "wood", over=True)
        if kind == 1:
            b = s["cornice"].get("brackets") or dict(pitch=.8, width=.2)
            for x in np.arange(-w / 2 + .3, w / 2, b["pitch"]):
                D.draw_part(c, dict(k="console", x=x, z=eave - ch * .84, w=b["width"], h=ch * .42, out=100 * out * .7, foot=12, mat="trim"), None)
    for name, x, z in items:
        paste(c, name, x, z)
    cols, colour = dict(D.COL), s["colours"]
    cols["wall"] = pick(r, colour["wall"])
    base = np.array([int(cols["wall"][i:i + 2], 16) for i in (1, 3, 5)], float)
    lighter = np.clip(base + (235 - base) * .55, 0, 255) if r.random() < .7 else np.clip(base * 1.05, 0, 255)
    cols["trim"] = "#%02x%02x%02x" % tuple(int(v) for v in lighter)
    cols["frame"] = pick(r, colour["frame"])
    im = np.ascontiguousarray(D.light(c, cols))
    sky = ~(wall | (c.z > 0))
    im[sky] = (236, 226, 214)
    cv2.putText(im, f"{t['name']} {t['years'][0]}-{t['years'][1]}", (8, 18), cv2.FONT_HERSHEY_SIMPLEX, .55, (0, 0, 0), 1, cv2.LINE_AA)
    return im


def main(styles):
    for style in styles:
        r = np.random.default_rng(sum(map(ord, style)))
        z = ZONE.get(style, "main")
        types = sorted(LIB["styles"][style]["types"], key=lambda t: -t["weight"][z])[:SHOWN]
        ims = [front(style, t, r) for t in types]
        h = max(i.shape[0] for i in ims)
        row = np.hstack([np.pad(np.vstack([np.full((h - i.shape[0], i.shape[1], 3), 255, np.uint8), i]), ((0, 0), (0, 14), (0, 0)), constant_values=255) for i in ims])
        s = min(1, 1900 / row.shape[1])
        cv2.imwrite(str(D.PREVIEW / f"elevation_{style}.png"), cv2.resize(row, None, fx=s, fy=s, interpolation=cv2.INTER_AREA))
        print(style, row.shape, flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or list(LIB["styles"]))
