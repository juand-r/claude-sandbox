"""Finds the place of a camera from points of the building that are known in metres and in pixels.
   from cam import solve;  solve([((x,y,z),(u,v)), ...], (width, height), guess=(x,y,z,yaw,pitch,fov_vertical))"""
import math
import numpy as np
from scipy.optimize import least_squares


def project(p, c, size):
    x, y, z, yaw, pitch, fov = c
    W, H = size
    f = H / 2 / math.tan(math.radians(fov) / 2)
    d = np.asarray(p, float) - (x, y, z)
    a, b = math.radians(yaw), math.radians(pitch)
    fw = np.array([math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)])
    rt = np.array([math.cos(a), -math.sin(a), 0])
    up = np.cross(rt, fw)
    w = d @ fw
    return np.stack([W / 2 + f * (d @ rt) / w, H / 2 - f * (d @ up) / w], -1)


def solve(pairs, size, guess, fixz=True):
    P = np.array([p for p, q in pairs], float)
    Q = np.array([q for p, q in pairs], float)
    g = np.array(guess, float)
    free = [0, 1, 3, 4, 5] if fixz else [0, 1, 2, 3, 4, 5]
    def full(t):
        c = g.copy(); c[free] = t
        return c
    r = least_squares(lambda t: (project(P, full(t), size) - Q).ravel(), g[free], loss="soft_l1", f_scale=8, x_scale=[5, 5, 5, 5, 5][:len(free)] if fixz else [5, 5, 1, 5, 5, 5])
    c = full(r.x)
    e = np.hypot(*(project(P, c, size) - Q).T)
    a, b = math.radians(c[3]), math.radians(c[4])
    at = c[:3] + 20 * np.array([math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)])
    print("eye %.2f,%.2f,%.2f  at %.2f,%.2f,%.2f  fov %.1f" % (*c[:3], *at, c[5]), "| errors px", np.round(e).astype(int).tolist())
    return c


def solve2(pairs, size, guess, z0=1.6, zguess=15.0, quiet=False, fov=None):
    """Like solve, but a height may be a name (a string): all points with that name share it and it is found too. -> camera, heights"""
    names = sorted({p[2] for p, q in pairs if isinstance(p[2], str)})
    Q = np.array([q for p, q in pairs], float)
    def pts(zs):
        d = dict(zip(names, zs))
        return np.array([(p[0], p[1], d[p[2]] if isinstance(p[2], str) else p[2]) for p, q in pairs], float)
    def cam(t):
        return np.array([t[0], t[1], z0, t[2], t[3], fov or t[4]])
    zs = zguess if isinstance(zguess, dict) else {n: zguess for n in names}
    g = [guess[0], guess[1], guess[3], guess[4], guess[5], *[zs[n] for n in names]]
    r = least_squares(lambda t: np.concatenate([(project(pts(t[5:]), cam(t), size) - Q).ravel(), [0 if fov is None else 0]]), g, loss="soft_l1", f_scale=6, x_scale=[5] * 5 + [3] * len(names))
    c = cam(r.x)
    e = np.hypot(*(project(pts(r.x[5:]), c, size) - Q).T)
    a, b = math.radians(c[3]), math.radians(c[4])
    at = c[:3] + 20 * np.array([math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)])
    if not quiet:
        print("eye %.2f,%.2f,%.2f  at %.2f,%.2f,%.2f  fov %.1f" % (*c[:3], *at, c[5]), "| errors px", np.round(e).astype(int).tolist())
        print("heights", {n: round(float(z), 2) for n, z in zip(names, r.x[5:])})
    return c, dict(zip(names, r.x[5:]))


def on_plane(c, size, uv, y=0.0):
    """Points of the picture on the wall y = const (local frame): [(x, z), ...]"""
    W, H = size
    f = H / 2 / math.tan(math.radians(c[5]) / 2)
    a, b = math.radians(c[3]), math.radians(c[4])
    fw = np.array([math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)])
    rt = np.array([math.cos(a), -math.sin(a), 0])
    up = np.cross(rt, fw)
    out = []
    for u, v in uv:
        d = fw * f + rt * (u - W / 2) - up * (v - H / 2)
        t = (y - c[1]) / d[1]
        p = c[:3] + d * t
        out.append((round(float(p[0]), 2), round(float(p[2]), 2)))
    return out
