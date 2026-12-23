"""Plans of the landmarks: footprint, building parts with heights, neighbours, streets, the local axes and the places of the photographs.

plan.draw(key) -> BGR image with north at the top. build.py stores it as RAW/ref/landmarks/<key>/plan.png
Usage: plan.py <out.png> <key> [key ...]     several plans on one sheet
"""
import json
import sys
import unicodedata

import cv2
import numpy as np
import shapely

from geometry import Frame, by_id, common, near

SIZE = 900                       # pixels
EDGE = 35.0                      # metres shown around the landmark
SMALLEST = 40.0                  # metres, least width of the thing in the middle
SUB = 8                          # OpenCV: 3 bits for parts of a pixel
ROADS = ("primary", "secondary", "tertiary", "residential", "trunk", "unclassified", "living_street", "pedestrian")
GROUND, WATER, GREEN = (236, 240, 240), (235, 205, 170), (205, 232, 205)
HOUSE, HOUSE_LINE = (200, 200, 200), (160, 160, 160)
MAIN, MAIN_LINE, ALSO, ALSO_LINE = (150, 200, 250), (0, 0, 200), (180, 220, 250), (0, 120, 220)
PART_LINE, HEIGHT_TEXT = (150, 60, 0), (120, 30, 0)
ROAD, TRACK, NAME, PHOTO = (110, 150, 220), (120, 60, 60), (60, 40, 120), (160, 0, 160)


def ascii_name(text):
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


class Plan:
    def __init__(self, key):
        self.key, self.f = key, Frame(key)
        b = self.f.main.bounds
        self.half = max(b[2] - b[0], b[3] - b[1], SMALLEST) / 2 + EDGE
        self.scale = SIZE / (2 * self.half)
        self.im = np.full((SIZE, SIZE, 3), GROUND, np.uint8)
        c = self.f.origin
        self.window = shapely.box(c[0] - self.half, c[1] - self.half, c[0] + self.half, c[1] + self.half)

    def px(self, points):
        d = np.atleast_2d(np.asarray(points, float)[..., :2]) - self.f.origin
        return np.column_stack([(d[:, 0] + self.half) * self.scale, (self.half - d[:, 1]) * self.scale])

    def dot(self, geom, color, r=6):
        x, y = self.px([[geom.centroid.x, geom.centroid.y]])[0]
        cv2.circle(self.im, (int(x), int(y)), r, color, -1, cv2.LINE_AA)

    def area(self, geom, fill, line=None, width=1):
        for p in getattr(geom, "geoms", [geom]):
            if p.geom_type != "Polygon":
                continue
            rings = [np.round(self.px(r.coords) * SUB).astype(np.int32) for r in (p.exterior, *p.interiors)]
            if fill:
                cv2.fillPoly(self.im, rings, fill, cv2.LINE_AA, 3)
            if line:
                cv2.polylines(self.im, rings, True, line, width, cv2.LINE_AA, 3)

    def text(self, s, x, y, color, size=0.42, halo=True):
        if halo:
            cv2.putText(self.im, s, (int(x), int(y)), 0, size, (255, 255, 255), 3, cv2.LINE_AA)
        cv2.putText(self.im, s, (int(x), int(y)), 0, size, color, 1, cv2.LINE_AA)

    def background(self):
        areas = near("areas", self.window)
        for item in areas:
            t = item["tags"]
            if t.get("natural") == "water" or "waterway" in t:
                self.area(item["geom"], WATER)
            elif t.get("leisure") in ("park", "garden") or t.get("landuse") == "grass":
                self.area(item["geom"], GREEN)
        for item in areas:
            if "building" in item["tags"]:
                self.area(item["geom"], HOUSE, HOUSE_LINE)

    def streets(self):
        longest = {}
        for item in near("streets", self.window):
            t = item["tags"]
            wide = 2 if t.get("highway") in ROADS else 1
            for p in getattr(item["geom"], "geoms", [item["geom"]]):
                cv2.polylines(self.im, [np.round(self.px(p.coords) * SUB).astype(np.int32)], False, ROAD if "highway" in t else TRACK, wide,
                              cv2.LINE_AA, 3)
            if "highway" in t and "name" in t:
                seen = item["geom"].intersection(self.window)
                if seen.length > longest.get(t["name"], (0,))[0]:
                    longest[t["name"]] = (seen.length, seen)
        return longest

    def names(self, longest):
        for name, (_, line) in longest.items():
            p = line.interpolate(0.5, normalized=True) if line.geom_type == "LineString" else line.centroid
            x, y = self.px([[p.x, p.y]])[0]
            self.text(ascii_name(name)[:28], x - 50, y, NAME)

    def landmark(self):
        site = self.f.site
        for i in [*site.get("extra", {}).values(), *site.get("also", [])]:
            g = by_id()[i]["geom"]
            self.area(g, ALSO, ALSO_LINE, 2) if g.area else self.dot(g, ALSO_LINE)
        self.area(self.f.main, MAIN, MAIN_LINE, 2) if self.f.main.area else self.dot(self.f.main, MAIN_LINE, 7)
        for p in self.f.parts():
            self.area(p["geom"], None, PART_LINE)
            if "height" in p["tags"]:
                x, y = self.px([[p["geom"].centroid.x, p["geom"].centroid.y]])[0]
                self.text(p["tags"]["height"], x - 8, y + 4, HEIGHT_TEXT, 0.36, halo=False)

    def photographs(self):
        listing = common.RAW / "ref" / "landmarks" / self.key / "photos.json"
        for p in json.loads(listing.read_text()) if listing.exists() else []:
            if p.get("lat") and p.get("lon"):
                x, y = self.px([common.to_local(float(p["lon"]), float(p["lat"]))])[0]
                if 0 <= x < SIZE and 0 <= y < SIZE:
                    cv2.drawMarker(self.im, (int(x), int(y)), PHOTO, cv2.MARKER_TILTED_CROSS, 10, 2, cv2.LINE_AA)
                    self.text(p["file"][:2], x + 6, y - 4, PHOTO, 0.45)

    def axes(self):
        length = 70 / self.scale
        a = self.px([self.f.origin])[0]
        for vec, color, label in ((-self.f.y, (0, 0, 230), "FRONT (-y)"), (self.f.x, (0, 140, 0), "x")):
            e = self.px([self.f.origin + vec * length])[0]
            cv2.arrowedLine(self.im, tuple(int(v) for v in a), tuple(int(v) for v in e), color, 3, cv2.LINE_AA)
            self.text(label, e[0] + 4, e[1] + 4, color, 0.6)

    def frame(self):
        step = 10 if self.half < 70 else 50 if self.half < 350 else 200
        cv2.line(self.im, (20, SIZE - 20), (int(20 + step * self.scale), SIZE - 20), (0, 0, 0), 3)
        self.text("%d m" % step, 24, SIZE - 28, (0, 0, 0), 0.5)
        cv2.rectangle(self.im, (0, 0), (SIZE, 26), (40, 40, 40), -1)
        self.text("%s   e %.1f  n %.1f  front %.1f   north is up" % (self.key, *self.f.origin, self.f.front), 8, 19, (255, 255, 255), 0.55, halo=False)


def draw(key):
    p = Plan(key)
    p.background()
    longest = p.streets()
    p.landmark()
    p.names(longest)
    p.photographs()
    p.axes()
    p.frame()
    return p.im


if __name__ == "__main__":
    out, keys = sys.argv[1], sys.argv[2:]
    cols = min(3, len(keys))
    rows = -(-len(keys) // cols)
    sheet = np.full((rows * SIZE, cols * SIZE, 3), 60, np.uint8)
    for i, k in enumerate(keys):
        r, c = divmod(i, cols)
        sheet[r * SIZE:(r + 1) * SIZE, c * SIZE:(c + 1) * SIZE] = draw(k)
    cv2.imwrite(out, sheet)
