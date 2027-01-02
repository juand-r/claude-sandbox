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
STEEP_RIM = ("mansard", "dome", "onion", "round")        # from above such a roof may look flat: no contradiction
LOST = 0.01              # share of the houses that may be missing in the table: they were drawn in the map after it was made
WARM = (0.12, 340 / 360, 60 / 360)                # saturation and hues from which a colour is that of clay
# From the light of the photograph to the colour of the clean material.  All of it was measured in pictures of the game from straight above and in the photograph of the same twelve places (docs/sources/aerial.md).
EXPOSURE = 1.19                                   # asphalt is so much brighter in the game than in the photograph, mean of all carriageways of the city (roofs_look.py counts them)
LIGHT = {"slope": (1.60, 0.075), "flat": (2.23, 0.035)}         # a surface in the game, seen from above: colour * first + second (haze and the sky in its shine)
LICHEN = np.array([0.150, 0.130, 0.108])          # as in web/src/world/shaders.js
AGED = {**{k: (0.55, 0.31 * LICHEN) for k in TILED},            # what the shader makes of a clean colour: share of it that stays, and what is added: dust and lichen on tiles, the sky in grey sheets
        "metal_grey": (0.62, np.full(3, 0.080)), **{k: (0.92, np.zeros(3)) for k in ("bitumen", "glass", "grass")}, **{k: (0.88, np.zeros(3)) for k in ("metal_green", "metal_red", "concrete", "gravel")}}
DARKEST, BRIGHTEST, STEP = 0.012, 0.80, 5         # limits of a clean colour, linear; its steps in the table, 0 to 255: finer ones nobody sees, and they would only fill the pack
AFAR = (np.array([0.53, 0.52, 0.51]), 0.31 * LICHEN, 1.25)      # roofAfar() in shaders.js: what far.js does to a colour that is so many times redder than blue


def linear(screen):
    screen = np.asarray(screen, float)
    return np.where(screen > 0.04045, ((screen + 0.055) / 1.055) ** 2.4, screen / 12.92)


def to_screen(c):
    c = np.clip(c, 0, 1)
    return np.where(c > 0.0031308, 1.055 * c ** (1 / 2.4) - 0.055, c * 12.92)


def clean(light, covering, flat):
    """'#rrggbb' of the clean material that looks in the game like a roof with this colour in the photograph.  light: linear, 1 = white."""
    stays, added = AGED[covering]
    sun, haze = LIGHT["flat" if flat else "slope"]
    surface = (np.asarray(light, float) * EXPOSURE - haze) / sun
    c = np.clip((surface - added) / stays, DARKEST, BRIGHTEST)
    return "#%02x%02x%02x" % tuple(min(255, int(round(v * 255 / STEP) * STEP)) for v in to_screen(c))


def afar(screen, covering):
    """The colours [n, 3], 0 to 255, that far.js has to get so that a roof looks there as it does nearby.  screen: clean colours, covering: numbers in packlib.ROOF_MATS"""
    stays, added = np.array([AGED[m][0] for m in P.ROOF_MATS]), np.array([AGED[m][1] for m in P.ROOF_MATS])
    surface = linear(np.asarray(screen) / 255) * stays[covering][:, None] + added[covering]
    red = (surface - AFAR[1]) / AFAR[0]                          # what far.js would turn into this surface if it takes it for tiles
    grey = surface.copy()
    grey[:, 2] = np.maximum(grey[:, 2], grey[:, 0] / (AFAR[2] - 0.01))       # else it has to be so grey that far.js leaves it alone
    return 255 * to_screen(np.where((red[:, 0] > AFAR[2] * red[:, 2])[:, None], red, grey))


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
        if not self.knows(k) or not self.of("plain", k) or tag in STEEP_RIM:
            return False
        flat = self.of("flat", k)
        wrong = (flat if tag == "flat" else 1 - flat) < CONTRADICTS
        if wrong:
            self.overruled.append((self.ids[k], "roof:shape", tag, self.shape(k)))
        return bool(wrong)

    def covering(self, k, flat):
        return P.ROOF_MATS[self.of("on_flat" if flat else "on_slope", k)]

    def clean(self, k, covering, flat):
        return clean(self.of("light", k), covering, flat)

    def believes(self, k, tag):
        """Colour tag '#rrggbb' against the photograph: True if it is the word of a mapper for what the photograph shows (then the photograph knows the tone), False if it is plainly wrong, None if neither is sure."""
        warm = self.of("warm", k)
        if not np.isfinite(warm):
            return None
        share = warm if is_warm(tag) else 1 - warm
        if share > 0.5:
            return True
        if share < CONTRADICTS and self.of("plain", k):
            self.overruled.append((self.ids[k], "roof:colour", tag, "clay" if warm > 0.5 else "no clay"))
            return False
        return None
