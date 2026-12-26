"""Famous squares with a paving of their own.  The map only says "sett" or "paving stones" there.

This table says where such a paving lies; pack_ground.py cuts the outlines into the mesh and gives the areas inside the look of the square (ground_look.py).  What the paving looks like is
written in web/src/world/paving.js: a pattern in metres in the frame of the square, computed in the shader of the ground, so it costs no texture and no triangle.

The frame has its origin at a place in the city and a front, like that of a landmark (docs/LANDMARK_KIT.md): somebody who looks at the building has x growing to his right; y grows away from the
building, towards him.

What was seen on which photograph (paths under raw/ref/landmarks; top views were made from the pictures marked with *, with the horizon and circles of the picture as the only measures, so
lengths are good to about 10 percent):

  basilica   st_stephens_basilica/09* (the circles before the stairs: three small ones with eight discs round a large one with twelve; red stone, travertine, grey granite, stars in black and red,
             dark setts of 10 cm between them) and 02* (the rest of the square: two pale bands beside the axis, a pale line across about every 10.5 m, a round slab between two lines)
  bastion    fishermans_bastion/04* (2012: rings of dark and pale slabs round a bed, their edges stepped like a stair because no slab is cut; a pale ring outside)
  trinity    fishermans_bastion/10*, 14, matthias_church/03, finance_ministry/06 (dark setts of about 20 cm in straight courses; a pale ring 13 m from the statue of St Stephen with four pale
             lines to it and small setts inside; a narrower pale ring round the Trinity column)
  nyugati    nyugati_station/01* (2024: beige slabs, 40 cm wide, their length towards the station; grey stripes in the same direction, 2.3 m wide and about 7.4 m apart, one narrow dark one)
  kossuth    parliament/04 (2021: dark grey stone before the main entrance, about as wide as the middle of the building, small beige paving beside it)
  castle     buda_castle/06, 07 (dark setts in straight courses in the courts)

Not known, therefore as the map has them: Vorosmarty ter, Vaci utca, Deak Ferenc ter, Erzsebet ter, Zrinyi utca.  No photograph at hand shows their ground.
"""
from dataclasses import dataclass

import numpy as np
import shapely


@dataclass
class Square:
    look: str                                                       # name in ground_look.LOOKS
    at: tuple                                                       # origin of the frame: metres east and north of the centre of the city; None: an ordinary look, laid along the area
    front: float                                                    # compass direction in which the building looks
    area: list                                                      # outline, metres east and north
    classes: tuple = ("plaza", "sidewalk", "setts")                 # ground that takes the look; roads, lawns and stairs keep theirs
    surfaces: tuple = None                                          # words of the map that take it, None: all

    @property
    def outline(self):
        return shapely.Polygon(self.area)

    def takes(self, cls, word):
        return cls in self.classes and (not self.surfaces or word in self.surfaces)


def circle(e, n, r):
    return [(e + r * np.cos(a), n + r * np.sin(a)) for a in np.radians(np.arange(0, 360, 7.5))]


def turned(at, front, corners):
    """Corners (x, y) in the frame of a square -> (east, north)"""
    s, c = np.sin(np.radians(front)), np.cos(np.radians(front))
    return [(at[0] - x * c + y * s, at[1] + x * s + y * c) for x, y in corners]


CHURCH, BASILICA, STATION, HOUSE = (-445.26, 456.27), (1041.50, 323.87), (1310.67, 1408.33), (431.10, 1019.76)      # origins of the models in pipeline/landmarks
BED = (-438.0, 525.5)                                              # bed in the middle of the square north of Matthias Church
RING = 14.9                                                        # metres to the outer edge of the pale ring round it
SQUARES = [                                                        # where two overlap the later one counts
    Square("trinity", CHURCH, 248.5, [(-520, 398), (-470, 384), (-372, 384), (-364, 440), (-402, 470), (-424, 500), (-404, 556), (-460, 556), (-436, 497), (-480, 478), (-520, 480)], ("setts", "sidewalk"), ("sett",)),
    Square("bastion", BED, 69.0, circle(*BED, RING), ("setts",)),
    Square("basilica", BASILICA, 261.5, turned(BASILICA, 261.5, [(-34, 56), (34, 56), (34, 152), (-34, 152)]), ("plaza",)),
    Square("nyugati", STATION, 229.5, [(1140, 1366), (1184, 1370), (1236, 1342), (1240, 1312), (1205, 1286), (1190, 1290), (1190, 1320), (1140, 1340)], ("plaza",)),
    Square("kossuth", HOUSE, 96.4, turned(HOUSE, 96.4, [(-112, 40), (112, 40), (112, 124), (-112, 124)]), ("plaza",)),
    Square("sett_dark", None, None, [(-190, -258), (-110, -140), (-20, -140), (30, -276), (-40, -330), (-140, -290)], ("setts", "road"), ("sett",)),
]


def frame(look):
    """-> (at, front) of a look that has a frame, else None"""
    return next(((s.at, s.front) for s in SQUARES if s.look == look and s.at), None)


def near(box):
    return [s for s in SQUARES if s.outline.intersects(box)]


def lay(squares, points, classes, surfaces, looks, number):
    """Gives the areas (a point inside each, name of the class, word of the map) that lie on a square its look.  Changes looks -> True for each area whose pattern hangs on the frame of a square"""
    framed = np.zeros(len(looks), bool)
    for s in squares:
        on = shapely.contains_xy(s.outline, points[:, 0], points[:, 1])
        on[on] = [s.takes(c, w) for c, w in zip(classes[on], surfaces[on])]
        looks[on] = number[s.look]
        framed[on] = s.at is not None
    return framed
