"""Top view pictures of the placed objects, for checking by eye. See main() for the named places."""
import colorsys
import sys

import cv2
import numpy as np
import shapely

import common as C
import objects_osm as O

PREVIEW = C.BUILD / "preview"

GREEN = {"park", "garden", "grass", "meadow", "village_green", "flowerbed", "recreation_ground", "cemetery", "pitch",
         "playground", "grassland", "scrub", "allotments", "dog_park"}


class Canvas:
    """Picture of a rectangle in local metres, drawn with BGR colours."""

    def __init__(self, e0, n0, e1, n1, scale):
        self.e0, self.n1, self.s = e0, n1, scale
        self.box = shapely.box(e0, n0, e1, n1)
        self.img = np.full((int((n1 - n0) * scale), int((e1 - e0) * scale), 3), 238, np.uint8)

    def px(self, xy):
        xy = np.asarray(xy, float).reshape(-1, 2)
        return np.round(np.column_stack([(xy[:, 0] - self.e0), (self.n1 - xy[:, 1])]) * self.s * 16).astype(np.int32)

    def polygon(self, g, color, outline=None):
        for p in getattr(g, "geoms", [g]):
            if p.geom_type != "Polygon" or p.is_empty:
                continue
            rings = [self.px(p.exterior.coords)] + [self.px(r.coords) for r in p.interiors]
            cv2.fillPoly(self.img, rings, color, cv2.LINE_AA, 4)
            if outline:
                cv2.polylines(self.img, rings, True, outline, 1, cv2.LINE_AA, 4)

    def line(self, xy, color, width=1):
        cv2.polylines(self.img, [self.px(xy)], False, color, max(1, int(round(width))), cv2.LINE_AA, 4)

    def disc(self, e, n, r, color, fill=True, alpha=None):
        c = self.px([(e, n)])[0]
        cv2.circle(self.img, (int(c[0]), int(c[1])), int(r * self.s * 16), color, -1 if fill else 1, cv2.LINE_AA, 4)

    def text(self, e, n, s, color=(0, 0, 0), size=0.4):
        c = self.px([(e, n)])[0] // 16
        cv2.putText(self.img, s, (int(c[0]), int(c[1])), cv2.FONT_HERSHEY_SIMPLEX, size, color, 1, cv2.LINE_AA)

    def save(self, name):
        PREVIEW.mkdir(parents=True, exist_ok=True)
        path = PREVIEW / name
        cv2.imwrite(str(path), self.img)
        print(path, self.img.shape)


def base_map(cv, roads=None):
    """Greens, water, carriageways and houses from OSM."""
    areas = O.load("areas")
    geoms = np.array([a[1] for a in areas])
    hit = [areas[i] for i in shapely.STRtree(geoms).query(cv.box, predicate="intersects")]
    for _, g, t in sorted(hit, key=lambda a: -a[1].area):
        kinds = {t.get("landuse"), t.get("leisure"), t.get("natural")}
        if kinds & GREEN:
            cv.polygon(g, (208, 235, 215))
        if kinds & {"forest", "wood"}:
            cv.polygon(g, (190, 222, 195))
        if "water" in kinds or t.get("waterway") == "riverbank":
            cv.polygon(g, (235, 205, 170))
    if roads is not None:
        for g in roads:
            if g.intersects(cv.box):
                cv.polygon(g, (252, 252, 252), (170, 170, 170))
    for _, g, t in hit:
        if t.get("building", "no") != "no":
            cv.polygon(g, (185, 190, 200), (130, 135, 145))
    return cv


def species_color(code):
    r, g, b = colorsys.hsv_to_rgb((code * 0.618) % 1, 0.75, 0.75)
    return int(b * 255), int(g * 255), int(r * 255)


if __name__ == "__main__":
    sys.exit("used by the other objects scripts")
