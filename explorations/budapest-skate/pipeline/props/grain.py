"""Grain of wood along upright pieces.  The kit lays "planks" with their length horizontal, which is right for walls and seats, but turns a post into a stack of discs."""
import numpy as np

SLIM = 3.0                                                          # a piece is a post when it is this many times taller than wide


def along_posts(k, *names):
    """From now on every piece of these materials that stands upright and is slim has its planks along its height."""
    lay = k.mesh
    mats = {k.names[n] for n in names}

    def mesh(v, f, uv=None, n=None, aux=0):
        first = len(k.v)
        lay(v, f, uv, n, aux)
        if k.mat in mats and len(k.v) > first:
            wide_x, wide_y, high = np.ptp(np.asarray(v, float).reshape(-1, 3) @ k.M[:3, :3].T, axis=0)
            if high > SLIM * max(wide_x, wide_y):
                k.uv[-1] = np.asarray(k.uv[-1])[:, ::-1].copy()

    k.mesh = mesh
