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
