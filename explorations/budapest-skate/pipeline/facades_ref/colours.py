"""Wall colour of every house that has its own category on Commons, from one small picture of its front.

Steps for a picture (250 px):
1. Throw out sky, plants, the street and everything darker than 0.6 of the bright part of the front (openings, shade).
2. Take the most common smooth colour that is left as the wall, the next one as second colour (often the trim).
3. Colour cast: the median of the asphalt at the bottom of the picture should be grey. The camera's own white balance is
   kept when the asphalt is within CAST_OK of grey, otherwise the cast is removed. No asphalt: the camera is trusted.
4. Exposure: the brightest pale pixels of the front (white window frames, white trim) are taken as white paint with an
   albedo of 0.78.
The result is an albedo written as sRGB. The class of the colour is only a first guess, labels.py corrects it by eye.

usage: colours.py fetch            downloads the pictures and writes colours_raw.json
       colours.py analyse          only the pictures that are on disk
       colours.py sheets [group]   contact sheets with the swatches and the guessed class, for labelling by eye
"""
import json
import sys

import cv2
import numpy as np
from skimage.color import rgb2lab

import commons as C
import pick

RAW = C.HERE / "colours_raw.json"
WHITE = 0.78                # albedo of white window paint and white trim
MIN_SCORE = 0.2             # pictures whose name does not promise a whole front are left out
CAST_OK = 4.0               # Lab distance of the asphalt from grey that is still believed
ASPHALT = np.array([0.3, 1.5])   # a, b of dry asphalt in neutral light

# first guess of the class: nearest centre in Lab (values of the corrected colour)
CENTRES = {"W": (88, 0, 3), "G": (74, 0, 2), "D": (52, 1, 4), "C": (86, 1, 13), "B": (75, 3, 13), "Y": (80, 4, 34), "O": (68, 12, 38),
           "T": (57, 6, 17), "P": (76, 11, 11), "R": (52, 30, 24), "K": (50, 16, 18), "L": (70, 5, 24), "N": (72, -8, 14), "U": (68, -3, -12)}


def to_linear(s):
    s = np.asarray(s, float)
    return np.where(s <= 0.04045, s / 12.92, ((s + 0.055) / 1.055) ** 2.4)


def to_srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def hexcode(lin):
    return "#%02x%02x%02x" % tuple(int(round(v * 255)) for v in to_srgb(lin))


def lab_of(hexa):
    return rgb2lab(np.array([[[int(hexa[p:p + 2], 16) / 255 for p in (1, 3, 5)]]]))[0, 0]


def luminance(lin):
    return lin @ np.array([0.2126, 0.7152, 0.0722])


def cast(lab, lin):
    """Colour of the light relative to neutral, from the asphalt (three gains), and the Lab distance seen."""
    h, w = lab.shape[:2]
    L, a, b = (lab[int(0.86 * h):, :, i] for i in range(3))
    road = (np.hypot(a, b) < 16) & (L > 22) & (L < 80)
    if road.sum() < 0.25 * road.size:
        return np.ones(3), None
    ab = np.array([np.median(a[road]), np.median(b[road])]) - ASPHALT
    d = float(np.hypot(*ab))
    if d < CAST_OK:
        return np.ones(3), d
    c = np.median(lin[int(0.86 * h):][road], axis=0)
    return c / luminance(c), d


def analyse(bgr, balance=True):
    """dict of colours, or None when the picture shows no clear wall. balance=False keeps the camera's white balance."""
    rgb = bgr[:, :, ::-1] / 255.0
    lab, lin = rgb2lab(rgb), to_linear(rgb)
    tint, seen_cast = cast(lab, lin)
    if balance:
        lin = lin / tint
        lab = rgb2lab(to_srgb(lin))
    h, w = lab.shape[:2]
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    grad = np.hypot(cv2.Sobel(L.astype(np.float32), cv2.CV_32F, 1, 0), cv2.Sobel(L.astype(np.float32), cv2.CV_32F, 0, 1))
    blue = (b < -7) & (L > 30)
    white_sky = (L > 90) & (np.hypot(a, b) < 6)
    n, label = cv2.connectedComponents((blue | (white_sky & (grad < 8))).astype(np.uint8))
    top = np.unique(label[:3])
    sky = np.isin(label, top[top > 0])
    sky = cv2.dilate(sky.astype(np.uint8), np.ones((3, 3))) > 0
    plant = (a < -6) & (b > 10)
    roi = np.zeros((h, w), bool)
    roi[int(0.08 * h):int(0.74 * h), int(0.10 * w):int(0.90 * w)] = True
    front = roi & ~sky & ~plant
    if front.sum() < 0.12 * h * w:
        return None
    bright = np.percentile(L[front], 90)
    wall = front & (L > 0.6 * bright)
    px, lp = lab[wall], lin[wall]
    q = np.round(px / [6, 3.5, 3.5]).astype(int)
    keys, inv, cnt = np.unique(q, axis=0, return_inverse=True, return_counts=True)
    out, used = [], np.zeros(len(px), bool)
    for _ in range(2):
        free = np.bincount(inv.ravel(), ~used, len(keys))
        centre = keys[np.argmax(free)] * np.array([6, 3.5, 3.5])
        for _ in range(4):
            near = np.linalg.norm((px - centre) / [2, 1, 1], axis=1) < 7
            centre = px[near].mean(0) if near.any() else centre
        out.append((np.median(lp[near], axis=0), near.mean()))
        used |= np.linalg.norm((px - centre) / [2, 1, 1], axis=1) < 11
        if used.mean() > 0.97:
            break
    pale = front & (np.hypot(a, b) < 14)
    if pale.sum() < 60:
        return None
    white = luminance(np.median(lin[pale & (L >= np.percentile(L[pale], 97.5))], axis=0))
    gain = WHITE / white
    first = hexcode(out[0][0] * gain)
    code = min((k for k in CENTRES if k not in "KL"), key=lambda k: np.linalg.norm((lab_of(first) - CENTRES[k]) / [1.7, 1, 1]))
    return dict(wall=first, share=round(float(out[0][1]), 3), seen=hexcode(out[0][0]), white=round(float(white), 3), guess=code,
                second=hexcode(out[1][0] * gain) if len(out) > 1 else None, cast=None if seen_cast is None else round(seen_cast, 1),
                contrast=round(float(bright - np.percentile(L[front], 10)), 1))


def fetch(download=True):
    houses = json.loads((C.HERE / "houses.json").read_text())
    out = []
    for h in houses:
        names = [n for n in pick.best(h["files"], 1) if pick.score(n) > MIN_SCORE]
        if not names:
            continue
        path = C.CACHE / "small250" / (C.key(names[0]) + ".jpg")
        if not path.exists():
            path = C.fetch(names[0], 250) if download else None
        r = path and analyse(cv2.imread(str(path)))
        if r:
            out.append(dict(cat=h["cat"], photo=names[0], group=h["group"], address=h["address"], osm=h["osm"], levels=h["levels"], tag=h["colour"], **r))
        if download and len(out) % 100 == 0:
            print(len(out), flush=True)
    RAW.write_text(json.dumps(out, ensure_ascii=False, indent=0))
    print("done", len(out), "of", len(houses), flush=True)


def sheets(cols=12, cell=(163, 146), rows_per=8, group=None):
    rows = json.loads(RAW.read_text())
    per = cols * rows_per
    for k in range(0, len(rows), per):
        part = rows[k:k + per]
        page = np.full((-(-len(part) // cols) * cell[1], cols * cell[0], 3), 255, np.uint8)
        for i, r in enumerate(part):
            im = cv2.imread(str(C.CACHE / "small250" / (C.key(r["photo"]) + ".jpg")))
            s = min((cell[0] - 4) / im.shape[1], (cell[1] - 22) / im.shape[0])
            im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            x, y = (i % cols) * cell[0], (i // cols) * cell[1]
            page[y + 19:y + 19 + im.shape[0], x:x + im.shape[1]] = im
            for j, c in enumerate((r["wall"], r["second"])):
                if c:
                    page[y + 1:y + 18, x + 62 + 40 * j:x + 100 + 40 * j] = [int(c[p:p + 2], 16) for p in (5, 3, 1)]
            cv2.putText(page, f"{k + i}{r['guess']}", (x + 1, y + 15), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (0, 0, 0), 1, cv2.LINE_AA)
        out = C.HERE / "sheets" / f"col_{k // per}.jpg"
        cv2.imwrite(str(out), page, [cv2.IMWRITE_JPEG_QUALITY, 90])
    print("sheets", -(-len(rows) // per), "of", len(rows))


if __name__ == "__main__":
    {"fetch": fetch, "analyse": lambda: fetch(False), "sheets": sheets}[sys.argv[1]]()
