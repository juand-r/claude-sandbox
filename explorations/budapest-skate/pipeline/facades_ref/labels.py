"""Style and wall colour of the houses on the colour sheets, read by eye, and the palettes that follow.

LABELS holds one word for each picture of the colour sheets, in order: style letter + colour letter, x = not a usable front.
The pictures of the sheets are listed in labels_photos.json.  (The sheets were drawn before the last pictures had arrived, so
their order differs from colours_list.json; the list was recovered by comparing every cell of the sheets with the thumbnails.)
Styles: e eclectic, s secession, b baroque and neoclassical town house, m modern 1920-49, c 1950s, f 1957-75, r new flats,
        o office, v villa, h small house, i industrial brick, k church, l public palace.
Colours: W white, G light grey, D dark or sooty grey, C cream, B beige, Y yellow, O ochre and orange, T brown, P pink,
         R red plaster, K red or brown brick, L yellow brick, N green, U blue.

usage: labels.py            prints the counts and writes palettes_raw.json
"""
import json
from collections import Counter, defaultdict

import cv2
import numpy as np

import colours as K
import commons as C

PHOTOS = C.HERE / "labels_photos.json"
VEIL = 0.8            # share of the darkest hundredth that is taken away as stray light
NEUTRAL = 5.0          # only pictures whose asphalt is this close to grey give a swatch
STYLE = dict(e="eclectic", s="secession", b="baroque", m="modern30", c="socreal", f="slab60", p="panel", r="new_res", o="new_office",
             v="villa", h="house", i="industrial_brick", k="church", l="palace", q="industrial_shed", z="box")
LABELS = """
eG eG eG eY eB eR eG eB eB eB eG eW  eB eB eG eB eG eT lT eB eG eG eB eB
eD eT eG eC eB eC eG eC eD x eB eB  eC x x eB eT x eC eW eC x eC eC
eC eB eB x eW eB eO eW eC lG eO vY  vG vW fB vW vW vW vW vW x x vW x
vW eB eT sG eY eG eG eG eC eO eG eT  eW eP mY x eB eR eB eB x x eC eD
eK eY eB x eO eB eD eO eD eB eG eO  eY eB eK eB eC eK eB eG eB eB eK eK
sC eC eB eT eB x eB eP eC eO eB eD  eR eP eK eC x eW eK eP x x eW eB
x x x x x x kW x x mG eG x  x x x sG eB sB sW eG eG eC mG eT
eG eC mC mB eC eB eY eB bC eB sC eC  eC eC eC eK eK sT eD eB mC x eT eC
eG eB mB bW x mB eY oO mB eB x sO  eC x mG eL oB eO sW eW sC sG sW sW
eW eB eG sG eC eR eW sC x x lB eR  oG bR x x sY x eW kP x x kK x
x x x bY x x bN x x fO x bO  fO bG bC x x bY x fC bW bG bC x
bC bP x x bP bC x fB bO x bW x  bW x bW bW bR bY bW bB x bG bW bW
fN x bP bR bN bU bR bC x bY x x  bC x bR x bW bR bC bY eC bY bW bW
bG bY bG x bY x x x x sW sY eY  sC sW sW sW sB x x fG x x x sC
x x x x x x mB eK mG x eB x  kY x x sW eW x eB eK oG x x x
x rW x oC x mC x mC mW x mG x  x x x x x eB eP mK mW x x x
eG lG x x eB eK x eB eC eW eC eC  eW eC eB eY eG eW eB eG eB x x x
eB mB x eK x eC x eB x x x eO  x eW eT sG eY x mB mB fG eW eC eC
sC mW mB mG mP eW mG bC bP x fP x  bY bW bY bR x x x x bW eO bN bC
vY sP x x eB eG vW x eY mW x sG  eW eP sO mO hW bC hC vC eY x x vY
x bR x bN bC bP bY x bR fU bY bP  x bO bC bN bO bC sC fG x eR x vC
x vG vW sB x x vW eY x eY x fG  rW x x x vB x sC vW vB x x x
bW mB mB mG iR eO vW x x x x vC  x x vW x vO sG x x lW x mC bW
cB x eT x bO bW fW fW eR x bW bC  bG bP cY bW bY bP fW bR bY eO eO cG
vW fY fU eP eR x x eP eB x mB sG  sB sB sB sB sW x sB mG eG eD eW eC
eG eB eB lB eB eB x eT x sD sW x  x sB sB x fY x x x x sG sC x
eW x sG sG eB eB eC x eB x eC sC  eC x eG eB mB eG sD sB fU x eC lB
x mB eB eW oG x mG mB mC sG eC eP  lC eG eG x x x eP x eP sW eB eG
eB eP x sO x mB eG eC eC eW sB eC  eO eC eB eC eN mB eG sC eC eD eK x
mB x x eB mB mY x eC sG oB eY eC  eC eC eB eY eB eB sB x x mC eC eB
eG eC x vG vW vY vW eP sW eY x eT  sO sO x eP x sP x eG eY eK x sT
x x x x iO sB eB sB sW eB sB eW  eW eN sB x x eP sO eY x sG sP eK
""".split()


def rows():
    """One dict for each labelled picture: label, photo, and the house it shows."""
    photos = json.loads(PHOTOS.read_text())
    house = {n: h for h in json.loads((C.HERE / "houses.json").read_text()) for n in h["files"]}
    if len(photos) != len(LABELS):
        raise ValueError("labels and pictures do not belong together")
    return [dict(label=lab, photo=n, **{k: house[n][k] for k in ("cat", "group", "address", "osm", "levels", "colour")}) for lab, n in zip(LABELS, photos)]


def clear(bgr):
    """Takes the veil of stray light and haze away: the darkest hundredth of the front (open windows, deep shadows) is nearly black in reality."""
    lin = K.to_linear(bgr[:, :, ::-1] / 255.0)
    h = len(lin)
    veil = np.percentile(lin[int(.10 * h):int(.74 * h)].reshape(-1, 3), 1, axis=0)
    return np.round(K.to_srgb(np.maximum(lin - VEIL * veil, 0))[:, :, ::-1] * 255).astype(np.uint8)


def swatch(photo, letter, path=None):
    """The one of the two wall colours of the picture that fits the class seen by eye, as sRGB hex, or None."""
    r = K.analyse(clear(cv2.imread(str(path or C.CACHE / "small250" / (C.key(photo) + ".jpg")))), balance=False)
    if r is None or r["cast"] is None or r["cast"] > NEUTRAL:
        return None
    centre = np.array(K.CENTRES[letter])
    best = min((c for c in (r["wall"], r["second"]) if c), key=lambda c: np.linalg.norm((K.lab_of(c) - centre) / [1.5, 1, 1]))
    return best if np.linalg.norm((K.lab_of(best) - centre) / [1.5, 1, 1]) < 17 else None


def main():
    seen, colours, own = Counter(), defaultdict(list), {}
    done = set()
    for r in rows():
        if r["label"] == "x" or r["photo"] in done:
            continue
        done.add(r["photo"])
        s, c = r["label"]
        seen[STYLE[s], c] += 1
        h = swatch(r["photo"], c)
        if h:
            colours[c].append((h, STYLE[s], r["cat"]))
            own[r["photo"]] = h
    out = dict(counts={}, swatches={c: v for c, v in colours.items()}, houses=own)
    for s in dict.fromkeys(k[0] for k in seen):
        n = {c: seen[s, c] for t, c in seen if t == s}
        out["counts"][s] = dict(sorted(n.items(), key=lambda t: -t[1]))
        print(f"{s:18s}{sum(n.values()):4d} ", " ".join(f"{c}{v}" for c, v in out["counts"][s].items()))
    for c, v in sorted(colours.items(), key=lambda t: -len(t[1])):
        lab = np.array([K.lab_of(h) for h, *_ in v])
        q = np.percentile(lab, [20, 50, 80], axis=0).round(0).astype(int)
        print(c, len(v), "L", q[:, 0], "a", q[:, 1], "b", q[:, 2])
    (C.HERE / "palettes_raw.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))


if __name__ == "__main__":
    main()
