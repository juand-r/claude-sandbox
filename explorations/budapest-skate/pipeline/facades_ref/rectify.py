"""Turns a photograph of a street front into a frontal view with a metric scale.

The two vanishing points of a facade (its horizontal and its vertical lines) give the direction of the camera
against the wall. In the result every point has plane coordinates (u, v): metres divided by the distance D of the
camera from the wall, measured from the foot of the perpendicular of the camera, u to the right, v down. One known
length on the wall (the street front of the building in OpenStreetMap) gives D and with it the scale.

Because the camera position is known, the parallax of points in front of or behind the wall gives depths:
a point p metres in front of the wall appears moved away from the foot point by the factor D / (D - p).
"""
import cv2
import numpy as np

import commons as C

F35_DEFAULT = 28.0          # mm, typical phone or compact camera at its wide end
DIAG35 = 43.27              # mm, diagonal of the 24 x 36 frame
INLIER = np.radians(1.6)


def segments(gray, min_len):
    s = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD).detect(gray)[0]
    s = np.asarray(s, float).reshape(-1, 4)
    return s[np.hypot(s[:, 2] - s[:, 0], s[:, 3] - s[:, 1]) > min_len]


def _vanishing_point(seg, rng, tries=1500):
    """Point (homogeneous) where most of the segment length points to. RANSAC, then weighted least squares."""
    p, q = seg[:, :2], seg[:, 2:]
    length = np.hypot(*(q - p).T)
    d = (q - p) / length[:, None]
    m = (p + q) / 2
    lines = np.cross(np.c_[p, np.ones(len(p))], np.c_[q, np.ones(len(q))])
    lines /= np.hypot(lines[:, 0], lines[:, 1])[:, None]

    def error(v):
        t = v[:2] - v[2] * m                                    # direction from the middle to the vanishing point
        n = np.hypot(*t.T) + 1e-12
        return np.arcsin(np.clip(np.abs(d[:, 0] * t[:, 1] - d[:, 1] * t[:, 0]) / n, 0, 1))

    prob = length / length.sum()
    best, best_score = None, -1
    for _ in range(tries):
        i, j = rng.choice(len(seg), 2, p=prob, replace=False)
        v = np.cross(lines[i], lines[j])
        n = np.linalg.norm(v)
        if n < 1e-9:
            continue
        score = length[error(v / n) < INLIER].sum()
        if score > best_score:
            best, best_score = v / n, score
    for _ in range(5):
        ok = error(best) < INLIER
        w = length[ok]
        _, _, vt = np.linalg.svd(lines[ok] * w[:, None])
        best = vt[-1]
    return best, error(best) < INLIER


class Facade:
    """Rectified facade. roi = (x0, y0, x1, y1) in fractions of the picture limits where lines are looked for."""

    def __init__(self, name, roi=None, f35=None, width=C.THUMB):
        self.name = name
        path = C.fetch(name, width)
        if path is None:
            raise FileNotFoundError(f"no thumbnail of {name}")
        self.img = cv2.imread(str(path))
        h, w = self.img.shape[:2]
        self.scale = max(h, w)
        self.c = np.array([w / 2, h / 2])
        gray = cv2.cvtColor(self.img, cv2.COLOR_BGR2GRAY)
        s = segments(gray, 0.016 * self.scale)
        if roi:
            mid = (s[:, :2] + s[:, 2:]) / 2 / [w, h]
            s = s[(mid[:, 0] > roi[0]) & (mid[:, 0] < roi[2]) & (mid[:, 1] > roi[1]) & (mid[:, 1] < roi[3])]
        s = (s - np.tile(self.c, 2)) / self.scale
        ang = np.degrees(np.arctan2(s[:, 3] - s[:, 1], s[:, 2] - s[:, 0]))
        ang = (ang + 90) % 180 - 90                              # -90..90, 0 = horizontal
        rng = np.random.default_rng(0)
        vert, horz = s[np.abs(ang) > 68], s[np.abs(ang) < 40]
        self.vv, in_v = _vanishing_point(vert, rng)
        self.vh, in_h = _vanishing_point(horz, rng)
        self.support = (int(in_v.sum()), int(in_h.sum()))
        self.f_given = f35 * np.hypot(w, h) / DIAG35 / self.scale if f35 else None
        self.f_vp = self._focal()
        f_default = F35_DEFAULT * np.hypot(w, h) / DIAG35 / self.scale
        self.f = self.f_given or (self.f_vp if self.f_vp and 0.6 * f_default < self.f_vp < 3 * f_default else f_default)
        self._rotation()

    def _focal(self):
        """Focal length from the two vanishing points, None when one of them is too far away to tell."""
        a, b = self.vh, self.vv
        if abs(a[2]) < 0.12 * np.hypot(*a[:2]) or abs(b[2]) < 0.12 * np.hypot(*b[:2]):
            return None
        f2 = -(a[0] * b[0] + a[1] * b[1]) / (a[2] * b[2])
        return np.sqrt(f2) if f2 > 0 else None

    def _rotation(self):
        kinv = np.diag([1 / self.f, 1 / self.f, 1.0])
        x = kinv @ self.vh
        y = kinv @ self.vv
        x /= np.linalg.norm(x)
        y /= np.linalg.norm(y)
        x *= np.sign(x[0])
        y *= np.sign(y[1])
        self.skew = np.degrees(np.arcsin(np.clip(x @ y, -1, 1)))   # should be 0 when the focal length is right
        # make them orthogonal, sharing the error between both
        a, b = x + y, x - y
        a /= np.linalg.norm(a)
        b /= np.linalg.norm(b)
        x, y = (a + b) / np.sqrt(2), (a - b) / np.sqrt(2)
        z = np.cross(x, y)
        self.R = np.stack([x, y, z])                             # rows: facade axes in camera coordinates
        self.yaw = np.degrees(np.arctan2(z[0], z[2]))            # camera turned against the wall normal
        self.tilt = np.degrees(np.arcsin(-z[1]))

    def to_plane(self, px):
        """Pixels -> (u, v)."""
        p = (np.atleast_2d(np.asarray(px, float)) - self.c) / self.scale
        ray = np.c_[p / self.f, np.ones(len(p))] @ self.R.T
        return ray[:, :2] / ray[:, 2:]

    def to_pixel(self, uv):
        uv = np.atleast_2d(np.asarray(uv, float))
        ray = np.c_[uv, np.ones(len(uv))] @ self.R
        return ray[:, :2] / ray[:, 2:] * self.f * self.scale + self.c

    def warp(self, u0, v0, u1, v1, ppu):
        """Frontal picture of the window (u0, v0)-(u1, v1), ppu pixels per unit."""
        nx, ny = int(round((u1 - u0) * ppu)), int(round((v1 - v0) * ppu))
        gx, gy = np.meshgrid(u0 + (np.arange(nx) + 0.5) / ppu, v0 + (np.arange(ny) + 0.5) / ppu)
        p = self.to_pixel(np.c_[gx.ravel(), gy.ravel()]).astype(np.float32)
        return cv2.remap(self.img, p[:, 0].reshape(ny, nx), p[:, 1].reshape(ny, nx), cv2.INTER_AREA,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 255, 255))

    def extent(self, margin=0.0):
        """Window in (u, v) that holds the picture, cut where the view becomes too grazing."""
        h, w = self.img.shape[:2]
        gx, gy = np.meshgrid(np.linspace(0, w, 25), np.linspace(0, h, 25))
        p = (np.c_[gx.ravel(), gy.ravel()] - self.c) / self.scale
        ray = np.c_[p / self.f, np.ones(len(p))] @ self.R.T
        ray = ray[ray[:, 2] > 0.25]
        uv = ray[:, :2] / ray[:, 2:]
        lo, hi = uv.min(0) - margin, uv.max(0) + margin
        return max(lo[0], -2.2), max(lo[1], -2.2), min(hi[0], 2.2), min(hi[1], 1.0)


def grid(im, u0, v0, ppu, step, label=2, color=(255, 0, 255), offset=(0.0, 0.0), k=1.0):
    """Draws lines every step units. Labels are (coordinate - offset) * k."""
    im = im.copy()
    h, w = im.shape[:2]
    for axis, (a0, n) in enumerate(((u0, w), (v0, h))):
        i = int(np.ceil((a0 - offset[axis]) / step))
        while True:
            pos = ((i * step + offset[axis]) - a0) * ppu
            if pos > n:
                break
            p = int(round(pos))
            strong = i % 5 == 0
            layer = im[:, p:p + 1] if axis == 0 else im[p:p + 1, :]
            if layer.size:
                layer[:] = (layer * (0.35 if strong else 0.68) + np.array(color) * (0.65 if strong else 0.32)).astype(np.uint8)
            if i % label == 0:
                t = f"{i * step * k:.2f}".rstrip("0").rstrip(".") if k * step < 1 else f"{i * step * k:.0f}"
                at = (p + 2, 11) if axis == 0 else (2, p - 2)
                cv2.putText(im, t, at, cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 0), 3, cv2.LINE_AA)
                cv2.putText(im, t, at, cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 255), 1, cv2.LINE_AA)
            i += 1
    return im
