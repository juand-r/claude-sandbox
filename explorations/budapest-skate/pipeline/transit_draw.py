"""Small map canvas for preview pictures (OpenCV, sub-pixel anti-aliased lines)."""
import cv2
import numpy as np

SHIFT = 4  # OpenCV takes coordinates as integers with this many fractional bits


class Canvas:
    """A picture of the square or rectangle (e0, n0) - (e1, n1), north up, `res` metres per pixel."""

    def __init__(self, e0, n0, e1, n1, res, background=(255, 255, 255)):
        self.e0, self.n1, self.res = e0, n1, res
        self.w, self.h = int(round((e1 - e0) / res)), int(round((n1 - n0) / res))
        self.img = np.full((self.h, self.w, 3), background, np.uint8)

    def _px(self, xy):
        xy = np.atleast_2d(np.asarray(xy, float))
        p = np.column_stack(((xy[:, 0] - self.e0) / self.res - 0.5, (self.n1 - xy[:, 1]) / self.res - 0.5))
        return np.round(p * (1 << SHIFT)).astype(np.int32)

    def line(self, xy, color, width=1):
        p = self._px(xy)
        cv2.polylines(self.img, [p.reshape(-1, 1, 2)], False, _bgr(color), width, cv2.LINE_AA, SHIFT)

    def polygon(self, xy, color):
        cv2.fillPoly(self.img, [self._px(xy).reshape(-1, 1, 2)], _bgr(color), cv2.LINE_AA, SHIFT)

    def dot(self, p, color, radius=3, width=-1):
        x, y = self._px(p)[0]
        cv2.circle(self.img, (int(x), int(y)), int(radius * (1 << SHIFT)), _bgr(color), width, cv2.LINE_AA, SHIFT)

    def text(self, p, text, color=(0, 0, 0), size=0.45, halo=True):
        """Text with ASCII letters only: OpenCV fonts have no accents."""
        x, y = (self._px(p)[0] >> SHIFT).tolist()
        self.label(x + 4, y - 4, text, color, size, halo)

    def label(self, x, y, text, color=(0, 0, 0), size=0.45, halo=True):
        text = ascii_name(text)
        if halo:
            cv2.putText(self.img, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, (255, 255, 255), 3, cv2.LINE_AA)
        cv2.putText(self.img, text, (x, y), cv2.FONT_HERSHEY_SIMPLEX, size, _bgr(color), 1, cv2.LINE_AA)

    def save(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        if not cv2.imwrite(str(path), self.img):
            raise OSError(f"cannot write {path}")


def _bgr(color):
    if isinstance(color, str):
        c = color.lstrip("#")
        color = tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    return int(color[2]), int(color[1]), int(color[0])


def ascii_name(text):
    return text.translate(str.maketrans("áéíóöőúüűÁÉÍÓÖŐÚÜŰ❆→", "aeiooouuuAEIOOOUUU*>"))
