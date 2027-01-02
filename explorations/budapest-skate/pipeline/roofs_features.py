"""What a program can tell about a roof from its pixels: brightness, tint, evenness, how the brightness goes with the slope, and its colour.  Read by roofs_seen.py.

features() reads the blocks that roofs_look.py writes and gives one row for each house in the order of buildings.pkl, NaN for houses without pixels.  Colours are made neutral first: in the photographs of 2016 a grey
thing is bluish green, the more so the darker it is.  What has to be added to red and blue was read from the asphalt of carriageways and the flat roofs of panel blocks in all photographs (TINT).  The light does not differ
between the photographs by more than the roofs differ among themselves, so there is no correction for each photograph.
"""
import numpy as np

import landmark_colours as C
import roofs_look as K

SUN = np.array([np.sin(np.radians(145)), np.cos(np.radians(145))])     # east, north: where the light came from, measured with the two sides of gabled roofs; 127 to 160 degrees in the single photographs
TINT = {0: ([0, 60, 93, 112, 124, 135, 149, 158, 170, 187, 255], [22, 21, 19, 17, 14, 12.5, 9, 6.5, 5, 3, 0]),             # channel: its value, what has to be added to it
        2: ([0, 110, 130, 150, 160, 170, 190, 255], [-6, -5, -3, -2, 0, 3, 3, 0])}
GREY = np.array([0.30, 0.55, 0.15])
COLOURED, GREENISH, WHITE = 9.0, 7.0, (82.0, 12.0)             # chroma (CIELAB) from which a pixel is warm, green or blue; lightness and chroma of white
KINDS = ("warm", "green", "blue", "white", "grey")
TRIM = 0.1                                                     # share of the darkest and of the lightest pixels that does not count for the colour: windows, chimneys, glints
TWO, APART = 0.30, 10.0                                        # a roof has two coverings if the second kind of pixels has this share and another tint (distance in a and b of CIELAB); less is one covering in sun and shade
BRIGHTNESS, EVEN = ("L10", "L50", "L90"), ("sL", "sa", "sb")


def neutral(rgb):
    """Colours of the photograph of 2016 [..., 3], 0 to 255, without its bluish green."""
    out = rgb.astype(np.float32)
    for channel, (at, add) in TINT.items():
        out[..., channel] += np.interp(rgb[..., channel], at, add)
    return np.clip(out, 0, 255)


def kinds(lab):
    """Which of KINDS each pixel is."""
    chroma, hue = np.hypot(lab[:, 1], lab[:, 2]), np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
    warm = (chroma > COLOURED) & ((hue < 85) | (hue > 335))
    green, blue = (chroma > GREENISH) & (hue > 110) & (hue < 215), (chroma > GREENISH) & (hue >= 215) & (hue <= 310)
    white = (lab[:, 0] > WHITE[0]) & (chroma <= WHITE[1])
    return np.select([warm, green, blue, white], [0, 1, 2, 3], 4)


def quantile(value, own, first, count, q):
    """Quantile of the values of each house; own: its number for each value, first: where its values begin once they are in order."""
    order = np.lexsort((value, own))
    out = np.full(len(count), np.nan)
    some = count > 0
    out[some] = value[order][(first[:-1] + q * np.maximum(count - 1, 0)).astype(int)[some]]
    return out


def middle_colour(light, lightness, own, n):
    """Mean colour of each house [n, 3] without its darkest and its lightest pixels, linear; NaN without pixels."""
    count = np.bincount(own, minlength=n)
    first = np.r_[0, np.cumsum(count)]
    low, high = quantile(lightness, own, first, count, TRIM), quantile(lightness, own, first, count, 1 - TRIM)
    k = (lightness >= low[own]) & (lightness <= high[own])
    weight = np.bincount(own[k], minlength=n)
    mean = np.stack([np.bincount(own[k], light[k, i], n) / np.maximum(weight, 1) for i in range(3)], 1)
    mean[weight == 0] = np.nan
    return mean


def colours(light, lab, kind, own, n):
    """shares [n, 3] of the warm, the green and the other pixels; colours [n, 4, 3] of these three and of all together, linear; whether the roof has two coverings [n].  light: linear colour of the pixels."""
    group = np.select([kind == 0, kind == 1], [0, 1], 2)
    shares, tint = np.zeros((n, 3)), np.zeros((n, 3, 2))
    np.add.at(shares, (own, group), 1)
    np.add.at(tint, (own, group), lab[:, 1:])
    tint /= np.maximum(shares, 1)[:, :, None]
    shares /= np.maximum(shares.sum(1, keepdims=True), 1)
    second, first = np.argsort(shares, 1)[:, 1:].T
    rows = np.arange(n)
    two = (shares[rows, second] > TWO) & (np.linalg.norm(tint[rows, first] - tint[rows, second], axis=1) > APART)
    parts = [group == i for i in range(3)] + [np.ones(len(own), bool)]
    return shares, np.stack([middle_colour(light[k], lab[k, 0], own[k], n) for k in parts], 1), two


def block(r):
    """Features of the houses of one block.  r: what roofs_look.look() gives."""
    n, first = len(r["house"]), r["first"]
    everyone, plain = np.repeat(np.arange(n), np.diff(first)), ~r["odd"]
    own = everyone[plain]
    light = C.to_linear(neutral(r["rgb"][plain]) / 255)
    lab = C.lab(light)
    count = np.bincount(own, minlength=n)
    first, size = np.r_[0, np.cumsum(count)], np.maximum(count, 1)
    mean = lambda v: np.bincount(own, v, n) / size
    f = {"pixels": count}
    for name, i in (("sL", 0), ("sa", 1), ("sb", 2)):
        f[name] = np.sqrt(np.maximum(mean(lab[:, i] ** 2) - mean(lab[:, i]) ** 2, 0))
    for name, i, q in (("L10", 0, .1), ("L50", 0, .5), ("L90", 0, .9), ("a50", 1, .5), ("b50", 2, .5)):
        f[name] = quantile(lab[:, i], own, first, count, q)
    kind = kinds(lab)
    for i, name in enumerate(KINDS):
        f[name] = mean((kind == i).astype(float))

    grey = r["rgb"][plain] @ GREY
    middle = mean(grey)
    bright = grey / np.maximum(middle[own], 1) - 1              # against the mean of the roof
    for form in ("gable", "hip"):
        normal = r[form][plain] / 127.0
        to_sun = normal @ SUN
        m = mean(to_sun)
        spread = mean(to_sun ** 2) - m ** 2
        both = mean(to_sun * bright)
        some = spread > 1e-3
        f[form + "_gain"] = np.where(some, both / np.maximum(spread, 1e-3), np.nan)                                                        # brightness for each unit of slope to the sun
        f[form + "_fits"] = np.where(some, both / np.sqrt(np.maximum(spread * mean(bright ** 2), 1e-9)), np.nan)                          # correlation of the two
        f[form + "_turn"] = spread
    visible, whole, leaves, shadow = r["count"].T
    f.update(seen=visible / np.maximum(whole, 1), leaves=leaves / np.maximum(visible, 1), shadow=shadow / np.maximum(visible, 1), rough=r["rough"] / np.maximum(middle, 20), fit=r["fit"])
    f["shares"], f["colours"], f["two"] = colours(light, lab, kind, own, n)
    f.update(small(r["small"] @ GREY, r["angle"], middle))
    return f


def small(grey, angle, middle):
    """How the brightness changes along and across the house.  grey [n, 10, 8]: the small picture, its first axis along the house; it is turned so that the sunny side comes last."""
    u, v = (np.column_stack(a) @ SUN for a in ((np.cos(angle), np.sin(angle)), (-np.sin(angle), np.cos(angle))))
    g = np.where((u < 0)[:, None, None], grey[:, ::-1], grey)
    g = np.where((v < 0)[:, None, None], g[:, :, ::-1], g)
    g = np.ma.masked_equal(g, 0) / np.maximum(middle, 1)[:, None, None] - 1
    part = lambda a: a.reshape(len(grey), -1).mean(1).filled(np.nan)
    along, rows, columns = g.mean(2), g.std(1).mean(1).filled(np.nan), g.std(2).mean(1).filled(np.nan)
    return {"across": part(g[:, :, 4:]) - part(g[:, :, :4]), "along": part(g[:, 5:]) - part(g[:, :5]), "middle": part(g[:, 3:7, 4:]) - part(g[:, 3:7, :4]), "sunny_end": part(along[:, 8:]) - part(along[:, 3:7]),
            "dark_end": part(along[:, :2]) - part(along[:, 3:7]), "uneven": g.reshape(len(grey), -1).std(1).filled(np.nan), "uneven_along": rows, "uneven_across": columns}


def features(n, angle):
    """Dict of arrays over all n houses.  angle [n]: direction of the longer axis of each, radians from the east to the north."""
    out = {}
    files = sorted(K.OUT.glob("*.npz"))
    if not files:
        raise SystemExit(f"{K.OUT} is empty: run roofs_lean.py and roofs_look.py first")
    for path in files:
        with np.load(path) as z:
            r = {k: z[k] for k in ("house", "first", "rgb", "odd", "gable", "hip", "count", "rough", "fit", "small")}
        if not len(r["house"]):
            continue
        for name, v in block({**r, "angle": angle[r["house"]]}).items():
            if name not in out:
                out[name] = np.zeros(n, bool) if v.dtype == bool else np.full((n, *v.shape[1:]), 0 if name == "pixels" else np.nan, np.float32)
            out[name][r["house"]] = v
    return out
