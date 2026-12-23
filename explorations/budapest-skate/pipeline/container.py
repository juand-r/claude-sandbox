"""Binary container for the game: a JSON header followed by typed arrays, compressed with gzip.

Records (a two-dimensional array of 16-bit numbers) can be stored with the "delta" filter: each column is stored as the
difference from the row before, low bytes first, then high bytes. This makes gzip about twice as effective.
"steps" is the same with the sign in the lowest bit, so that small steps back do not fill the high bytes.
"places" is for corners of meshes: the first three columns (x, z, y) are stored once for each different place, in the order of their first use, then
for each row the number of its place (as in "walk"), then the other columns as "steps".
Index lists whose corners are numbered in the order of their first use (meshcode.py) are stored with the filter "walk": how far each
index lies below the next number that has not been used yet (0 = a new corner).
The reader is web/src/core/container.js.
"""
import gzip
import json
import struct

import numpy as np

MAGIC = b"PAM1"
TYPES = {"uint8": "u8", "int8": "i8", "uint16": "u16", "int16": "i16", "uint32": "u32", "int32": "i32", "float32": "f32"}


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


def write(path, meta, arrays, level=9):
    """arrays: name -> ndarray, (ndarray [n, k] of 16-bit numbers, "delta", "steps" or "places") or (ndarray [n] of uint16 or uint32, "walk", starts)."""
    table, blobs, at = {}, [], 0
    for name, a in arrays.items():
        filt, starts = None, None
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
    data = gzip.compress(body, level, mtime=0)
    with open(path, "wb") as f:
        f.write(data)
    return len(data), len(body)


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


def read(path):
    """The inverse of write, for tests and tools."""
    with gzip.open(path, "rb") as f:
        body = f.read()
    if body[:4] != MAGIC:
        raise ValueError(f"{path} is not a container")
    n = struct.unpack("<I", body[4:8])[0]
    head = json.loads(body[8:8 + n])
    back = {v: k for k, v in TYPES.items()}
    out = {}
    for name, e in head["arrays"].items():
        at = 8 + n + e["o"]
        dt = np.dtype(back[e["t"]]).newbyteorder("<")
        raw = body[at:at + e.get("b", e["n"] * dt.itemsize)]
        if "p" in e:
            u, k, m, w = e["p"], e["k"], e["n"] // e["k"], e["w"]
            of = _walked_back(raw[u * 6:u * 6 + m * w], w, (0,))
            out[name] = np.ascontiguousarray(np.hstack([_steps_back(raw[:u * 6], 3)[of], _steps_back(raw[u * 6 + m * w:], k - 3)])).view(back[e["t"]])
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
