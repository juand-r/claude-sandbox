"""Corners of landmarks that lie inside another part of the model get the light of the visible part of their faces.

kit.lit() asks for the sky at each corner of a triangle, and the game takes the mean between the corners.  The web of a girder ends 3 cm inside its flanges, a buttress inside the wall: such a
corner sees no sky at all, and a face with all its corners inside other parts becomes black from end to end (Chain Bridge, beside the footway).  repaired() finds these corners - the rays that
leave them meet the backs of faces - and asks for the sky a little further inside the triangle, where one can see it.  pack_landmarks.py calls it; no geometry changes, and the floodlight stays.
"""
import ctypes
import os
import subprocess
import zlib

import numpy as np

import common

SOURCE, LIBRARY = common.REPO / "pipeline" / "landmark_light.cpp", common.BUILD / "bin" / "landmark_light.so"
CASTER = common.REPO / "pipeline" / "kit" / "meshtool.cpp"
DARK = 0.15                                                      # a corner inside a part sees no more than this: light from surfaces far away counts up to 0.12
RAYS, THREADS = 64, 1                                             # pack_landmarks.py works on several models at a time


def library(source, path, name, types, *more):
    """Function of a small C++ library.  Its name has a number made from its sources: a checkout with other sources and other arguments has a library of its own."""
    path = path.with_stem(f"{path.stem}_{zlib.crc32(b''.join(p.read_bytes() for p in (source, *more))):08x}")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        new = path.with_suffix(f".{os.getpid()}")                # other processes may be using the old one or building the same
        subprocess.run(["g++", "-O2", "-shared", "-fPIC", "-std=c++17", "-o", str(new), str(source), "-lpthread"], check=True)
        new.rename(path)
    f = getattr(ctypes.CDLL(str(path)), name)
    f.argtypes, f.restype = types, None
    return f


def normals(v):
    """Normals of corners [n, 8] as pack() of the kit writes them, game axes"""
    b = v[:, 3:4].copy().view(np.int8).reshape(-1, 2).astype(float)
    n = np.column_stack([b[:, 0], 127 - np.abs(b).sum(1), b[:, 1]])
    low = np.maximum(-n[:, 1], 0)
    n[:, 0] -= np.where(n[:, 0] >= 0, 1, -1) * low
    n[:, 2] -= np.where(n[:, 2] >= 0, 1, -1) * low
    return n / np.linalg.norm(n, axis=1)[:, None]


def light_bytes(v):
    """[n, 4]: material, sky visibility, floodlight, lamp of the corners [n, 8]"""
    return v[:, 6:].copy().view(np.uint8).reshape(-1, 4)


def with_light(v, b):
    v = v.copy()
    v[:, 6:] = np.ascontiguousarray(b, np.uint8).reshape(-1).view(v.dtype).reshape(-1, 2)
    return v


def repaired(v, i, unit):
    """-> corners with the repaired sky visibility, number of repaired corners"""
    f32, i32, u8 = (np.ctypeslib.ndpointer(t, flags="C") for t in (np.float32, np.int32, np.uint8))
    n32 = ctypes.c_int
    buried = library(SOURCE, LIBRARY, "buried", [f32, f32, n32, i32, n32, u8, n32, n32, f32], CASTER)
    v = v.reshape(-1, 8)
    f = np.ascontiguousarray(i.reshape(-1, 3), np.int32)
    axes = lambda a: np.ascontiguousarray(np.column_stack([a[:, 0], -a[:, 2], a[:, 1]]), np.float32)                      # game -> kit
    b = light_bytes(v)
    sky = np.empty(len(v), np.float32)
    buried(axes(v[:, :3] * unit), axes(normals(v)), len(v), f, len(f), np.ascontiguousarray(b[:, 1] < DARK * 255, np.uint8), RAYS, THREADS, sky)
    new = sky * 255 > b[:, 1] + 1
    b[new, 1] = np.clip(np.round(sky[new] * 255), 0, 255)
    return with_light(v, b), int(new.sum())
