"""One fixed way of drawing LiDAR relief, used for raters, report and atlas."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, zoom

import grid
from common import CELL

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def shade(z, cell, azimuths=(315, 270, 0, 45), altitude=35, exaggeration=3.0):
    """Mean of hillshades lit from several directions, 0 to 1."""
    gy, gx = np.gradient(z * exaggeration, cell)
    slope, aspect = np.arctan(np.hypot(gx, gy)), np.arctan2(-gx, gy)
    a = np.radians(altitude)
    s = [np.sin(a) * np.cos(slope) + np.cos(a) * np.sin(slope) * np.cos(np.radians(az) - aspect) for az in azimuths]
    return np.clip(np.mean(s, 0), 0, 1)


def relief_pair(z, px, cell=CELL, detail_m=12, span=0.7):
    """Two grey images of one patch: shaded relief and local height above surroundings."""
    ok = np.isfinite(z)
    base = np.nanmean(z) if ok.any() else 0
    f = np.where(ok, z - base, grid.smooth(z - base, ok, 40))
    k = px / z.shape[0]
    big = zoom(gaussian_filter(f, 0.5), k, order=3)
    mask = zoom(ok.astype("float32"), k, order=0) > 0.5
    c = cell / k
    one = shade(big, c, azimuths=(315,), exaggeration=3.0)
    many = shade(big, c)
    h = 0.6 * one + 0.4 * many
    lo, hi = np.percentile(h[mask], [1, 99]) if mask.any() else (0, 1)
    h = np.clip((h - lo) / max(hi - lo, 1e-6), 0, 1)
    local = zoom((f - grid.smooth(f, ok, detail_m)).astype("float32"), k, order=1)
    l = np.clip((local + span) / (2 * span), 0, 1)
    out = []
    for im in (h, l):
        out.append(Image.fromarray(np.where(mask, 255 * im, 0).astype("uint8")).convert("RGB"))
    return out


def scale_bar(im, metres_per_px, metres=50, colour=(255, 210, 0)):
    d = ImageDraw.Draw(im)
    w = metres / metres_per_px
    y = im.height - 12
    d.line([10, y, 10 + w, y], fill=colour, width=3)
    d.text((14, y - 18), f"{metres} m", fill=colour, font=ImageFont.truetype(FONT, 13))
    return im


def patch(survey, e, n, metres):
    """Heights of a square patch centred on a point, snapped to the grid."""
    left, top = CELL * round((e - metres / 2) / CELL), CELL * round((n + metres / 2) / CELL)
    return grid.window(survey, left, top, metres, metres)
