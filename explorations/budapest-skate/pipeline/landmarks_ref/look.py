"""Look at the photographs, measure in them, and take colours from them.

  look.py sheet <out.jpg> <key> [columns]          contact sheet, numbered like the files (build.py makes one for every landmark)
  look.py ruler <out.jpg> <key>/<NN> [...]         pictures with a ruler of 0..100 % on both axes, for reading positions
  look.py measured                                 print the heights that follow from measured.txt
measured.txt: one line per photograph that was measured
  key | NN | x0 x1 metres | ground y | what = y ; what = y ...        (or "y y0 y1 metres" when a height is known)
All positions are percent of the picture width (x) or height (y, from the top). x0..x1 is a length in the picture that is known in metres
(mostly the width of the facade from OpenStreetMap). A height is (ground y - y) in the same scale. This is right for a wall seen square on
from some distance; things that stand further back than the wall come out too low, things in front too high.
colours.txt: key | part | NN | x | y | size          median colour of a square patch, size in percent of the width
"""
import sys

import cv2
import numpy as np

import facts
from geometry import common

REF = common.RAW / "ref" / "landmarks"
CELL = (480, 340)                # contact sheet
RULER = 1000                     # width of a picture with rulers


def read(key, number):
    im = cv2.imread(str(REF / key / ("%s.jpg" % number)))
    if im is None:
        raise FileNotFoundError(REF / key / ("%s.jpg" % number))
    return im


def label(im, text, x, y, size=0.9, color=(0, 255, 255)):
    cv2.putText(im, text, (x, y), 0, size, (0, 0, 0), 5, cv2.LINE_AA)
    cv2.putText(im, text, (x, y), 0, size, color, 2, cv2.LINE_AA)


def sheet(key, cols=4):
    files = sorted((REF / key).glob("[0-9][0-9].jpg"))
    w, h = CELL
    out = np.full((-(-len(files) // cols) * h, cols * w, 3), 30, np.uint8)
    for i, path in enumerate(files):
        im = cv2.imread(str(path))
        s = min((w - 6) / im.shape[1], (h - 6) / im.shape[0])
        im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        y, x = i // cols * h + 3, i % cols * w + 3
        out[y:y + im.shape[0], x:x + im.shape[1]] = im
        label(out, path.stem, x + 4, y + 26)
    return out


def ruler(key, number):
    im = read(key, number)
    im = cv2.resize(im, None, fx=RULER / im.shape[1], fy=RULER / im.shape[1], interpolation=cv2.INTER_AREA)
    h, w = im.shape[:2]
    for p in range(0, 101, 2):
        strong = p % 10 == 0
        for a, b in (((int(w * p / 100), 0), (int(w * p / 100), 18 if strong else 7)), ((0, int(h * p / 100)), (18 if strong else 7, int(h * p / 100))),
                     ((w - 1, int(h * p / 100)), (w - (18 if strong else 7), int(h * p / 100)))):
            cv2.line(im, a, b, (0, 255, 255) if strong else (255, 255, 255), 2 if strong else 1)
        if strong:
            label(im, str(p), int(w * p / 100) + 2, 34, 0.45)
            label(im, str(p), 20, int(h * p / 100) + 5, 0.45)
            cv2.line(im, (0, int(h * p / 100)), (w, int(h * p / 100)), (0, 255, 255), 1)
            cv2.line(im, (int(w * p / 100), 0), (int(w * p / 100), h), (0, 255, 255), 1)
    label(im, "%s/%s" % (key, number), 60, h - 10, 0.7)
    return im


def pairs(images, cols=2):
    """Pictures of different height in columns."""
    columns = [[] for _ in range(min(cols, len(images)))]
    for im in images:
        min(columns, key=lambda c: sum(i.shape[0] for i in c)).append(im)
    stacks = [np.vstack(c) for c in columns]
    h = max(s.shape[0] for s in stacks)
    return np.hstack([np.vstack([s, np.full((h - s.shape[0], s.shape[1], 3), 30, np.uint8)]) for s in stacks])


def measured():
    """key -> [{"what", "value", "source": ["P"], "picture"}]"""
    out = {}
    for line in facts.lines("measured.txt"):
        key, number, scale, ground, items = facts.cells(line)
        im = read(key, number)
        aspect = im.shape[0] / im.shape[1]
        upright = scale.startswith("y")
        a, b, metres = facts.numbers(scale.lstrip("y ").strip())
        per_unit = metres / (b - a) * (1 if upright else aspect)       # metres for one percent of the picture height
        for item in items.split(";"):
            what, y = item.rsplit("=", 1)
            out.setdefault(key, []).append({"what": what.strip(), "value": round((float(ground) - float(y)) * per_unit, 1), "source": ["P"],
                                            "picture": number + ".jpg"})
    return out


def colours():
    """key -> [{"part", "colour": "#rrggbb", "picture"}]"""
    out = {}
    for line in facts.lines("colours.txt"):
        key, part, number, x, y, size = facts.cells(line)
        im = read(key, number)
        h, w = im.shape[:2]
        half = max(1, int(w * float(size) / 200))
        cx, cy = int(w * float(x) / 100), int(h * float(y) / 100)
        patch = im[max(0, cy - half):cy + half + 1, max(0, cx - half):cx + half + 1].reshape(-1, 3)
        b, g, r = np.median(patch, 0).astype(int)
        out.setdefault(key, []).append({"part": part, "colour": "#%02x%02x%02x" % (r, g, b), "picture": number + ".jpg"})
    return out


if __name__ == "__main__":
    command, path, args = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None, sys.argv[3:]
    if command == "sheet":
        cv2.imwrite(path, sheet(args[0], *(int(a) for a in args[1:2])), [cv2.IMWRITE_JPEG_QUALITY, 85])
    elif command == "ruler":
        cv2.imwrite(path, pairs([ruler(*a.split("/")) for a in args]), [cv2.IMWRITE_JPEG_QUALITY, 88])
    elif command == "measured":
        for key, items in measured().items():
            print(key, "; ".join("%.1f %s" % (i["value"], i["what"]) for i in items))
    else:
        raise SystemExit(__doc__)
