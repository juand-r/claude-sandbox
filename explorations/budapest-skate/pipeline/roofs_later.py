"""The colour of every roof in the aerial photograph of 2025.  python roofs_later.py   (after roofs_look.py; about 4 minutes)

That photograph has only 2.5 m for each pixel, so it cannot tell a covering, but it tells which roofs have changed since 2016 and what stands where there was a building site.  It was taken from other places than that
of 2016, so its roofs lean another way.  How they lean is found by laying the roofs of 2016, whose places roofs_look.py knows, on the picture of 2025: each high house votes for a shift, and the houses around it
decide together (the middle of their votes).

Writes BUILD/roofs_cache/later.npz, arrays in the order of buildings.pkl:
  rgb [n, 3]     mean colour of the roof in 2025, NaN where it has fewer than PIXELS pixels
  same [n, 3]    mean colour of the same pixels in the picture of 2016 when it is made just as coarse
  count [n]      pixels that lie wholly on the roof
  lean [n, 2]    m to the east and north for each m of height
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
VOTERS = (7.0, 120.0)          # m, m2: height of the eaves and area of the houses that vote
AROUND, MANY = 450.0, 15       # m, votes: the lean of a place is the middle of its next MANY votes, none farther away than this; else it is taken as none
AGREE = 0.5                    # correlation from which a vote counts
RIM = 1.6                      # m, a pixel counts if its middle is so far inside the outline


def block(i, j, k, H, at):
    """Pictures of both years for a block, and the shift of each voter.  k: houses with their middle in it."""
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
        votes.append((h, *(at[h] + np.array([dx, -dy]) * PIXEL) / H["eave"][h]))
    return left, top, new, old, votes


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
    tree = cKDTree(H["centre"][votes[:, 0].astype(int)])
    far, near = tree.query(H["centre"], MANY, distance_upper_bound=AROUND)
    lean = np.zeros((n, 2))
    enough = np.isfinite(far).sum(1) >= 5
    v = np.vstack([votes[:, 1:], [np.nan, np.nan]])
    lean[enough] = np.nanmedian(v[near[enough]], axis=1)
    print(f"{len(votes)} votes, {enough[seen].mean():.0%} of the houses have enough of them; middle steepness {np.median(np.hypot(*lean[enough & seen].T)):.2f}; {time.time() - t:.0f} s", flush=True)
    rgb, same, count = np.full((n, 3), np.nan, np.float32), np.full((n, 3), np.nan, np.float32), np.zeros(n, np.int32)
    for w, (left, top, new, old) in blocks.items():
        for h in np.flatnonzero(seen & (where == w).all(1)):
            inner = H["poly"][h].buffer(-RIM)
            if inner.is_empty:
                continue
            means = []
            for picture, d in ((new, lean[h] * H["eave"][h]), (old, at[h])):
                e0, n0, e1, n1 = inner.bounds
                x, y = np.arange(int((e0 + d[0] - left) / PIXEL), int((e1 + d[0] - left) / PIXEL) + 1), np.arange(int((top - n1 - d[1]) / PIXEL), int((top - n0 - d[1]) / PIXEL) + 1)
                x, y = (g.ravel() for g in np.meshgrid(x, y))
                m = (x >= 0) & (y >= 0) & (x < picture.shape[1]) & (y < picture.shape[0])                       # a hall may reach out of the picture of its block
                x, y = x[m], y[m]
                m = shapely.contains_xy(inner, left + (x + 0.5) * PIXEL - d[0], top - (y + 0.5) * PIXEL - d[1])
                means.append((picture[y[m], x[m]], m.sum()))
            count[h] = min(means[0][1], means[1][1])
            if count[h] >= PIXELS:
                rgb[h], same[h] = (np.median(p, axis=0) for p, _ in means)
    np.savez_compressed(OUT, rgb=rgb, same=same, count=count, lean=lean.astype(np.float32))
    print(f"{OUT}: {(count >= PIXELS).sum()} roofs with a colour, {(count >= 12).sum()} with a dozen pixels; {time.time() - t:.0f} s")


if __name__ == "__main__":
    sys.exit(main())
