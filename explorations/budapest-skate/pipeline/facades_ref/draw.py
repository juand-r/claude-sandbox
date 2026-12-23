"""Draws the pieces of docs/facades.json from their numbers alone: height map, materials, sun from the upper left with real shadows.

A check that the numbers are complete and fit together, and a picture for the artists.
usage: draw.py pieces | elevations       writes BUILD/preview/facades/pieces_<k>.png and elevation_<style>.png
"""
import json
import sys

import cv2
import numpy as np

import commons as C

JSON = "/home/user/claude-sandbox/explorations/budapest-skate/docs/facades.json"
PREVIEW = C.HERE.parents[2] / "budapest-build" / "preview" / "facades"
S = 64                                       # pixels for one metre
COL = dict(wall="#cbb994", trim="#ddd3bd", frame="#e4e1da", glass="#2b343a", iron="#2a2c2e", wood="#5a3d2a", stone="#a59c8c", sign="#7a2f2a", cloth="#4f7a5c")
MATS = list(COL)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


class Canvas:
    def __init__(self, w, h, margin=(0.35, 0.75, 0.35)):
        self.w, self.h, (self.mx, self.mb, self.mt) = w, h, margin
        self.W, self.H = int((w + 2 * self.mx) * S), int((h + self.mb + self.mt) * S)
        self.z = np.zeros((self.H, self.W), np.float32)
        self.m = np.zeros((self.H, self.W), np.uint8)

    def px(self, x, z):
        return (x + self.w / 2 + self.mx) * S, (self.h + self.mt - z) * S

    def mask(self, pts):
        a = np.zeros((self.H, self.W), np.uint8)
        cv2.fillPoly(a, [np.round(np.array([self.px(*p) for p in pts]) * 16).astype(np.int32)], 1, cv2.LINE_8, 4)
        return a > 0

    def put(self, k, out, mat, over=False):
        """over=True: only where the new surface stands in front of the old one"""
        o = np.broadcast_to(np.asarray(out, np.float32), self.z.shape)
        if over:
            k = k & (o > self.z)
        self.z[k], self.m[k] = o[k], MATS.index(mat)


def rect(x, z, w, h):
    return [(x - w / 2, z), (x + w / 2, z), (x + w / 2, z + h), (x - w / 2, z + h)]


def shape(kind, x, z, w, h, rise=0.0):
    if kind == "rect" or rise <= 0:
        return rect(x, z, w, h)
    y = z + h - rise
    a = np.linspace(0, np.pi, 33)
    if kind == "pointed":
        r = (rise * rise + w * w / 4) / w
        t0 = np.arcsin(min(1, rise / r))
        t = np.linspace(0, t0, 13)
        right = [(x + w / 2 - r + r * np.cos(q), y + r * np.sin(q)) for q in t]
        left = [(2 * x - p, q) for p, q in right[::-1]]
        return [(x - w / 2, z), (x + w / 2, z), *right, *left]
    if kind == "arched":
        top = [(x + w / 2 * np.cos(q), y + rise * np.sin(q)) for q in a]
    else:
        r = (w * w / 4 + rise * rise) / (2 * rise)
        t = np.linspace(np.arcsin(min(1, w / 2 / r)), -np.arcsin(min(1, w / 2 / r)), 25)
        top = [(x + r * np.sin(q), y + rise - r + r * np.cos(q)) for q in t]
    return [(x - w / 2, z), (x + w / 2, z), *top]


def joinery(c, o, k, depth):
    j = o["joinery"]
    x0, x1, z0, z1 = o["x"] - o["w"] / 2, o["x"] + o["w"] / 2, o["sill"], o["sill"] + o["h"]
    mat = "wood" if o["fill"] == "door" else "frame"
    if not j:
        c.put(k, -depth, "wood" if o["fill"] in ("door", "blind") else "glass")
        return
    c.put(k, -depth - 5, "glass")
    inner = c.mask(shape(o["shape"], o["x"], z0 + j["frame"], o["w"] - 2 * j["frame"], o["h"] - 2 * j["frame"], max(0, o["rise"] - j["frame"]) if o["rise"] else 0))
    c.put(k & ~inner, -depth, mat)
    zt = z0 + o["h"] * j["transom"] if j["transom"] else z1
    n = j["sashes"]
    cuts = [x0 + (x1 - x0) * j["split"]] if j.get("split") and n == 2 else [x0 + (x1 - x0) * i / n for i in range(1, n)]
    for x in cuts:
        c.put(k & c.mask(rect(x, z0, j["post"], (zt if j["transom"] and n > 2 else z1) - z0)), -depth + 1, mat)
    if j["transom"]:
        c.put(k & c.mask(rect(o["x"], zt - j["rail"] / 2, o["w"], j["rail"])), -depth + 2, mat)
    for i in range(1, j.get("panes", 0) + 1):
        c.put(k & c.mask(rect(o["x"], z0 + (zt - z0) * i / (j["panes"] + 1) - .02, o["w"], max(.03, j["bar"]))), -depth, mat)
    if j.get("grid"):
        gx, gz = j["grid"]
        for x in np.arange(x0 + gx, x1 - .05, gx):
            c.put(k & c.mask(rect(x, z0, .03, o["h"])), -depth, mat)
        for z in np.arange(z0 + gz, z1 - .05, gz):
            c.put(k & c.mask(rect(o["x"], z, o["w"], .03)), -depth, mat)
    if o["fill"] == "door":
        c.put(k & c.mask(rect(o["x"], z0, o["w"], min(1.0, (zt - z0) * .45))) & (c.m == MATS.index("glass")), -depth - 1, "wood")


def draw_part(c, q, cell):
    k, x, z, w, h, out, mat = q["k"], q["x"], q["z"], q["w"], q["h"], q["out"], q["mat"]
    body = c.mask(rect(x, z, w, h)) if w > 0 and h > 0 else None
    Y = (c.h + c.mt) - np.arange(c.H)[:, None] / S          # height of each row
    X = np.arange(c.W)[None] / S - c.w / 2 - c.mx
    if k in ("box", "backwall", "shell", "oriel", "glazing"):
        c.put(body, out, mat, over=out > 0)
        for win in q.get("windows", []):
            c.put(c.mask(rect(win[0], win[1], win[2], win[3])), out - 8, "glass")
            c.put(c.mask(rect(win[0], win[1], .1, win[3])), out - 6, "frame")
        if k == "oriel":
            for s in (-1, 1):
                c.put(c.mask(rect(x + s * (w / 2 - .22), z + .9, .28, 1.9)), out * .5, "glass")
    elif k in ("band", "slab"):
        t = np.clip((Y - z) / h, 0, 1)
        c.put(body, out * (np.interp(t, [0, .35, .55, 1], [.35, .55, .9, 1]) if q.get("profile") in ("hood", "string", "sill") else 1), mat, over=True)
    elif k == "frame":
        b = q["b"]
        e = b + q.get("ears", 0)
        shp = q["shape"]
        big = c.mask(shape(shp, x, z - (b if q["bottom"] else 0), w + 2 * b, h + b + (b if q["bottom"] else 0), q["rise"] + b if q["rise"] else 0))
        if q.get("ears"):
            big |= c.mask(rect(x, z + h - .25, w + 2 * e, b + .25))
        hole = c.mask(shape(shp, x, z, w, h, q["rise"]))
        ring = big & ~hole
        if q.get("only_head"):
            ring &= np.broadcast_to(Y > z + h - q["rise"] - .02, ring.shape)
        prof = q["profile"]
        o = np.full(c.z.shape, float(out), np.float32)
        if prof == "moulded":
            d = cv2.distanceTransform((~hole).astype(np.uint8), cv2.DIST_L2, 5) / S / b
            o = out * np.interp(d, [0, .18, .22, .7, .75, 1], [.45, .45, .7, .7, 1, 1]).astype(np.float32)
        if prof in ("blocks", "toothed"):
            p = q["blocks"]
            row = np.floor((Y - z) / p)
            if prof == "toothed":
                ring &= np.broadcast_to((np.abs(X - x) < w / 2 + np.where(row % 2 == 0, b, q["short"])) | (Y > z + h - q["rise"] - .05), ring.shape)
            joint = (np.abs((Y - z) / p - np.round((Y - z) / p)) * p < .02) & (Y < z + h - q["rise"])
            if q["rise"]:
                ang = np.arctan2(Y - (z + h - q["rise"]), X - x)
                joint = joint | ((Y >= z + h - q["rise"]) & (np.abs(ang * 7 / np.pi * 2 - np.round(ang * 7 / np.pi * 2)) < .1))
            o = np.where(joint, out - 3, out)
        c.put(ring, o, "trim" if mat == "trim" else mat, over=out > 0)
        if q.get("colour") == "ceramic":
            c.m[ring] = MATS.index("cloth")
    elif k in ("panel", "disc"):
        a = c.mask(shape("arched" if q.get("shape") == "arched" else "rect", x, z, w, h, q.get("rise", 0))) if k == "panel" else c.mask([(x + w / 2 * np.cos(t), z + h / 2 + h / 2 * np.sin(t)) for t in np.linspace(0, 6.28, 40)])
        c.put(a, out, mat if out > -14 or mat != "iron" else "iron")
    elif k == "pediment":
        b = q["b"]
        if q["shape"] == "triangle":
            out_p, in_p = [(x - w / 2, z), (x + w / 2, z), (x, z + h)], [(x - w / 2 + 3 * b, z + b * .6), (x + w / 2 - 3 * b, z + b * .6), (x, z + h - b)]
        elif q["shape"] == "segment":
            out_p, in_p = shape("segmental", x, z, w, h, h), shape("segmental", x, z + b * .6, w - 4 * b, h - 1.6 * b, h - 1.6 * b)
        else:
            t = np.linspace(-1, 1, 41)
            f = lambda s: h * (1 - np.abs(s) ** .9) * .85
            out_p = [(x + w / 2 * s, z + f(s) + b) for s in t] + [(x + w / 2 * s, z + f(s)) for s in t[::-1]]
            in_p = None
        c.put(c.mask(out_p), out, mat, over=True)
        if in_p:
            c.put(c.mask(in_p), q["field"], mat)
            if q.get("motif"):
                c.put(c.mask(shape("arched", x, z + b, .5, h - 2.2 * b, .2)), q["field"] + 8, mat)
    elif k == "console":
        t = np.clip((Y - z) / h, 0, 1)
        c.put(body, q.get("foot", out * .3) + (out - q.get("foot", out * .3)) * t, mat, over=True)
    elif k in ("pilaster", "column"):
        o = out * np.sqrt(np.clip(1 - ((X - x) / (w / 2)) ** 2, 0, 1)) if k == "column" else np.full(c.z.shape, float(out))
        c.put(body, o, mat, over=True)
        for zz, hh in ((z, q.get("base", 0)), (z + h - q.get("cap", 0), q.get("cap", 0))):
            if hh:
                c.put(c.mask(rect(x, zz, w * 1.35, hh)), out * 1.25 + 1, mat, over=True)
    elif k == "balusters":
        for cx in np.arange(x - w / 2 + q["pitch"] / 2, x + w / 2, q["pitch"]):
            t = np.clip((Y - z) / h, 0, 1)
            r = q["d"] / 2 * np.interp(t, [0, .1, .15, .35, .7, .85, .9, 1], [1, 1, .5, 1, .45, .5, 1, 1])
            c.put(body & (np.abs(X - cx) < r), out, mat, over=out > 0)
    elif k in ("bars", "grille"):
        up = q.get("vertical", True)
        a, b = (x - w / 2, x + w / 2) if up else (z, z + h)
        for t in np.arange(a, b + .001, q["pitch"]):
            c.put(c.mask(rect(t, z, max(q["d"], .02), h) if up else rect(x, t, w, max(q["d"], .02))), out, mat, over=True)
        for zz in (z, z + h - .03):
            c.put(c.mask(rect(x, zz, w, .03)), out, mat, over=True)
        if q.get("scrolls"):
            for t in np.arange(a + q["pitch"], b, 2 * q["pitch"]):
                p = c.px(t, z + h * .62)
                ring = np.zeros_like(c.m)
                cv2.circle(ring, (int(p[0]), int(p[1])), int(.055 * S) + 1, 1, 1)
                c.put(ring > 0, out, mat, over=True)
    elif k == "ornament":
        rng = np.random.default_rng(len(q["motif"]))
        e = np.clip(1 - ((X - x) / (w / 2)) ** 2, 0, 1) * np.clip(1 - ((Y - z - h / 2) / (h / 2)) ** 2, 0, 1)
        bumps = np.zeros(c.z.shape, np.float32)
        for _ in range(int(20 + 60 * w * h)):
            bx, bz, r = x + (rng.random() - .5) * w, z + rng.random() * h, .03 + .06 * rng.random()
            bumps = np.maximum(bumps, np.clip(1 - ((X - bx) ** 2 + (Y - bz) ** 2) / r ** 2, 0, 1))
        c.put(body & (e > .12), out * (.35 + .65 * bumps), mat, over=True)
    elif k == "slats":
        t = (X if q.get("vertical") else Y - z) / q["pitch"]
        c.put(body, out - 2.0 * (np.abs(t - np.round(t)) < .12), mat, over=out > 0)
    elif k == "joints":
        jy = np.abs((Y - z) / q["course"] - np.round((Y - z) / q["course"])) * q["course"] < max(q["joint"] / 200, .012)
        jx = np.abs((X + w / 2) / q["block"] - np.round((X + w / 2) / q["block"])) * q["block"] < max(q["joint"] / 200, .012)
        c.put(body & (jx | jy) & (c.z == 0), -q["depth"] - 1, "wall")
    else:
        raise ValueError(f"unknown part {k}")


def under(q, p):
    """Sunk fields and claddings that an opening is cut into: they surround the whole opening."""
    if q["k"] not in ("panel", "box") or not p["openings"]:
        return False
    return all(abs(q["x"] - o["x"]) + o["w"] / 2 <= q["w"] / 2 + .01 and q["z"] <= o["sill"] + .01 and q["z"] + q["h"] >= o["sill"] + o["h"] - .01 for o in p["openings"]) and q["out"] > -o_depth(p)


def o_depth(p):
    return max(o["depth_cm"] for o in p["openings"])


def draw(p, colours=None):
    c = Canvas(*p["cell"], margin=(.35, .75 if p["role"] == "balcony" else .15, .3))
    before = [q for q in p["parts"] if under(q, p)]
    for q in before:
        draw_part(c, q, p["cell"])
    for o in p["openings"]:
        k = c.mask(shape(o["shape"], o["x"], o["sill"], o["w"], o["h"], o["rise"]))
        if o["depth_cm"] >= 0:
            joinery(c, o, k, o["depth_cm"])
    for q in p["parts"]:
        if q not in before:
            draw_part(c, q, p["cell"])
    for o in p["openings"]:
        if o["depth_cm"] < 0:                 # window that stands in front of the wall (bay window)
            joinery(c, o, c.mask(shape(o["shape"], o["x"], o["sill"], o["w"], o["h"], o["rise"])), o["depth_cm"] - 0)
    return light(c, colours or COL), c


def light(c, colours):
    z = c.z / 100 * S                          # pixels
    lit = np.ones(z.shape, bool)
    for i in range(1, 110):                    # sun from the upper left: 1 px right, 1.2 px down, 1.15 px towards the wall for each step
        dx, dy = i, int(round(1.2 * i))
        if dx >= c.W or dy >= c.H:
            break
        sh = np.full(z.shape, -1e9, np.float32)
        sh[dy:, dx:] = z[:-dy, :-dx] - 1.15 * i
        lit &= sh <= z + .6
    gx, gy = cv2.Sobel(z, cv2.CV_32F, 1, 0, ksize=3) / 8, cv2.Sobel(z, cv2.CV_32F, 0, 1, ksize=3) / 8
    n = np.stack([-gx, -gy, np.ones_like(z)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    sun = np.clip(n @ (np.array([-1, -1.2, 1.15]) / 1.945), 0, 1)
    ao = np.clip(1 - (cv2.GaussianBlur(z, (0, 0), 7) - z) / 26, .45, 1.08)
    a = np.array([rgb(colours[m]) ** 2.2 for m in MATS])[c.m]
    im = a * (1.45 * (sun * lit)[..., None] * [1.05, 1, .92] + (.42 * ao)[..., None] * [.9, 1, 1.15])
    return (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)[:, :, ::-1]


def label(im, text):
    im = np.vstack([np.full((16, im.shape[1], 3), 255, np.uint8), im])
    cv2.putText(im, text, (2, 12), cv2.FONT_HERSHEY_SIMPLEX, .38, (0, 0, 0), 1, cv2.LINE_AA)
    return im


def pieces():
    PREVIEW.mkdir(parents=True, exist_ok=True)
    d = json.loads(open(JSON).read())
    rows, row, width, k = [], [], 0, 0

    def flush():
        nonlocal row, width
        h = max(i.shape[0] for i in row)
        line = np.hstack([np.vstack([np.full((h - i.shape[0], i.shape[1], 3), 255, np.uint8), i]) for i in row])
        rows.append(np.hstack([line, np.full((h, max(0, 1960 - line.shape[1]), 3), 255, np.uint8)])[:, :1960])
        row, width = [], 0

    for p in d["pieces"]:
        im, _ = draw(p)
        s = min(1, 330 / im.shape[0])
        im = label(cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA), f"{p['index']} {p['name']}")
        if width + im.shape[1] + 6 > 1960:
            flush()
        row.append(np.pad(im, ((0, 6), (0, 6), (0, 0)), constant_values=255))
        width += im.shape[1] + 6
        if sum(r.shape[0] for r in rows) > 1500:
            cv2.imwrite(str(PREVIEW / f"pieces_{k}.png"), np.vstack(rows))
            rows, k = [], k + 1
    flush()
    cv2.imwrite(str(PREVIEW / f"pieces_{k}.png"), np.vstack(rows))
    print("sheets", k + 1)


if __name__ == "__main__":
    {"pieces": pieces}[sys.argv[1]]()
