"""Leaves out the triangles of a landmark that nobody can ever see: backs of capitals against a wall, bottoms of mouldings, ends of blocks inside other blocks.

    from landmarks import shared_hidden
    export(name, shared_hidden.seen_only(build), ...)

Every triangle gets seven test points. From each, rays go out over the half sphere in front of it (the bake of the kit's meshtool does this).
A triangle goes when no ray of any point reaches the sky or something farther than 6 m, and at most one reaches the ground. Only the finest level is thinned: level 1 is also what stops the skater.
The shadows stay right, because a hidden triangle lies behind others that cast the same shadow."""
import hashlib
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
from kit import kit as _kit  # noqa: E402

RAYS = 40                                                          # per test point
OPEN = 0.0085                                                      # one ray to the ground counts 0.32 / RAYS = 0.008, one to the sky 0.025: a single glimpse of the ground does not count
POINTS = np.array([[1 / 3, 1 / 3, 1 / 3], [0.9, 0.05, 0.05], [0.05, 0.9, 0.05], [0.05, 0.05, 0.9], [0.47, 0.47, 0.06], [0.06, 0.47, 0.47], [0.47, 0.06, 0.47]])


def visible(v, n, f, m, palette, threads=2):
    """-> for every triangle whether something of it can be seen"""
    key = hashlib.sha1(b"2" + np.round(v, 3).tobytes() + f.tobytes()).hexdigest()
    store = common.BUILD / "kit_cache" / f"hidden_{key}.npy"
    if store.exists():
        return np.load(store)
    p = v[f]
    face = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    face /= np.maximum(np.linalg.norm(face, axis=1), 1e-12)[:, None]
    seen = np.zeros(len(f), bool)
    for q in POINTS:                                               # only what is still in doubt is looked at again
        left = np.flatnonzero(~seen)
        test = np.einsum("j,ijk->ik", q, p[left])
        light = _kit.bake(np.concatenate([v, test]), np.concatenate([n, face[left]]), f, m, palette, [], RAYS, threads, len(v))
        seen[left] = light[:, 0] > OPEN
    store.parent.mkdir(exist_ok=True)
    np.save(store, seen)
    return seen


def seen_only(build):
    """The same model without its hidden triangles at level 0."""
    def thinned(k):
        build(k)
        if k.lod:
            return
        v, n, uv, aux, f, m, s = k.arrays()
        keep = visible(v, n, f, m, k.palette)
        print(f"hidden: {np.count_nonzero(~keep)} of {len(f)} triangles left out")
        used, back = np.unique(f[keep], return_inverse=True)
        k.v, k.n, k.uv, k.aux, k.f, k.m, k.solid = [v[used]], [n[used]], [uv[used]], [aux[used]], [back.reshape(-1, 3)], [m[keep]], [s[keep]]
        k.count = len(used)
    return thinned
