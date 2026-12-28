"""Binary container for the game: a JSON header followed by typed arrays, compressed with gzip.

Records (a two-dimensional array of 16-bit numbers) can be stored with the "delta" filter: each column is stored as the
difference from the row before, low bytes first, then high bytes. This makes gzip about twice as effective.
"steps" is the same with the sign in the lowest bit, so that small steps back do not fill the high bytes.
"places" is for corners of meshes: the first three columns (x, z, y) are stored once for each different place, in the order of their first use, then
for each row the number of its place (as in "walk"), then the other columns as "steps".
Index lists whose corners are numbered in the order of their first use (meshcode.py) are stored with the filter "walk": how far each
index lies below the next number that has not been used yet (0 = a new corner).
Large meshes are given as Mesh(): corner table and index list go together through meshcode.encode(), and the normals (the first column after x, z, y; two signed bytes) can be left to the
reader, who computes them from the triangles; see normals().  Only the difference is stored, and it is zero wherever it is not more than "keep".  Rows and triangles come back in another order.
"field" is for a square map of bytes: in steps of `step`, each as the difference to what its neighbours above and to the left let expect.
The files are written with libdeflate, which finds 6 % more than zlib; any gunzip reads them.
The reader is web/src/core/container.js.
"""
import gzip
import json
import struct
from typing import NamedTuple

import deflate
import numpy as np

import meshcode

MAGIC = b"PAM1"
TYPES = {"uint8": "u8", "int8": "i8", "uint16": "u16", "int16": "i16", "uint32": "u32", "int32": "i32", "float32": "f32"}


class Mesh(NamedTuple):
    v: np.ndarray                                                  # [n, k] 16-bit numbers, the place in the first three columns
    i: np.ndarray                                                  # corner numbers, counted from the first corner of each part
    parts: list                                                    # [[first corner, corners, first index, indices], ...], one after the other
    index: str                                                     # name under which the reader gives the index list
    form: str = ""                                                 # "ground", "faces" or "model": the normals are computed, see normals()
    keep: object = 0                                               # greatest difference of a normal that is dropped: a number, or f(v) -> one for each corner


class Stored(NamedTuple):
    """An array as it lies in a file that was read: written again byte for byte; see replace()."""
    entry: dict
    raw: bytes


def _delta(a, sign=False):
    """[n, k] array of 16-bit numbers -> bytes."""
    u = a.astype(np.uint16, copy=False) if a.dtype == np.uint16 else a.view(np.uint16)
    d = u.copy()
    d[1:] = u[1:] - u[:-1]
    if sign:
        i = d.view(np.int16)
        d = ((i << 1) ^ (i >> 15)).view(np.uint16)
    return _bytes(d.T.reshape(-1))


def _bytes(d, planes=2):
    """Numbers -> all low bytes, then all next bytes ..."""
    return b"".join((d >> 8 * k & 255).astype(np.uint8).tobytes() for k in range(planes))


def _walked(a, starts=(0,)):
    """Numbers in the order of their first use -> distances below the next new number, bytes for each; the count begins again at each start."""
    out = np.empty(len(a), np.int64)
    for b, e in zip(starts, [*starts[1:], len(a)]):
        p = a[b:e].astype(np.int64)
        new = np.concatenate([[0], np.maximum.accumulate(p)[:-1] + 1])
        out[b:e] = new - p
        if len(p) and out[b:e].min() < 0:
            raise ValueError("the corners are not numbered in the order of their first use")
    return out, 2 if out.max() < 65536 else 3


def normals(a, tri, parts, form):
    """Normals of the corners a [n, k] from the triangles -> [n, 2] signed bytes.

    tri, parts: as in Mesh
    form "ground", "faces": columns x, z (2 cm, z to the south), y (cm, unsigned); the bytes are the parts to the east and to the south
         "model": columns x, y, z in one unit; the bytes are octahedral (kit.oct_bytes)
    Each corner takes the sum over its own triangles, so that large ones count for more.  On the ground all corners in one place share the sum of the flatter triangles there
    (less than 60 degrees steep): it stays round where its look changes, and kerbs and walls keep their edges.
    """
    n, t = len(a), tri.reshape(-1, 3).astype(np.int64)
    first = np.zeros(len(t), np.int64)
    for c, _, s, m in parts:
        first[s // 3:(s + m) // 3] = c
    t = t + first[:, None]
    u = a[:, :3].astype(np.float64)
    x = np.column_stack([u[:, 0] * 2, a[:, 2].view(np.uint16), u[:, 1] * 2]) if form != "model" else u
    p, q, r = x[t[:, 0]], x[t[:, 1]], x[t[:, 2]]
    m = np.cross(q - p, r - p)
    total = np.zeros((2 * n, 3))
    at = t
    if form == "ground":
        of = np.unique(a[:, :3], axis=0, return_inverse=True)[1].reshape(-1)
        at = np.where((4 * m[:, 1] ** 2 > (m ** 2).sum(1))[:, None], of[t] + n, t)
    for k in range(3):
        for c in range(3):
            total[:, c] += np.bincount(at[:, k], m[:, c], 2 * n)
    own = total[:n]
    if form == "ground":
        own = np.where((own != 0).any(1)[:, None], own, total[n + of])
    size = np.sqrt((own ** 2).sum(1)) if form != "model" else np.abs(own).sum(1)
    own = own / np.where(size > 0, size, 1)[:, None]
    e = own[:, [0, 2]]
    if form == "model":
        low = own[:, 1] < 0
        e[low] = (1 - np.abs(own[low][:, [2, 0]])) * np.where(e[low] >= 0, 1, -1)
    return np.floor(e * 127 + 0.5).astype(np.int64)


def _two(a):
    """16-bit numbers -> their two signed bytes"""
    u = a.astype(np.uint16, copy=False) if a.dtype == np.uint16 else a.view(np.uint16)
    return np.column_stack([u & 255, u >> 8]).astype(np.uint8).view(np.int8).astype(np.int64)


def _one(e, dtype):
    e = e & 255
    return (e[:, 0] | e[:, 1] << 8).astype(np.uint16).view(dtype)


def _expected(t):
    """What the neighbours above, to the left and between them let expect."""
    p = np.pad(t, ((1, 0), (1, 0)))
    up, left, both = p[:-1, 1:], p[1:, :-1], p[:-1, :-1]
    return np.maximum(np.minimum(up, left), np.minimum(np.maximum(up, left), up + left - both))


def _mesh(name, mesh):
    """-> entry of the corner table, entry of the index list, bytes"""
    parts = np.asarray(mesh.parts, int).tolist()
    if mesh.v.ndim != 2 or mesh.v.dtype.itemsize != 2 or mesh.i.dtype not in (np.uint16, np.uint32):
        raise ValueError(f"{name}: a mesh needs [n, k] 16-bit records and uint16 or uint32 corner numbers, got {mesh.v.dtype} {mesh.v.shape}, {mesh.i.dtype}")
    a, i, places, symbols, rows, near, far = meshcode.encode(mesh.v, mesh.i, parts)
    if mesh.form:
        off = (_two(a[:, 3]) - normals(a, i, parts, mesh.form) + 128) % 256 - 128
        keep = mesh.keep(a) if callable(mesh.keep) else mesh.keep
        a[:, 3] = _one(np.where((np.abs(off).max(1) > keep)[:, None], off, 0), a.dtype)
    raw = _delta(np.ascontiguousarray(places), True) + symbols + rows + near + _bytes(far, 3) + _delta(np.ascontiguousarray(a[:, 3:]), True)
    entry = {"t": TYPES[a.dtype.name], "n": int(a.size), "o": 0, "k": int(a.shape[1]), "b": len(raw),
             "m": {"i": mesh.index, "p": len(places), "n": [len(symbols), len(rows), len(near), len(far)], "parts": [x for p in parts for x in p], "form": mesh.form}}
    return entry, {"t": TYPES[i.dtype.name], "n": int(i.size), "of": name}, raw + b"\0" * (-len(raw) % 8)


def write(path, meta, arrays, level=12):
    """arrays: name -> ndarray, (ndarray [n, k] of 16-bit numbers, "delta", "steps" or "places"), (ndarray [n] of uint16 or uint32, "walk", starts),
    (ndarray [side * side] of uint8, "field", step) or a Mesh."""
    table, blobs, at = {}, [], 0
    for name, a in arrays.items():
        filt, starts = None, None
        if isinstance(a, Mesh):
            table[name], table[a.index], raw = _mesh(name, a)
            table[name]["o"] = at
            blobs.append(raw)
            at += len(raw)
            continue
        if isinstance(a, Stored):
            table[name] = {**a.entry, "o": at}
            blobs.append(a.raw)
            at += len(a.raw)
            continue
        if isinstance(a, tuple):
            a, filt, *starts = a
        a = np.ascontiguousarray(a)
        entry = {"t": TYPES[a.dtype.name], "n": int(a.size), "o": at}
        if filt == "walk":
            if a.dtype not in (np.uint16, np.uint32) or not len(a) or starts[0][0] != 0:
                raise ValueError(f"{name}: the filter for index lists needs uint16 or uint32 and starts that begin with 0")
            d, entry["w"] = _walked(a, starts[0])
            entry["s"] = [int(i) for i in starts[0]]
            raw = _bytes(d, entry["w"])
            entry["b"] = len(raw)
        elif filt == "places":
            if a.ndim != 2 or a.dtype.itemsize != 2 or a.shape[1] < 4 or not len(a):
                raise ValueError(f"{name}: the filter for corners needs [n, more than 3] 16-bit records, got {a.dtype} {a.shape}")
            _, first, of = np.unique(a[:, :3], axis=0, return_index=True, return_inverse=True)
            rank = np.empty(len(first), np.int64)
            rank[np.argsort(first)] = np.arange(len(first))
            d, entry["w"] = _walked(rank[of.reshape(-1)])
            entry["k"], entry["p"] = int(a.shape[1]), len(first)
            raw = _delta(np.ascontiguousarray(a[np.sort(first), :3]), True) + _bytes(d, entry["w"]) + _delta(np.ascontiguousarray(a[:, 3:]), True)
            entry["b"] = len(raw)
        elif filt == "field":
            entry["q"], side = int(starts[0]), int(round(a.size ** 0.5))
            if a.dtype != np.uint8 or side * side != a.size:
                raise ValueError(f"{name}: the filter for maps needs a square of bytes, got {a.dtype} {a.shape}")
            t = (a.reshape(side, side).astype(np.int64) + entry["q"] // 2) // entry["q"]
            raw = ((t - _expected(t)) & 255).astype(np.uint8).tobytes()
        elif filt in ("delta", "steps"):
            if a.ndim != 2 or a.dtype.itemsize != 2:
                raise ValueError(f"{name}: the delta filter needs [n, k] 16-bit records, got {a.dtype} {a.shape}")
            entry["k"] = int(a.shape[1])
            if filt == "steps":
                entry["z"] = 1
            raw = _delta(a, filt == "steps")
        else:
            raw = a.astype(a.dtype.newbyteorder("<")).tobytes()
        raw += b"\0" * (-len(raw) % 8)
        table[name] = entry
        blobs.append(raw)
        at += len(raw)
    head = json.dumps({"meta": meta, "arrays": table}, separators=(",", ":")).encode()
    head += b" " * (-(len(head) + 8) % 8)
    body = MAGIC + struct.pack("<I", len(head)) + head + b"".join(blobs)
    data = bytes(deflate.gzip_compress(body, level))
    with open(path, "wb") as f:
        f.write(data)
    return len(data), len(body)


def _opened(path):
    """-> head {"meta", "arrays"}, bytes of the arrays"""
    with gzip.open(path, "rb") as f:
        body = f.read()
    if body[:4] != MAGIC:
        raise ValueError(f"{path} is not a container")
    n = struct.unpack("<I", body[4:8])[0]
    return json.loads(body[8:8 + n]), body[8 + n:]


def _raw(e, body):
    """The bytes of one array, as they are stored"""
    return body[e["o"]:e["o"] + e.get("b", e["n"] * int(e["t"][1:]) // 8)]


def replace(path, out, arrays, meta=None):
    """The file `path` with other `arrays` (as in write; None takes one away) and other entries of the header (`meta`) goes to `out`.  Everything else stays byte for byte, only the compression is
    done again. -> sizes as write"""
    head, body = _opened(path)
    if any("m" in e for e in head["arrays"].values()):
        raise ValueError(f"{path}: files with a Mesh are not supported")
    kept = {name: Stored(e, _raw(e, body) + b"\0" * (-len(_raw(e, body)) % 8)) for name, e in head["arrays"].items()}
    return write(out, {**head["meta"], **(meta or {})}, {name: a for name, a in {**kept, **arrays}.items() if a is not None})


def _steps_back(raw, k):
    b = np.frombuffer(raw, np.uint8)
    n = len(b) // 2
    d = b[:n].astype(np.uint16) | (b[n:].astype(np.uint16) << 8)
    d = (d >> 1) ^ (0 - (d & 1))
    return np.cumsum(d.reshape(k, -1).T, axis=0, dtype=np.uint32).astype(np.uint16)


def _walked_back(raw, planes, starts):
    b = np.frombuffer(raw, np.uint8).reshape(planes, -1).astype(np.int64)
    out, starts, new = np.empty(b.shape[1], np.int64), set(starts), 0
    for i, x in enumerate(sum(b[k] << 8 * k for k in range(planes)).tolist()):
        new = 0 if i in starts else new
        out[i] = new - x
        new += x == 0
    return out


def read(path, only=None):
    """The inverse of write, for tests and tools.  only: names of the arrays that are wanted (a Mesh by the name of its corners), None for all."""
    head, body = _opened(path)
    back = {v: k for k, v in TYPES.items()}
    out = {}
    for name, e in head["arrays"].items():
        if "of" in e or only and name not in only:                 # "of": comes with its mesh
            continue
        dt = np.dtype(back[e["t"]]).newbyteorder("<")
        raw = _raw(e, body)
        if "m" in e:
            m, k = e["m"], e["k"]
            parts, cuts = np.array(m["parts"]).reshape(-1, 4), np.cumsum([m["p"] * 6, *m["n"][:3], m["n"][3] * 3])
            xyz, symbols, rows, near, far, rest = (raw[a:b] for a, b in zip([0, *cuts], [*cuts, len(raw)]))
            far = np.frombuffer(far, np.uint8).reshape(3, -1).astype(np.int64)
            where, i = meshcode.decode(symbols, rows, near, far[0] | far[1] << 8 | far[2] << 16, parts)
            a = np.ascontiguousarray(np.hstack([_steps_back(xyz, 3)[where], _steps_back(rest, k - 3)])).view(back[e["t"]])
            out[m["i"]] = i.astype(back[head["arrays"][m["i"]]["t"]])
            if m["form"]:
                a[:, 3] = _one(_two(a[:, 3]) + normals(a, i, parts, m["form"]), a.dtype)
            out[name] = a
        elif "p" in e:
            u, k, m, w = e["p"], e["k"], e["n"] // e["k"], e["w"]
            of = _walked_back(raw[u * 6:u * 6 + m * w], w, (0,))
            out[name] = np.ascontiguousarray(np.hstack([_steps_back(raw[:u * 6], 3)[of], _steps_back(raw[u * 6 + m * w:], k - 3)])).view(back[e["t"]])
        elif "q" in e:
            side = int(round(e["n"] ** 0.5))
            d, t = np.frombuffer(raw, np.uint8).reshape(side, side).astype(np.uint8).view(np.int8).tolist(), np.zeros((side + 1, side + 1), np.int64).tolist()
            for y in range(side):
                up, row = t[y], t[y + 1]
                for x in range(side):
                    a, b = up[x + 1], row[x]
                    row[x + 1] = (d[y][x] + max(min(a, b), min(max(a, b), a + b - up[x]))) & 255
            out[name] = np.minimum(np.array(t)[1:, 1:] * e["q"], 255).astype(np.uint8).reshape(-1)
        elif "s" in e:
            out[name] = _walked_back(raw, e["w"], e["s"]).astype(back[e["t"]])
        elif "k" in e:
            b = np.frombuffer(raw, np.uint8)
            d = b[:e["n"]].astype(np.uint16) | (b[e["n"]:].astype(np.uint16) << 8)
            if e.get("z"):
                d = (d >> 1) ^ (0 - (d & 1))
            d = np.cumsum(d.reshape(e["k"], -1).T, axis=0, dtype=np.uint32).astype(np.uint16)
            out[name] = d.view(back[e["t"]])
        else:
            out[name] = np.frombuffer(raw, dt)
    return head["meta"], out
