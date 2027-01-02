"""What the aerial photographs say about each roof, as buildings.py asks for it.  The table is BUILD/roofs_seen.npz, made by roofs_seen.py.

A tag of the map wins against the photograph, unless the photograph plainly contradicts it; what was overruled is kept in Seen.overruled, and buildings.py writes it to BUILD/roofs_overruled.tsv.
"""
import colorsys

import numpy as np

import packlib as P
from buildings_roof import TILED

TABLE = P.BUILD / "roofs_seen.npz"
STEPS = """python buildings.py first      forms, coverings and colours are drawn from the shares of each style (only once: the next three need outlines and heights)
python roofs_lean.py           where the roofs stand in the aerial photograph of 2016
python roofs_look.py           their pixels
python roofs_later.py          their colours in 2025
python roofs_seen.py           makes the table
python buildings.py from assemble"""
CONTRADICTS = 0.05       # a tag is plainly wrong if the photograph gives it less than this: likelihood of its form, share of the pixels with its colour
LOST = 0.01              # share of the houses that may be missing in the table: they were drawn in the map after it was made
WARM = (0.12, 340 / 360, 60 / 360)                # saturation and hues from which a colour is that of clay
# From the light of the photograph to the colour of the clean material.  Measured in pictures of the game from straight above (docs/sources/aerial.md): first to the brightness that the game shows for the same asphalt,
# then back through sun, sky and haze to the colour of the surface, then back through what the shader of the roofs adds: a surface is the first share of its clean colour and the second share of dust.
EXPOSURE, SUNLIGHT, HAZE = 1.12, 1.9, np.array([0.034, 0.050, 0.057])
LICHEN = np.array([0.150, 0.130, 0.108])
AGED = {**{k: (0.53, 0.31) for k in TILED}, **{k: (1.0, 0.0) for k in ("metal_green", "metal_grey", "metal_red", "bitumen", "gravel", "concrete", "grass", "glass")}}
DARKEST, BRIGHTEST, STEP = 0.012, 0.80, 5         # limits of a clean colour, linear; its steps in the table, 0 to 255: finer ones nobody sees, and they would only fill the pack


def clean(light, covering):
    """'#rrggbb' of the clean material that looks in the game like a roof with this colour in the photograph.  light: linear, 1 = white."""
    own, dust = AGED[covering]
    surface = (np.asarray(light, float) * EXPOSURE - HAZE) / SUNLIGHT
    c = np.clip((surface - dust * LICHEN) / own, DARKEST, BRIGHTEST)
    screen = np.where(c > 0.0031308, 1.055 * c ** (1 / 2.4) - 0.055, c * 12.92)
    return "#%02x%02x%02x" % tuple(min(255, int(round(v * 255 / STEP) * STEP)) for v in screen)


def is_warm(text):
    """Is '#rrggbb' the colour of clay?"""
    h, s, _ = colorsys.rgb_to_hsv(*(int(text[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    return s > WARM[0] and (h > WARM[1] or h < WARM[2])


class Seen:
    def __init__(self, ids):
        if not TABLE.exists():
            raise SystemExit(f"{TABLE} is missing.  It holds what the aerial photographs show: which roofs are flat, what covers them, in which colour.  Without it every roof would be drawn by chance.  Make it with\n\n{STEPS}\n")
        with np.load(TABLE) as z:
            t = {k: z[k] for k in z.files}
        row = {i: k for k, i in enumerate(t.pop("id").tolist())}
        at = np.array([row.get(i, -1) for i in ids])
        lost = (at < 0).sum()
        if lost > LOST * len(ids):
            raise SystemExit(f"{TABLE} does not know {lost} of {len(ids)} houses: it was made for another map.  Make it again with\n\n{STEPS}\n")
        if lost:
            print(f"{lost} houses are not in {TABLE.name}: they were drawn in the map after it was made.  Their roofs are drawn by chance")
        self.ids, self.at, self.table, self.overruled = ids, at, t, []

    def of(self, name, k):
        return self.table[name][self.at[k]]

    def knows(self, k):
        return self.at[k] >= 0 and self.of("source", k) > 0

    def shape(self, k):
        """flat, gabled, hipped ..., or pitched if it is not sure how the roof slopes."""
        return "flat" if self.of("flat", k) > 0.5 else str(self.of("shape", k)) or "pitched"

    def contradicts_shape(self, k, tag):
        """Does the photograph plainly show that a roof is flat, or is not, against the tag?"""
        if not self.knows(k) or not self.of("plain", k):
            return False
        flat = self.of("flat", k)
        wrong = (flat if tag == "flat" else 1 - flat) < CONTRADICTS
        if wrong:
            self.overruled.append((self.ids[k], "roof:shape", tag, self.shape(k)))
        return bool(wrong)

    def covering(self, k, flat):
        return P.ROOF_MATS[self.of("on_flat" if flat else "on_slope", k)]

    def clean(self, k, covering):
        return clean(self.of("light", k), covering)

    def believes(self, k, tag):
        """Colour tag '#rrggbb' against the photograph: True if it is the word of a mapper for what the photograph shows (then the photograph knows the tone), False if it is plainly wrong, None if neither is sure."""
        warm = self.of("warm", k)
        if not np.isfinite(warm):
            return None
        share = warm if is_warm(tag) else 1 - warm
        if share > 0.5:
            return True
        if share < CONTRADICTS and self.of("plain", k):
            self.overruled.append((self.ids[k], "roof:colour", tag, "clay" if warm > 0.5 else self.clean(k, "bitumen")))
            return False
        return None
