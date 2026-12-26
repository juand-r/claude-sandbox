"""Order of triangles and corners that makes a mesh small on the wire.

Two ways.  encode() is for the large meshes (ground, roofs, landmarks), order() for all others.

encode(): the mesh is told as a walk.  At every moment there are loops of open edges round the part that is already known.  The walk stands at one of them, and one symbol says what lies
behind it: nothing, or a triangle whose third corner is a new place, or the far end of the neighbouring open edge, or another place on the loop, or an older place.  That takes about 3 bits
for each triangle, where the list of its corners took 12.  The idea is that of J. Rossignac's Edgebreaker (1999); this version also takes holes, and corners that share one place: a place can
have several rows of the corner table, and only where the row changes (kerb, ridge of a roof) a byte says so.  The reader is mesh() in web/src/core/container.js.

order(): triangles are put into a walk from neighbour to neighbour, corners are numbered in the order in which this walk meets them.  Then an index is nearly always "the next new corner" or
met just before, and neighbouring rows of the corner table are neighbours in the city.  Written with the filters "steps" and "walk" of container.py.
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


# What lies behind an open edge.  Flags are added: the row at the start, at the end, or at the third corner of the triangle is another than expected; then a byte in `rows` names it.
NOTHING, NEW, LEFT, RIGHT, BOTH, LOOP, FAR = range(7)
START, END, THIRD = 8, 16, 32
REACH = 64                                                         # open edges to each side among which a place on the loop is looked for


class Loops:
    """Open edges in loops: row at the start, row at the end, next, previous."""
    def __init__(self):
        self.a, self.b, self.next, self.prev, self.wait = [], [], [], [], []

    def edge(self, a, b):
        self.a.append(a), self.b.append(b), self.next.append(-1), self.prev.append(-1)
        return len(self.a) - 1

    def link(self, i, j):
        self.next[i], self.prev[j] = j, i

    def first(self, x, y, z):
        """The three edges of a triangle that begins a loop, seen from outside. -> where the walk goes on"""
        g = self.edge(y, x), self.edge(x, z), self.edge(z, y)
        self.link(g[0], g[1]), self.link(g[1], g[2]), self.link(g[2], g[0])
        return g[2]

    def drop(self, i):
        left = self.prev[i]
        if left == i:
            return -1
        self.link(left, self.next[i])
        return left

    def nodes(self, i):
        """-> number, open edge, "is it its start", for the places on the loop, from both sides of edge i outwards"""
        left, right = self.prev[i], self.next[i]
        for d in range(REACH):
            yield 4 * d, left, True
            yield 4 * d + 1, right, False
            yield 4 * d + 2, left, False
            yield 4 * d + 3, right, True
            left, right = self.prev[left], self.next[right]

    def node(self, i, code):
        n, d = [self.prev, self.next][code & 1], code >> 2
        for _ in range(d + 1):
            i = n[i]
        return i, code & 3 in (0, 3)

    def grow(self, i, kind, x, y, z, cut=-1):
        """Puts the triangle x, y, z behind edge i. -> where the walk goes on"""
        left, right = self.prev[i], self.next[i]
        if kind == BOTH:
            before, after = self.prev[left], self.next[right]
            if before == right:
                return -1
            self.link(before, after)
            return before
        if kind in (LEFT, RIGHT):
            g = self.edge(z, y) if kind == LEFT else self.edge(x, z)
            if left == right:
                self.link(g, g)
            elif kind == LEFT:
                self.link(self.prev[left], g), self.link(g, right)
            else:
                self.link(left, g), self.link(g, self.next[right])
            return g
        g, h = self.edge(x, z), self.edge(z, y)
        if kind == LOOP and cut != i:                              # the loop falls into two: (after the cut .. left, g) and (h, right .. cut)
            after = self.next[cut]
            if after == i:
                self.link(g, g)
            else:
                self.link(left, g), self.link(g, after)
            self.link(h, right), self.link(cut, h)
            self.wait.append(g)
        elif left == i:
            self.link(g, h), self.link(h, g)
        else:
            self.link(left, g), self.link(g, h), self.link(h, right)
        return h


def encode(v, index, ranges):
    """v [n, k]: corners with their place in the first three columns; index [m]: counted from the first corner of each range; ranges [[first corner, corners, first index, indices], ...]
    -> v and index in the new order (the ranges stay as they are), places [p, 3], symbols, rows, near (places on the loop), far (distances to older places)"""
    ranges = np.asarray(ranges)[:, :4].tolist()
    at, where = np.unique(v[:, :PLACE], axis=0, return_inverse=True)
    where = where.reshape(-1).tolist()
    symbols, rows, near, far, places = bytearray(), bytearray(), bytearray(), [], []
    number, last, new, old, earlier, out = [-1] * len(at), [-1] * len(at), [-1] * len(v), [], [], []

    def place(p):
        if number[p] < 0:
            number[p] = len(places)
            places.append(p)
            return NEW
        far.append(len(places) - number[p])
        return FAR

    for first, count, begin, m in ranges:
        base = len(old)
        if base != first or m and len(out) * 3 != begin:
            raise ValueError("the ranges of a mesh have to follow one another")
        tri = (index[begin:begin + m].reshape(-1, 3).astype(np.int64) + first).tolist()
        behind = {}
        for t, (x, y, z) in enumerate(tri):
            for k, e in enumerate(((where[x], where[y]), (where[y], where[z]), (where[z], where[x]))):
                behind.setdefault(e, []).append(3 * t + k)

        def recent(p):
            return last[p] if last[p] >= base else -1

        def row(c):                                                # 0: a new row at its place, k: the k-th youngest one there
            p, w = where[c], new[c]
            if w < 0:
                new[c] = last[p] = len(old)
                earlier.append(last_of)
                old.append(c)
                return 0
            k, q = 1, recent(p)
            while q != w:
                q = earlier[q]
                k += 1
            return k

        def corner(c, expected):
            nonlocal last_of
            last_of = recent(where[c])
            if new[c] == expected and expected >= 0:
                return False
            if new[c] < 0 and expected < 0:
                row(c)
                return False
            k = row(c)
            if k > 255:
                raise ValueError("more than 255 corners in one place")
            rows.append(k)
            return True

        last_of, done, left, seed, loops, cur = -1, bytearray(len(tri)), len(tri), 0, Loops(), -1
        while left:
            if cur < 0 and loops.wait:
                cur = loops.wait.pop()
            if cur < 0:
                while done[seed]:
                    seed += 1
                done[seed] = 1
                left -= 1
                for c in tri[seed]:
                    s = place(where[c])
                    symbols.append(s + START * corner(c, -1 if s == NEW else recent(where[c])))
                out.append(tri[seed])
                cur = loops.first(*tri[seed])
                continue
            a, b = loops.a[cur], loops.b[cur]
            pa, pb = where[a], where[b]
            best, most = -1, -1
            for h in behind.get((pa, pb), ()):
                if not done[h // 3]:
                    q, k = tri[h // 3], h % 3
                    same = (q[k] == a) + (q[(k + 1) % 3] == b)
                    if same > most:
                        best, most = h, same
            if best < 0:
                symbols.append(NOTHING)
                cur = loops.drop(cur)
                continue
            t, k = divmod(best, 3)
            x, y, z = (tri[t][(k + j) % 3] for j in range(3))
            done[t] = 1
            left -= 1
            pz, l, r, cut = where[z], loops.prev[cur], loops.next[cur], -1
            on_left = l != cur and where[loops.b[l]] == pa and where[loops.a[l]] == pz
            on_right = r != cur and where[loops.a[r]] == pb and where[loops.b[r]] == pz
            if number[pz] < 0:
                kind, expected = place(pz), -1
            elif on_left or on_right:
                kind = BOTH if on_left and on_right and l != r else LEFT if on_left else RIGHT
                expected = new[loops.b[r] if kind == RIGHT else loops.a[l]]
            else:
                kind = FAR
                for code, i, start in loops.nodes(cur):
                    c = loops.a[i] if start else loops.b[i]
                    if where[c] == pz:
                        near.append(code)
                        kind, expected, cut = LOOP, new[c], loops.prev[i] if start else i
                        break
                if kind == FAR:
                    place(pz)
                    expected = recent(pz)
            flags = START * corner(x, new[a])
            flags += END * corner(y, new[b])
            symbols.append(kind + flags + THIRD * corner(z, expected))
            out.append((x, y, z))
            cur = loops.grow(cur, kind, x, y, z, cut)
        if len(old) - base != count:
            raise ValueError(f"{count - len(old) + base} corners belong to no triangle")
    i = np.array(new)[np.array(out, np.int64).reshape(-1, 3)].reshape(-1)
    for first, _, begin, m in ranges:
        i[begin:begin + m] -= first
    return v[old], i.astype(index.dtype), at[places], bytes(symbols), bytes(rows), bytes(near), np.array(far, np.int64)


def decode(symbols, rows, near, far, ranges):
    """-> number of the place of each corner, index.  The same as mesh() in web/src/core/container.js, for tools and tests."""
    where, earlier, last, out, i, rows, near, far, known = [], [], {}, [], 0, iter(rows), iter(near), iter(far.tolist()), 0
    for first, _, _, m in np.asarray(ranges).tolist():
        base, loops, cur, end = len(where), Loops(), -1, len(out) + m // 3

        def recent(p):
            return last[p] if last.get(p, -1) >= base else -1

        def corner(p, flag, expected):
            code = next(rows) if flag else 0 if expected < 0 else -1
            if code < 0:
                return expected
            if not code:
                earlier.append(recent(p)), where.append(p)
                last[p] = len(where) - 1
                return last[p]
            q = last[p]
            for _ in range(code - 1):
                q = earlier[q]
            return q

        while len(out) < end:
            if cur < 0 and loops.wait:
                cur = loops.wait.pop()
            if cur < 0:
                t = []
                for s in symbols[i:i + 3]:
                    p = known if s & 7 == NEW else known - next(far)
                    known += s & 7 == NEW
                    t.append(corner(p, s & START, recent(p)))
                i += 3
                out.append(t)
                cur = loops.first(*t)
                continue
            s, a, b, cut = symbols[i], loops.a[cur], loops.b[cur], -1
            i, kind = i + 1, s & 7
            if kind == NOTHING:
                cur = loops.drop(cur)
                continue
            if kind == NEW:
                p, expected, known = known, -1, known + 1
            elif kind == FAR:
                p = known - next(far)
                expected = recent(p)
            else:
                if kind == LOOP:
                    n, start = loops.node(cur, next(near))
                    expected, cut = (loops.a[n], loops.prev[n]) if start else (loops.b[n], n)
                else:
                    expected = loops.b[loops.next[cur]] if kind == RIGHT else loops.a[loops.prev[cur]]
                p = where[expected]
            x = corner(where[a], s & START, a)
            y = corner(where[b], s & END, b)
            z = corner(p, s & THIRD, expected)
            out.append((x, y, z))
            cur = loops.grow(cur, kind, x, y, z, cut)
    return np.array(where, np.int64), np.array(out, np.int64).reshape(-1) - np.repeat([r[0] for r in np.asarray(ranges).tolist()], [r[3] for r in np.asarray(ranges).tolist()])
