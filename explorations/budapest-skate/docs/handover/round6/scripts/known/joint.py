"""joint(photos, start): several photographs solved together. photos: [((w,h), [((x,y,z),(u,v)), ...], (eye x,y,z, yaw,pitch,fov))]; x, y, z are numbers, names, '-name' or 'a+b' / 'a-b'; start: first guess of the names.
Prints values, cameras (eye at fov as landmarks scripts want them) and errors in pixels. on(cam,size,uv,axis,value): point of the ray where coordinate `axis` has the value."""
import math, re, numpy as np
from scipy.optimize import least_squares
from cam import project as _p

def project(p, c, size):
    """As cam.project, with a seventh number: the roll of the camera in degrees."""
    q = _p(p, c[:6], size)
    if len(c) < 7: return q
    r = math.radians(c[6]); o = np.array(size) / 2; d = q - o
    return o + np.stack([d[:, 0] * math.cos(r) - d[:, 1] * math.sin(r), d[:, 0] * math.sin(r) + d[:, 1] * math.cos(r)], -1)

def val(q, D):
    if not isinstance(q, str): return float(q)
    t = 0.0
    for sg, w in re.findall(r"([+-]?)([A-Za-z_]\w*|[\d.]+)", q):
        t += (-1 if sg == '-' else 1) * (D[w] if w in D else float(w))
    return t

def joint(photos, start, f_scale=5, eye_free=2.0, show=True):
    names = sorted(start); n = len(names)
    def cams(t): return [np.array(t[n + 7 * j:n + 7 * j + 7]) for j in range(len(photos))]
    def res(t, split=False):
        D = dict(zip(names, t)); out = []
        for (size, P, _), c in zip(photos, cams(t)):
            out.append(project(np.array([[val(q, D) for q in p] for p, _ in P], float), c, size) - np.array([q for _, q in P], float))
        return out if split else np.concatenate([o.ravel() for o in out] + [(np.array([c[2] for c in cams(t)]) - [g[2] for *_, g in photos]) / eye_free * f_scale])
    t0 = [start[k] for k in names] + [q for *_, g in photos for q in (*g, 0.0)]
    r = least_squares(res, t0, loss='soft_l1', f_scale=f_scale, x_scale=[2] * n + [5, 5, 1, 5, 5, 5, 2] * len(photos), max_nfev=5000)
    D = {k: round(float(q), 2) for k, q in zip(names, r.x)}
    if show:
        print('cost %.0f' % r.cost, D)
        for c, o in zip(cams(r.x), res(r.x, True)):
            print(line(c), '| err', np.hypot(*o.T).round(1).tolist())
    return cams(r.x), D

def line(c):
    A, B = math.radians(c[3]), math.radians(c[4]); at = c[:3] + 20 * np.array([math.sin(A) * math.cos(B), math.cos(A) * math.cos(B), math.sin(B)])
    return '%.2f,%.2f,%.2f %.2f,%.2f,%.2f %.3f' % (*c[:3], *at, c[5]) + (' roll %.2f' % c[6] if len(c) > 6 else '')

def on(c, size, uv, ax=1, value=0.0):
    W, H = size
    f = H / 2 / math.tan(math.radians(c[5]) / 2)
    d = np.array([uv[0] - W / 2, uv[1] - H / 2])
    if len(c) > 6:
        r = math.radians(-c[6]); d = np.array([d[0] * math.cos(r) - d[1] * math.sin(r), d[0] * math.sin(r) + d[1] * math.cos(r)])
    a, b = math.radians(c[3]), math.radians(c[4])
    fw = np.array([math.sin(a) * math.cos(b), math.cos(a) * math.cos(b), math.sin(b)]); rt = np.array([math.cos(a), -math.sin(a), 0]); up = np.cross(rt, fw)
    r = fw + rt * d[0] / f - up * d[1] / f
    return c[:3] + (value - c[ax]) / r[ax] * r
