"""Own numbers for windows. The game lights a window in the evening when a number between 0 and 1 stored with its corners (aux) is small enough; k.wall gives every window its own number, but windows
drawn as plain faces (k.face, plane, sheet), which is how nearly all windows of the coarse level 2 are made, all have the number 0: they stay dark together, and the landmark is black from afar.

    export(name, lit_windows(build), ...)                  level 2 only
    export(name, lit_windows(build, (0, 1, 2)), ...)       all levels"""
import numpy as np

WINDOW = 1                                                         # kind of a material


def lit_windows(build, levels=(2,)):
    """The same model; each window face without a number gets one that depends on its place, so that it is the same in every export."""
    def numbered(k):
        build(k)
        if k.lod not in levels:
            return
        glass = {i for i, p in enumerate(k.palette) if p["kind"] == WINDOW}
        for v, m, aux in zip(k.v, k.m, k.aux):
            if len(m) and int(m[0]) in glass and not aux.any():
                aux[:] = 0.001 + 0.998 * (np.sin(np.dot(np.round(v.mean(axis=0), 1), (12.9898, 78.233, 37.719))) * 43758.5453 % 1.0)
    return numbered
