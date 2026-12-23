"""From a string of phonemes to movements.

Every phoneme owns a small motor plan, and nothing else is stored:
  T  where each articulator should go (two positions: beginning and end; equal unless the sound glides)
  W  how strongly the phoneme insists on each articulator (log scale). A phoneme that does not care
     lets its neighbours decide: this is what makes neighbouring sounds overlap (coarticulation)
  D  timing: how much earlier or later the mouth, and separately the vocal folds, start and stop
The position of an articulator is the average of the targets of nearby phonemes, weighted by insistence and
closeness in time, then smoothed by the inertia of the body.
"""
import json
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "engine"), os.path.join(HERE, "..", "listener")]
import voice as v                                                      # noqa: E402
from ears import PHONES, PID                                           # noqa: E402

NA = 12                      # 11 mouth articulators + vocal folds
GLO = 11
P = len(PHONES)
GLIDING = ["AY", "AW", "OY", "EY", "OW", "CH", "JH"]                   # sounds made of two parts
VOWELS = ["AA", "AE", "AH", "AO", "AW", "AX", "AY", "EH", "ER", "EY", "IH", "IY", "OW", "OY", "UH", "UW"]
REST = np.array([.25, .5, .5, .6, .42, .5, .35, .26, .3, .5, 0, .55], np.float32)   # posture of silence
# how fast the pull of a phoneme fades outside its own time span, per articulator (seconds)
FADE = np.array([.030, .024, .024, .016, .016, .030, .016, .024, .022, .050, .016, .012], np.float32)
SIGMA = 1.7                  # inertia: width of the smoothing, in frames of 5 ms


class Plans:
    def __init__(self):
        self.T = np.tile(REST, (P, 2, 1)).astype(np.float32)
        self.T[1:, :, GLO] = 0.3
        self.W = np.zeros((P, NA), np.float32)
        self.D = np.zeros((P, 4), np.float32)
        self.W[0] = -2.5
        self.W[0, GLO] = 0.0

    def copy(self):
        q = Plans(); q.T, q.W, q.D = self.T.copy(), self.W.copy(), self.D.copy(); return q

    def save(self, path, **info):
        json.dump(dict(phones=PHONES, T=np.round(self.T, 4).tolist(), W=np.round(self.W, 3).tolist(),
                       D=np.round(self.D, 4).tolist(), info=info), open(path, "w"))

    @staticmethod
    def load(path):
        d = json.load(open(path)); q = Plans(); assert d["phones"] == PHONES
        q.T, q.W, q.D = (np.array(d[k], np.float32) for k in "TWD"); return q


# ---- one phoneme's plan as a flat vector, for the search
def pack(pl, p):
    parts = [pl.T[p, 0], pl.W[p] / 3.0, pl.D[p] / 0.05]
    if PHONES[p] in GLIDING:
        parts.insert(1, pl.T[p, 1])
    return np.concatenate(parts).astype(np.float64)


def unpack(vecs, p):
    """[C, dim] -> T [C,2,NA], W [C,NA], D [C,4]"""
    vecs = np.atleast_2d(vecs)
    two = PHONES[p] in GLIDING
    T1 = np.clip(vecs[:, :NA], -0.05, 1.05)
    T2 = np.clip(vecs[:, NA:2 * NA], -0.05, 1.05) if two else T1
    k = 2 * NA if two else NA
    return np.stack([T1, T2], 1), np.clip(vecs[:, k:k + NA], -1.2, 1.2) * 3.0, np.clip(vecs[:, k + NA:k + NA + 4], -1.2, 1.2) * 0.05


_r = np.arange(-6, 7)
_KER = np.exp(-_r ** 2 / (2 * SIGMA ** 2)); _KER /= _KER.sum()


def smooth(x, axis):
    x = np.moveaxis(x, axis, -1)
    pad = np.concatenate([np.repeat(x[..., :1], 6, -1), x, np.repeat(x[..., -1:], 6, -1)], -1)
    out = sum(_KER[j] * pad[..., j:j + x.shape[-1]] for j in range(13))
    return np.moveaxis(out, -1, axis)


def movements(T, W, D, bounds, frames):
    """T [C,S,2,NA], W [C,S,NA], D [C,S,4], bounds [S+1] seconds -> positions [C, frames, NA]"""
    t = (np.arange(frames) + 0.5) / v.FPS
    on, off = bounds[:-1], bounds[1:]
    dur = off - on
    a_on = on[None] + D[:, :, 0]; a_off = np.maximum(off[None] + D[:, :, 1], a_on + 0.01)
    g_on = on[None] + D[:, :, 2]; g_off = np.maximum(off[None] + D[:, :, 3], g_on + 0.01)
    out_m = np.maximum(0, np.maximum(a_on[:, :, None] - t, t - a_off[:, :, None]))           # C,S,F
    out_g = np.maximum(0, np.maximum(g_on[:, :, None] - t, t - g_off[:, :, None]))
    ramp = np.clip(((t[None] - on[:, None]) / dur[:, None] - 0.3) / 0.45, 0, 1); ramp = ramp * ramp * (3 - 2 * ramp)   # S,F
    x = np.empty((len(T), frames, NA), np.float32)
    ew = np.exp(W)
    for a in range(NA):
        w = ew[:, :, a, None] * np.exp(-(out_g if a == GLO else out_m) / FADE[a]) + 1e-9
        tgt = T[:, :, 0, a, None] + (T[:, :, 1, a] - T[:, :, 0, a])[:, :, None] * ramp[None]
        x[:, :, a] = (w * tgt).sum(1) / w.sum(1)
    return smooth(x, 1)


def breath(bounds, phones, frames, level=8.0):
    """Lung pressure: rises just before the voice is needed, falls after the last sound, dips in pauses."""
    t = (np.arange(frames) + 0.5) / v.FPS
    p = np.zeros(frames)
    for i, q in enumerate(phones):
        if q != 0:
            on, off = bounds[i] - 0.03, bounds[i + 1] + 0.02
            p = np.maximum(p, np.clip(1 - np.maximum(on - t, t - off) / 0.07, 0, 1))
    p = np.clip(p, 0, 1)
    return smooth(level * p * p * (3 - 2 * p), 0).astype(np.float32)


def controls(pl, phones, bounds, f0, level=8.0, p=None, vecs=None):
    """phones [S], bounds [S+1]; f0: Hz, scalar or per frame. With p and vecs, phoneme p uses each candidate plan in turn.
    -> [C, frames, NCTL]"""
    phones = np.asarray(phones); bounds = np.asarray(bounds, np.float64)
    frames = int(np.ceil(bounds[-1] * v.FPS))
    C = 1 if vecs is None else len(vecs)
    T = np.repeat(pl.T[phones][None], C, 0); W = np.repeat(pl.W[phones][None], C, 0); D = np.repeat(pl.D[phones][None], C, 0)
    if vecs is not None:
        t, w, d = unpack(vecs, p)
        for s in np.where(phones == p)[0]:
            T[:, s], W[:, s], D[:, s] = t, w, d
    c = np.empty((C, frames, v.NCTL), np.float32)
    c[:, :, :NA] = movements(T, W, D, bounds, frames)
    c[:, :, v.IDX["F0"]] = f0
    c[:, :, v.IDX["PLU"]] = breath(bounds, phones, frames, level)
    return c
