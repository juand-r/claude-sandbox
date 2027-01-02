"""The colour of every roof in the aerial photograph of 2025.  python roofs_later.py   (after roofs_look.py; about 4 minutes)

That photograph has only 2.5 m for each pixel, so it cannot tell a covering, but it tells which roofs have changed since 2016 and what stands where there was a building site.  It was taken from other places than that
of 2016, so its roofs lean another way, and its ground lies some metres beside that of 2016 (about one pixel to the north west).  Both are found by laying the roofs of 2016, whose places
roofs_look.py knows, on the picture of 2025: each house votes for a shift, and a straight line through the votes around a place tells how the shift grows with the height there.

Writes BUILD/roofs_cache/later.npz, arrays in the order of buildings.pkl:
  rgb [n, 3]     mean colour of the roof in 2025, NaN where it has fewer than PIXELS pixels
  same [n, 3]    mean colour of the same pixels in the picture of 2016 when it is made just as coarse
  count [n]      pixels that lie wholly on the roof; 0 where there is no picture of 2025
  at [n, 2]      m, from the outline to the edge of the roof in 2025 (east, north)
"""
import sys
import time

import cv2
import numpy as np
import shapely
from scipy.spatial import cKDTree

import ortho
import packlib as P
import roofs_lean as L
import roofs_look as K

OUT = L.CACHE / "later.npz"
PIXEL, YEAR, MARGIN = ortho.COARSE, 2025, 60.0
PIXELS = 4                     # fewest pixels for a colour; what is decided with it asks for more (roofs_seen.py)
REACH = 5                      # pixels, farthest shift between the two pictures
VOTERS = (2.5, 120.0)          # m, m2: height of the eaves and area of the houses that vote
AGREE = 0.5                    # correlation from which a vote counts
AROUND, MANY, FEW = 450.0, 25, 5                 # m, votes: the next MANY votes around a house decide, none farther away than this; with fewer than FEW the middle of the whole city counts
LEANS, STRAY = 0.15, 1.5       # usual lean (m for each m of height) and usual fault of a vote (m)
RIM = 2.5                      # m, a pixel counts if its middle is so far inside the outline: a roof may stand about one pixel from where it is looked for


def block(i, j, k, H, at):
    """Pictures of both years for a block, and the votes: [(house, m to the east and north from its place in the picture of 2016 to that in the picture of 2025)].  k: houses with their middle in it."""
    left, top = i * L.BLOCK - MARGIN, (j + 1) * L.BLOCK + MARGIN
    size = round((L.BLOCK + 2 * MARGIN) / PIXEL) * PIXEL
    new, old = (ortho.crop(left, top - size, left + size, top, PIXEL, y) for y in (YEAR, L.YEAR))
    votes = []
    a, b = (cv2.GaussianBlur(x, (0, 0), 0.6).astype(np.float32) for x in (old, new))
    for h in k[(H["eave"][k] > VOTERS[0]) & (H["area"][k] > VOTERS[1]) & ~np.isnan(at[k, 0])]:
        e0, n0, e1, n1 = H["poly"][h].bounds
        c0, c1 = (int(np.floor((e - left) / PIXEL)) + s for e, s in ((e0 + at[h, 0], -1), (e1 + at[h, 0], 2)))
        r0, r1 = (int(np.floor((top - n) / PIXEL)) + s for n, s in ((n1 + at[h, 1], -1), (n0 + at[h, 1], 2)))
        if min(c0, r0) < REACH or max(c1, r1) > new.shape[0] - REACH:
            continue
        m = cv2.matchTemplate(b[r0 - REACH:r1 + REACH, c0 - REACH:c1 + REACH], a[r0:r1, c0:c1], cv2.TM_CCOEFF_NORMED)
        y, x = np.unravel_index(m.argmax(), m.shape)
        if m[y, x] < AGREE or x in (0, 2 * REACH) or y in (0, 2 * REACH):
            continue
        fine = lambda v: (v[0] - v[2]) / (2 * (v[0] - 2 * v[1] + v[2]) - 1e-9)                                  # top of the parabola through three neighbours
        dx, dy = x + fine(m[y, x - 1:x + 2]) - REACH, y + fine(m[y - 1:y + 2, x]) - REACH
        votes.append((h, dx * PIXEL, -dy * PIXEL))
    return left, top, new, old, votes


def places(H, at, lean, votes):
    """Where each roof stands in 2025: m from its outline [n, 2].  at, lean: its place in 2016 and the lean of that photograph there."""
    who, eave = votes[:, 0].astype(int), H["eave"]
    shift = votes[:, 1:] + lean[who] * eave[who][:, None]                          # from where the house stands on the ground, without the fault of its outline
    far, near = cKDTree(H["centre"][who]).query(H["centre"], MANY, distance_upper_bound=AROUND)
    there = np.isfinite(far)
    near = np.where(there, near, 0)
    h, v = eave[who][near], shift[near]                                            # [n, MANY], [n, MANY, 2]
    weight = there.astype(float)
    for _ in range(4):                                                             # a vote far from the line counts less the next time
        a, b, c = weight.sum(1) + 1e-9, (weight * h).sum(1), (weight * h * h).sum(1) + (STRAY / LEANS) ** 2
        y, z = (weight[:, :, None] * v).sum(1), ((weight * h)[:, :, None] * v).sum(1)
        det = (a * c - b * b)[:, None]
        ground, slope = (c[:, None] * y - b[:, None] * z) / det, (a[:, None] * z - b[:, None] * y) / det
        gap = np.linalg.norm(v - ground[:, None] - slope[:, None] * h[:, :, None], axis=2)
        weight = there / (1 + (gap / STRAY) ** 2)
    line = ground + slope * eave[:, None]
    few = there.sum(1) < FEW
    line[few] = np.median(shift, axis=0)
    off = shift - line[who]
    own = np.linalg.norm(off, axis=1) < 4 * STRAY                                  # a house that votes stands where it was found itself
    line[who[own]] = shift[own]
    print(f"the ground of {YEAR} lies {np.median(ground[~few], axis=0).round(1)} m beside that of {L.YEAR}, middle lean {np.median(np.hypot(*slope[~few].T)):.2f}; "
          f"{(~few).mean():.0%} of the houses have enough votes around them, half of the votes are less than {np.median(np.linalg.norm(off, axis=1)):.1f} m from the line", flush=True)
    return at - lean * eave[:, None] + line


def main():
    t = time.time()
    H = K.houses()
    H["area"] = shapely.area(H["poly"])
    n = len(H["poly"])
    at = np.full((n, 2), np.nan)
    for f in sorted(K.OUT.glob("*.npz")):
        with np.load(f) as z:
            at[z["house"]] = z["at"]
    where = np.floor(H["centre"] / L.BLOCK).astype(int)
    seen = ~np.isnan(at[:, 0])
    print(f"{seen.sum()} of {n} houses have a place in the picture of {L.YEAR}", flush=True)
    blocks, votes = {}, []
    for w in sorted(set(map(tuple, where[seen].tolist()))):
        k = np.flatnonzero(seen & (where == w).all(1))
        *blocks[w], v = block(*w, k, H, at)
        votes += v
    votes = np.array(votes)
    with np.load(L.OUT) as z:
        now = places(H, at, z["lean"], votes)
    print(f"{len(votes)} votes; {time.time() - t:.0f} s", flush=True)
    rgb, same, count = np.full((n, 3), np.nan, np.float32), np.full((n, 3), np.nan, np.float32), np.zeros(n, np.int32)
    for w, (left, top, new, old) in blocks.items():
        for h in np.flatnonzero(seen & (where == w).all(1)):
            inner = H["poly"][h].buffer(-RIM) if H["area"][h] > PIXELS * PIXEL ** 2 else None
            if inner is None or inner.is_empty:
                continue
            means = []
            for picture, d in ((new, now[h]), (old, at[h])):
                e0, n0, e1, n1 = inner.bounds
                x, y = np.arange(int((e0 + d[0] - left) / PIXEL), int((e1 + d[0] - left) / PIXEL) + 1), np.arange(int((top - n1 - d[1]) / PIXEL), int((top - n0 - d[1]) / PIXEL) + 1)
                x, y = (g.ravel() for g in np.meshgrid(x, y))
                m = (x >= 0) & (y >= 0) & (x < picture.shape[1]) & (y < picture.shape[0])                       # a hall may reach out of the picture of its block
                x, y = x[m], y[m]
                m = shapely.contains_xy(inner, left + (x + 0.5) * PIXEL - d[0], top - (y + 0.5) * PIXEL - d[1])
                pixels = picture[y[m], x[m]]
                pixels = pixels[pixels.any(1)]                                                                  # black: no picture
                means.append((pixels, len(pixels)))
            count[h] = min(means[0][1], means[1][1])
            if count[h] >= PIXELS:
                rgb[h], same[h] = (np.median(p, axis=0) for p, _ in means)
    np.savez_compressed(OUT, rgb=rgb, same=same, count=count, at=now.astype(np.float32))
    print(f"{OUT}: {(count >= PIXELS).sum()} roofs with a colour, {(count >= 12).sum()} with a dozen pixels; {time.time() - t:.0f} s")


if __name__ == "__main__":
    sys.exit(main())
