"""Binary container for the game: a JSON header followed by typed arrays, compressed with gzip.

Records (a two-dimensional array of 16-bit numbers) can be stored with the "delta" filter: each column is stored as the
difference from the row before, low bytes first, then high bytes. This makes gzip about twice as effective.
The reader is web/src/core/container.js.
"""
import gzip
import json
import struct

import numpy as np

MAGIC = b"PAM1"
TYPES = {"uint8": "u8", "int8": "i8", "uint16": "u16", "int16": "i16", "uint32": "u32", "int32": "i32", "float32": "f32"}


def _delta(a):
    """[n, k] array of 16-bit numbers -> bytes."""
    u = a.astype(np.uint16, copy=False) if a.dtype == np.uint16 else a.view(np.uint16)
    d = u.copy()
    d[1:] = u[1:] - u[:-1]
    d = d.T.reshape(-1)
    return (d & 255).astype(np.uint8).tobytes() + (d >> 8).astype(np.uint8).tobytes()


def write(path, meta, arrays, level=9):
    """arrays: name -> ndarray, or (ndarray [n, k] of 16-bit numbers, "delta")."""
    table, blobs, at = {}, [], 0
    for name, a in arrays.items():
        filt = None
        if isinstance(a, tuple):
            a, filt = a
        a = np.ascontiguousarray(a)
        entry = {"t": TYPES[a.dtype.name], "n": int(a.size), "o": at}
        if filt == "delta":
            if a.ndim != 2 or a.dtype.itemsize != 2:
                raise ValueError(f"{name}: the delta filter needs [n, k] 16-bit records, got {a.dtype} {a.shape}")
            entry["k"] = int(a.shape[1])
            raw = _delta(a)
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
        raw = body[at:at + e["n"] * dt.itemsize]
        if "k" in e:
            b = np.frombuffer(raw, np.uint8)
            d = b[:e["n"]].astype(np.uint16) | (b[e["n"]:].astype(np.uint16) << 8)
            d = np.cumsum(d.reshape(e["k"], -1).T, axis=0, dtype=np.uint32).astype(np.uint16)
            out[name] = d.view(back[e["t"]])
        else:
            out[name] = np.frombuffer(raw, dt)
    return head["meta"], out
