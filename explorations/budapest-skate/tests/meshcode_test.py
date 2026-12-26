"""The code for meshes (pipeline/meshcode.py, container.Mesh) gives every triangle back, with holes, several corners in one place, several parts and loose pieces.

    python tests/meshcode_test.py            also writes tests/fixtures/mesh.bin, with which container.test.mjs checks the reader of the page
"""
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import Delaunay

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pipeline"))
import container  # noqa: E402
import meshcode  # noqa: E402


def sample(seed, points=400):
    """A hilly sheet with holes, looks that change along lines, some triangles standing upright and two pieces apart"""
    rng = np.random.default_rng(seed)
    p = rng.integers(-3000, 3000, (points, 2))
    p = np.unique(p, axis=0)
    y = (4000 + 300 * np.sin(p[:, 0] / 900) + 200 * np.cos(p[:, 1] / 700)).astype(int)
    f = Delaunay(p).simplices
    c = p[f].mean(1)
    f = f[(np.hypot(c[:, 0] - 800, c[:, 1]) > 700) & (np.hypot(c[:, 0] + 1500, c[:, 1] - 900) > 500) & (np.abs(c[:, 0] + c[:, 1]) > 90)]
    c = p[f].mean(1)
    q = p[f]
    turn = (q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 1, 1] - q[:, 0, 1]) * (q[:, 2, 0] - q[:, 0, 0]) > 0
    f = np.where(turn[:, None], f[:, ::-1], f)                     # upwards, with z to the south
    look = (c[:, 0] // 1500).astype(int) & 3
    keys, i = np.unique(np.column_stack([f.reshape(-1), np.repeat(look, 3)]), axis=0, return_inverse=True)
    v = np.column_stack([p[keys[:, 0]], y[keys[:, 0]], np.zeros(len(keys), int), keys[:, 1]])
    tri = i.reshape(-1, 3)
    a, b = tri[:40, 0], tri[:40, 1]                                # upright faces on forty edges, with corners of their own
    n, m = len(v), len(a)
    low = v[np.concatenate([a, b])] - [0, 0, 12, 0, 0]
    wall = np.vstack([v[a], v[b], low]) + [0, 0, 0, 0, 9]
    k = np.arange(m)
    tri = np.vstack([tri, np.column_stack([k + m, k, k + 2 * m]) + n, np.column_stack([k + m, k + 2 * m, k + 3 * m]) + n])
    return np.vstack([v, wall]).astype(np.int16), tri


def triangles(v, i, parts):
    """All triangles of each part as numbers, whatever their order and first corner"""
    out = []
    for a, _, b, m in parts:
        t = v[i[b:b + m].reshape(-1, 3).astype(int) + a].reshape(m // 3, 3, v.shape[1])
        out.append(sorted(min(tuple(np.roll(x, -j, 0).reshape(-1).tolist()) for j in range(3)) for x in t))
    return out


def main():
    vs, is_, parts, nv, ni = [], [], [], 0, 0
    for seed in range(6):
        v, t = sample(seed, [400, 30, 0, 900, 5, 200][seed]) if seed != 2 else (np.zeros((0, 5), np.int16), np.zeros((0, 3), int))
        parts.append([nv, len(v), ni, t.size])
        vs.append(v), is_.append(t.reshape(-1))
        nv, ni = nv + len(v), ni + t.size
    v, i = np.concatenate(vs), np.concatenate(is_).astype(np.uint16)
    w, j, places, symbols, rows, near, far = meshcode.encode(v, i, parts)
    where, back = meshcode.decode(symbols, rows, near, far, parts)
    assert (places[where] == w[:, :3]).all() and (back == j).all(), "decode() is not the inverse of encode()"
    assert triangles(v, i, parts) == triangles(w, j, parts), "a triangle was lost or changed"
    kinds = np.bincount(np.frombuffer(symbols, np.uint8) & 7, minlength=7)
    assert (kinds > 0).all(), f"the sample does not reach all symbols: {kinds}"
    fixture = HERE / "fixtures/mesh.bin"
    fixture.parent.mkdir(exist_ok=True)
    exact = container.normals(w, j, parts, "ground")
    w[:, 3] = container._one(exact, w.dtype)
    w[5, 3] ^= 0x1111                                              # one normal that the triangles do not give
    side = np.arange(256).reshape(16, 16).astype(np.uint8)
    container.write(fixture, {}, {"v": container.Mesh(w, j, parts, "i", "ground", 2), "map": (side.reshape(-1), "field", 4)})
    _, a = container.read(fixture)
    order = lambda x: x[np.lexsort(x.T)]
    assert (order(a["v"]) == order(w)).all(), "a normal was lost"
    assert triangles(w, j, parts) == triangles(a["v"], a["i"], parts)
    assert np.abs(a["map"].astype(int) - side.reshape(-1)).max() <= 2
    container.write(fixture, {}, {"v": container.Mesh(w, j, parts, "i", "ground", 2), "map": (side.reshape(-1), "field", 4),
                                  "plain_v": a["v"].reshape(-1), "plain_i": a["i"], "plain_map": a["map"]})
    print(f"ok: {len(i) // 3} triangles in {len(parts)} parts, symbols {kinds.tolist()}, {fixture.stat().st_size} bytes")


if __name__ == "__main__":
    main()
