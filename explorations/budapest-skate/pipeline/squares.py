"""Famous squares with a paving of their own.  The map only says "sett" or "paving stones" there.

This table says where such a paving lies; pack_ground.py cuts the outlines into the mesh and gives the areas inside the look of the square (ground_look.py).  What the paving looks like is
written in web/src/world/paving.js: a pattern in metres in the frame of the square, computed in the shader of the ground, so it costs no texture and no triangle.

The frame has its origin at a place in the city and a front, like that of a landmark (docs/LANDMARK_KIT.md): somebody who looks at the building has x growing to his right; y grows away from the
building, towards him.

Two kinds of source.  Places and distances: the aerial photograph of the state of 2016, 40 cm a pixel (docs/sources/aerial.md).  What the stones look like: photographs from the ground, the
newest that show it, looked at and put into words; paths under raw/ref/landmarks, or titles on Wikimedia Commons.

  basilica   st_stephens_basilica/09, 02 (the circles before the stairs: three small ones with eight discs round a large one with twelve; red stone, travertine, grey granite, stars in black and
             red, dark setts of 10 cm between them).  Aerial: all pale lines are double, 1.25 m apart; a line across every 11.25 m, a round slab between two; a double arc of 18.3 m round the circles
  bastion    fishermans_bastion/04 (2012: rings of dark and pale slabs round a bed, their edges stepped like a stair because no slab is cut; a pale ring outside)
  trinity    fishermans_bastion/10, 14, matthias_church/03, finance_ministry/06 (dark setts of about 20 cm in straight courses).  Aerial: pale ring of 15.5 m round the statue of St Stephen with four
             pale lines to it, ring of 11.6 m round the Trinity column, pale line round the church with a half round before the door
  nyugati    nyugati_station/01 (2024: beige slabs, 40 cm wide, their length towards the station; grey stripes in the same direction, 2.3 m wide and about 7.4 m apart, one narrow dark one)
  kossuth    parliament/04 (2021: dark grey stone before the main entrance, small beige paving beside it).  Aerial: the dark field is 62 m wide, a panel of pale stone on each side of it
  castle     buda_castle/06, 07 (dark setts in straight courses in the courts)
  heroes     aerial, line by line: dark granite with pale lines of 60 cm: double spirals along the axis, a Greek key beside them, rectangles in rows of 8.94 m to the sides
  vorosmarty "Saturday afternoon in Budapest (52756124490)", "(52755961469)" (2023), "Valasztas 2026 (218)": paved anew after 2016.  Slabs of several sizes in courses, beige and grey, dark ones in
             clusters; a pale band round the garden with the monument (its oval follows the beds of the map), dark slabs without right angles inside
  vaci       "Budapest, house 8 Vaci utca" (2024), "Vaci utca, Kristof ter felol nezve" (2019): 5.6 m of pale washed slabs laid askew, an iron drain on each side, red-brown pavers to the walls
  deak       "Deak Ferenc utca 2020-03-24 17-24-49", "The streets of Budapest (52755167202)" (2023), "Budapest, the Deak Ferenc utca, photo 2" (2024): pale granite, dark frames of 3.2 x 4.6 m
             every 6.85 m, between them dark bars that reach to one side and to the other in turn, two drains 6.4 m apart
  zrinyi     "Zrinyi utca 2020-03-24 18-02-31", "Budapest Aug 2023 09 36 06 637000": carpets of small dark setts 4.9 m wide, framed in travertine and granite every 5.85 m, dark slabs to the walls
  herzl      dohany_synagogue/01 (2023, from above): red clinker with pale lines, two arcs round the corner of the museum
  szell      "Budapest, the Szell Kalman ter, fountain and house 28 Varfok utca" (2024), "Valasztas 2026 (276)": pale grey slabs in courses.  Aerial: white lines across the square, red patches
  kalvin     "Kalvin szobor a Kalvin teren" (2018): grey-brown slabs of 60 x 30 cm
  ferenciek  "Valasztas 2026 (84)": large slabs without right angles, beige and grey
  marc15     "Valasztas 2026 (237)", "Budapest, house 4 Marcius ter 15" (2024): large pale slabs in courses
  liszt      "Liszt memorial" (2016): dark grey square slabs of 30 cm laid askew
  jnador     "2025-05-20 Budapest V. Statue of Archduke Joseph" (2025): pale slabs in fields between lighter bands
  Erzsebet ter  "Erzsebet Platz, SzabadRet Fest, Tor" (2024) and the aerial photograph: ways of pale stone between the lawns.  In 2026 the park is a building site; the game shows the finished state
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
HEROES, POET, VACI, DEAK, ZRINYI = (2839.66, 1898.18), (789.5, -155.0), (895.57, -346.14), (948.9, -110.24), (779.23, 285.78)      # on the axis of the square; monument; on the axes of the streets
MUSEUM, FOUNTAIN, PALATINE = (1514.5, -233.5), (-1187.8, 1015.6), (752.6, 13.0)      # corner of the museum at the synagogue; fountains


def street(at, front, half, y0, y1):
    """A stretch of a street: half its width, from y0 to y1 along its axis"""
    return turned(at, front, [(-half, y0), (half, y0), (half, y1), (-half, y1)])


PEDESTRIAN = ("plaza", "sidewalk", "path")
SQUARES = [                                                        # where two overlap the later one counts
    Square("trinity", CHURCH, 248.5, [(-520, 398), (-470, 384), (-372, 384), (-364, 440), (-402, 470), (-424, 500), (-404, 556), (-460, 556), (-436, 497), (-480, 478), (-520, 480)], ("setts", "sidewalk"), ("sett",)),
    Square("bastion", BED, 69.0, circle(*BED, RING), ("setts",)),
    Square("basilica", BASILICA, 261.5, turned(BASILICA, 261.5, [(-34, 56), (34, 56), (34, 152), (-34, 152)]), ("plaza",)),
    Square("nyugati", STATION, 229.5, [(1140, 1366), (1184, 1370), (1236, 1342), (1240, 1312), (1205, 1286), (1190, 1290), (1190, 1320), (1140, 1340)], ("plaza",)),
    Square("kossuth", HOUSE, 96.4, turned(HOUSE, 96.4, [(-112, 40), (112, 40), (112, 124), (-112, 124)]), ("plaza",)),
    Square("sett_dark", None, None, [(-190, -258), (-110, -140), (-20, -140), (30, -276), (-40, -330), (-140, -290)], ("setts", "road"), ("sett",)),
    Square("heroes", HEROES, 225.35, street(HEROES, 225.35, 62, -76, 72), ("plaza",)),
    Square("vorosmarty", POET, 238.6, [(728, -55), (795, -55), (822, -168), (812, -200), (800, -212), (770, -205), (722, -120)], ("plaza",)),
    Square("deak", DEAK, 238.62, street(DEAK, 238.62, 8, -66, 122)),
    Square("vaci", VACI, 331.84, street(VACI, 331.84, 7, -22, 158), ("plaza", "sidewalk")),
    Square("zrinyi", ZRINYI, 261.69, street(ZRINYI, 261.69, 8, -110, 150), ("plaza", "sidewalk")),
    Square("herzl", MUSEUM, 222.0, [(1462, -225), (1500, -222), (1524, -228), (1538, -262), (1500, -256), (1462, -244)], ("plaza", "sidewalk")),
    Square("szell", FOUNTAIN, 126.7, [(-1262, 1052), (-1100, 1052), (-1100, 1036), (-1155, 948), (-1225, 938), (-1250, 1000)], PEDESTRIAN),
    *[Square("tartan", None, None, a, PEDESTRIAN) for a in (      # red patches between the beds
        [(-1191.1, 1006.7), (-1188.9, 999.4), (-1187.8, 995.6), (-1182.2, 995.0), (-1184.4, 989.4), (-1190.5, 992.8), (-1198.9, 998.3), (-1197.2, 1006.1)], [(-1174.4, 992.8), (-1168.3, 991.7), (-1175.6, 985.6), (-1179.4, 987.2)])],
    *[Square("brick", None, None, a, PEDESTRIAN) for a in (       # and red-brown ones
        [(-1172.8, 1038.3), (-1165.6, 1039.4), (-1163.3, 1031.7), (-1174.4, 1031.1)], [(-1216.7, 1022.8), (-1210.5, 1019.4), (-1215.5, 1013.3), (-1217.8, 1016.1)], [(-1158.9, 983.9), (-1151.1, 988.3), (-1148.9, 982.8), (-1156.1, 975.6), (-1160.0, 979.4)])],
    Square("kalvin", (1610.0, -985.0), 124.0, [(1540, -1000), (1545, -960), (1590, -880), (1650, -880), (1655, -935), (1645, -990), (1575, -1020)], PEDESTRIAN),
    Square("ferenciek", (1207.6, -578.2), 145.6, [(1160, -530), (1200, -512), (1215, -545), (1260, -615), (1250, -632), (1230, -625), (1205, -600), (1190, -585), (1160, -548)], PEDESTRIAN),
    Square("marc15", (800.0, -570.0), 149.0, [(770, -560), (790, -558), (862, -540), (880, -545), (900, -600), (900, -625), (870, -650), (840, -620), (790, -590)], PEDESTRIAN),
    Square("liszt", (1700.0, -700.0), 142.0, [(1672, -742), (1690, -742), (1790, -635), (1770, -600), (1715, -660), (1668, -725)], PEDESTRIAN),
    Square("jnador", PALATINE, 171.0, [(722, 70), (766, 74), (782, -26), (737, -34)], ("plaza",)),
    Square("stone", None, None, [(862, 108), (985, 112), (1070, 112), (1070, 10), (1000, 6), (985, -14), (880, -44)], PEDESTRIAN),      # Erzsebet ter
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
