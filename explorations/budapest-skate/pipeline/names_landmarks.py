"""Signs on landmark models.  The houses that a model stands for have no walls in the region files, so the model itself is asked where a sign can hang.

    of(house)                                        name of the model that stands for a house, or None
    face = Face(house, e, n, direction, ground)      the model seen from the street before a place on the outline of the old house
    face.room(w, h, low, high)                       flat place for a sign of this size: (metres along the wall from the place, height of its middle above the ground, how far the model stands out there)

"""
import functools
import json

import numpy as np

import common
import container
from landmark_colours import SOLID
from landmark_light import light_bytes
from names_walls import light

AHEAD, BEHIND = 6.0, 5.0                                            # metres before and behind the outline of the old house in which the wall of the model is looked for
SIDE, TALL = 5.0, 7.5                                               # metres to each side of the place, and above the ground, that are looked at
STEP = 0.2                                                          # metres between two places at which the model is measured
GLASS = -1.0                                                        # tone of a window
ROUGH = 0.45                                                        # metres that the model may stand out and back behind one sign
ASIDE, UNEVEN, OFF, ON_GLASS = 1.0, 4.0, 0.5, 1.5                   # what a place costs: for each metre from the true place, for each metre of unevenness, for each metre above the lowest height, if a window lies behind all of it


@functools.lru_cache(1)
def models():
    """Id of a house in OpenStreetMap -> name of the model that stands for it"""
    out = {}
    for f in sorted((common.DATA / "landmarks").glob("*.json")):
        d = json.loads(f.read_text())
        out |= {i: f.stem for i in d["place"]["replaces"]} if "place" in d else {}
    return out


def of(house):
    """Name of the model that stands for a house or for the building of which it is a part, None if there is none."""
    return models().get(house) or models().get(house.split("/")[0])


@functools.lru_cache(4)
def triangles(name):
    """-> [faces, 3, (e, n, altitude)] of the two finest levels of a model, the ones that are seen near the camera; [faces]: how bright its colour is, GLASS for windows"""
    meta, a = container.read((common.DATA / "landmarks" / name).with_suffix(".bin"))
    p, turn, out, tone = meta["place"], np.radians(meta["place"]["yaw"]), [], []
    bright = np.array([light(m["color"]) if m["kind"] == SOLID else GLASS for m in meta["palette"]])
    for level in "01":
        v = a["v" + level][:, :3].astype(float) * meta["unit"]
        e, n = p["x"] + v[:, 0] * np.cos(turn) + v[:, 2] * np.sin(turn), -(p["z"] - v[:, 0] * np.sin(turn) + v[:, 2] * np.cos(turn))          # as in in_landmarks.placed()
        faces = a["i" + level].reshape(-1, 3)
        out.append(np.column_stack([e, n, p["y"] + v[:, 1]])[faces])
        tone.append(bright[light_bytes(a["v" + level])[faces[:, 0], 0]])
    return np.concatenate(out), np.concatenate(tone)


def front(t, tone, us, zs):
    """-> how far the foremost face stands out at each place [len(zs), len(us)], NaN: nothing; its tone.  t: triangles as (along the wall, height, out of it)"""
    out, seen = np.full((len(zs), len(us)), np.nan), np.full((len(zs), len(us)), np.nan)
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    size = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    t, tone = t[np.abs(size) > 1e-6], tone[np.abs(size) > 1e-6]
    size, (a, b, c) = size[np.abs(size) > 1e-6], (t[:, k] for k in range(3))
    for i, z in enumerate(zs):
        at = (t[..., 1].min(1) <= z) & (t[..., 1].max(1) >= z)
        A, B, C, S = a[at], b[at], c[at], size[at]
        p = ((B[:, 1] - C[:, 1])[:, None] * (us - C[:, 0][:, None]) + ((C[:, 0] - B[:, 0]) * (z - C[:, 1]))[:, None]) / S[:, None]
        q = ((C[:, 1] - A[:, 1])[:, None] * (us - C[:, 0][:, None]) + ((A[:, 0] - C[:, 0]) * (z - C[:, 1]))[:, None]) / S[:, None]
        d = np.where((p >= -1e-6) & (q >= -1e-6) & (p + q <= 1 + 1e-6), p * A[:, 2][:, None] + q * B[:, 2][:, None] + (1 - p - q) * C[:, 2][:, None], -np.inf)
        if len(d):
            best = d.max(0)
            out[i], seen[i] = (np.where(np.isfinite(best), v, np.nan) for v in (best, tone[at][d.argmax(0)]))
    return out, seen


class Face:
    def __init__(self, house, e, n, direction, ground):
        """e, n: place on the outline of the old house; direction: compass bearing out of it; ground: altitude of the pavement before it"""
        r = np.radians(direction)
        self.normal, self.t = np.array([np.sin(r), np.cos(r)]), np.array([-np.cos(r), np.sin(r)])          # to the right of somebody who looks at the wall
        self.a, self.length = np.array([e, n]) - self.t * SIDE, 2 * SIDE
        self.ground, self.middle = ground, SIDE
        t, tone = triangles(of(house))
        t = t - np.array([e, n, ground])
        t = np.stack([t[..., :2] @ self.t + SIDE, t[..., 2], t[..., :2] @ self.normal], -1)
        near = (t[..., 0].max(1) > 0) & (t[..., 0].min(1) < self.length) & (t[..., 1].max(1) > 0.5) & (t[..., 1].min(1) < TALL) & (t[..., 2].max(1) > -BEHIND) & (t[..., 2].min(1) < AHEAD)
        self.us, self.zs = np.arange(STEP / 2, self.length, STEP), np.arange(0.6, TALL, STEP)
        self.depth, self.tone = front(t[near], tone[near], self.us, self.zs)

    def point(self, u, out=0.0):
        return self.a + self.t * u + self.normal * out

    def room(self, w, h, low, high, taken=()):
        """Flattest place for a sign w x h whose lower edge is between low and high, as near as possible to the true place -> (u, height of its middle, metres that it stands out of the old outline, unevenness, brightness of
        the wall there), None if there is none.  taken: [(u, height, w, h)] of the signs that hang here already"""
        best = None
        k, m = max(1, round(w / STEP)), max(1, round(h / STEP))
        for j in range(len(self.zs) - m + 1):
            z = self.zs[j] - STEP / 2
            if not low <= z <= high:
                continue
            for i in range(len(self.us) - k + 1):
                u, d = self.us[i] - STEP / 2 + w / 2, self.depth[j:j + m, i:i + k]
                if any(abs(u - b[0]) < (w + b[2]) / 2 + 0.05 and abs(z + h / 2 - b[1]) < (h + b[3]) / 2 + 0.05 for b in taken) or np.isnan(d).any():
                    continue
                uneven, tone = d.max() - d.min(), self.tone[j:j + m, i:i + k]
                cost = ASIDE * abs(u - self.middle) + UNEVEN * uneven + OFF * (z - low) + ON_GLASS * (tone == GLASS).mean()
                if uneven <= ROUGH and (best is None or cost < best[0]):
                    best = cost, u, z + h / 2, float(d.max()), float(uneven), float(np.maximum(tone, 0).mean())
        return best and best[1:]
