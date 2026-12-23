"""Order of triangles and corners that makes a mesh small on the wire.

Triangles are put into a walk from neighbour to neighbour, corners are numbered in the order in which this walk meets them.  Then an index is nearly always "the next new corner" or one
met just before, and neighbouring rows of the corner table are neighbours in the city.  Written with the filters "steps" and "walk" of container.py, the index list of the ground
takes a tenth of its former bytes.  Corners in the same place (a roof has one for each slope that meets there) are stored once by the filter "places".
"""
import numpy as np

PLACE = 3                                                          # the first columns of every corner table are x, z, y


def _walk(tri):
    """Triangles in the order of a depth-first walk over common edges."""
    n = int(tri.max()) + 1
    e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
    key, of = e[:, 0].astype(np.int64) * n + e[:, 1], np.tile(np.arange(len(tri)), 3)
    o = np.argsort(key, kind="stable")
    key, of = key[o], of[o]
    beside = [[] for _ in range(len(tri))]
    for i in np.flatnonzero(key[1:] == key[:-1]).tolist():
        a, b = int(of[i]), int(of[i + 1])
        beside[a].append(b), beside[b].append(a)
    done, out = bytearray(len(tri)), []
    for s in range(len(tri)):
        stack = [s]
        while stack:
            t = stack.pop()
            if not done[t]:
                done[t] = 1
                out.append(t)
                stack.extend(q for q in beside[t] if not done[q])
    return np.array(out)


def order(v, index, ranges):
    """v [n, k], index [m] counted from the first corner of each range, ranges [[first corner, corners, first index, indices], ...] -> v, index in the new order, starts of the walks.

    The ranges stay as they are.  Corners that no triangle uses go to the end of their range.
    """
    v, index, starts = v.copy(), index.copy(), []
    for a, n, b, m in np.asarray(ranges)[:, :4].tolist():
        if not m:
            continue
        tri = index[b:b + m].reshape(-1, 3).astype(np.int64)
        place = np.unique(v[a:a + n, :PLACE], axis=0, return_inverse=True)[1].reshape(-1)      # corners in the same place count as one for the walk
        flat = tri[_walk(place[tri])]
        seen = np.full(n, -1, np.int64)
        old, out = [], []
        for t in flat.tolist():
            k = [seen[c] < 0 for c in t]                           # turned so that new corners come last: more regular
            s = next((s for s in range(3) if k[(s + 2) % 3] and not (k[s] and not k[(s + 1) % 3])), 0) if any(k) else 0
            for c in (t[s], t[(s + 1) % 3], t[(s + 2) % 3]):
                if seen[c] < 0:
                    seen[c] = len(old)
                    old.append(c)
                out.append(seen[c])
        rest = np.flatnonzero(seen < 0)
        v[a:a + n] = v[a:a + n][np.concatenate([np.array(old, np.int64), rest])]
        index[b:b + m] = np.array(out, np.int64).astype(index.dtype)
        starts.append(int(b))
    return v, index, starts
