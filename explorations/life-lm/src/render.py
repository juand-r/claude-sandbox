"""Images of the machine.

The machine runs along the NE diagonal, so pictures use the rotated coordinates u = (x - y)/2
(to the right) and v = (x + y)/2 (down). Two kinds of picture:
  * overview(): the whole machine downsampled, live cells as density, gliders highlighted;
  * cells_image(): an unrotated window at cell resolution (each cell a square of `px` pixels).
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BG = (12, 14, 20)
STATIC = (90, 100, 120)
GLIDER = (255, 196, 70)
TEXT = (230, 232, 238)


def coords_of(p):
    c = p.coords()
    return np.asarray(c, dtype=np.int64).reshape(-1, 2)


def uv_box(c, pad=40):
    u = (c[:, 0] - c[:, 1]) / 2
    v = (c[:, 0] + c[:, 1]) / 2
    return u.min() - pad, u.max() + pad, v.min() - pad, v.max() + pad


def overview(c, box, width, moving=None, gamma=0.5):
    """Downsampled picture in (u, v). c: (n, 2) live cells. moving: optional (k, 2) cells that belong
    to gliders, drawn on top in GLIDER colour as 2x2-pixel dots. Returns a PIL image."""
    u0, u1, v0, v1 = box
    s = (u1 - u0) / width                       # diagonal steps per pixel
    height = int(np.ceil((v1 - v0) / s))
    img = np.zeros((height, width, 3), dtype=np.float32)
    img[:] = BG
    if len(c):
        u = (c[:, 0] - c[:, 1]) / 2
        v = (c[:, 0] + c[:, 1]) / 2
        iu = np.clip(((u - u0) / s).astype(int), 0, width - 1)
        iv = np.clip(((v - v0) / s).astype(int), 0, height - 1)
        dens = np.zeros((height, width), dtype=np.float32)
        np.add.at(dens, (iv, iu), 1.0)
        a = np.clip(dens / max(1.0, s * s * 0.25), 0, 1) ** gamma
        img = img * (1 - a[..., None]) + np.array(STATIC, dtype=np.float32) * a[..., None]
    if moving is not None and len(moving):
        u = (moving[:, 0] - moving[:, 1]) / 2
        v = (moving[:, 0] + moving[:, 1]) / 2
        iu = np.clip(((u - u0) / s).astype(int), 0, width - 2)
        iv = np.clip(((v - v0) / s).astype(int), 0, height - 2)
        for du in (0, 1):
            for dv in (0, 1):
                img[iv + dv, iu + du] = GLIDER
    return Image.fromarray(img.astype(np.uint8))


def cell_keys(c):
    """(n, 2) int array -> int64 keys, for fast set operations with numpy."""
    c = np.asarray(c, dtype=np.int64)
    return (c[:, 0] + (1 << 31)) * (1 << 32) + (c[:, 1] + (1 << 31))


class Overview:
    """Whole-machine picture in (u, v) with a fixed static layer and gliders drawn on top.
    static: (n, 2) cells of the machine at rest; box: (u0, u1, v0, v1); width in pixels."""

    def __init__(s, static, box, width, full=6.0, gamma=0.5):
        s.box, s.width = box, width
        u0, u1, v0, v1 = box
        s.scale = (u1 - u0) / width
        s.height = int(np.ceil((v1 - v0) / s.scale))
        s.static_keys = np.unique(cell_keys(static))
        iu, iv = s._pix(static)
        dens = np.zeros((s.height, width), dtype=np.float32)
        np.add.at(dens, (iv, iu), 1.0)
        a = np.clip(dens / full, 0, 1) ** gamma
        base = np.empty((s.height, width, 3), dtype=np.float32)
        base[:] = BG
        s.base = base * (1 - a[..., None]) + np.array(STATIC, np.float32) * a[..., None]

    def _pix(s, c):
        c = np.asarray(c, dtype=np.int64)
        u = (c[:, 0] - c[:, 1]) / 2
        v = (c[:, 0] + c[:, 1]) / 2
        iu = np.clip(((u - s.box[0]) / s.scale).astype(int), 0, s.width - 1)
        iv = np.clip(((v - s.box[2]) / s.scale).astype(int), 0, s.height - 1)
        return iu, iv

    def moving(s, c):
        """Cells of c that are not static cells of the machine at rest (gliders, parts in action)."""
        c = np.asarray(c, dtype=np.int64)
        return c[~np.isin(cell_keys(c), s.static_keys)]

    def frame(s, c, dot=2):
        img = s.base.copy()
        mv = s.moving(c)
        if len(mv):
            iu, iv = s._pix(mv)
            for du in range(dot):
                for dv in range(dot):
                    img[np.clip(iv + dv, 0, s.height - 1), np.clip(iu + du, 0, s.width - 1)] = GLIDER
        return Image.fromarray(img.astype(np.uint8)), len(mv)


def cells_image(c, x0, y0, w, h, px=3, moving=None):
    """Unrotated window [x0, x0+w) x [y0, y0+h) at px pixels per cell."""
    img = np.zeros((h * px, w * px, 3), dtype=np.uint8)
    img[:] = BG
    def put(cc, col):
        if cc is None or len(cc) == 0:
            return
        m = (cc[:, 0] >= x0) & (cc[:, 0] < x0 + w) & (cc[:, 1] >= y0) & (cc[:, 1] < y0 + h)
        for x, y in cc[m]:
            X, Y = (x - x0) * px, (y - y0) * px
            img[Y:Y + px - (px > 2), X:X + px - (px > 2)] = col
    put(c, STATIC)
    put(moving, GLIDER)
    return Image.fromarray(img)


def font(size):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',
              '/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf'):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()
