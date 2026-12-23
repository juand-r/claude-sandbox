"""Compile orrery/nbody.c on first use and call it with torch tensors.

The library is built with the system's C compiler for this machine's processor and kept in
orrery/_build/ under a name that contains a hash of the source, the flags and the processor's
features, so a change of any of them triggers a rebuild.
"""
import ctypes
import functools
import hashlib
import os
import subprocess
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
SOURCE, BUILD = HERE / "nbody.c", HERE / "_build"
REALS = {torch.float64: ("double", ctypes.c_double), torch.float32: ("float", ctypes.c_float)}
FLAGS = ["-O3", "-march=native", "-ffast-math", "-mprefer-vector-width=512", "-fopenmp", "-shared", "-fPIC"]


@functools.cache
def _library(dtype):
    real, c_real = REALS[dtype]
    flags = [*FLAGS, f"-DREAL={real}"]
    cpu = next(l for l in open("/proc/cpuinfo") if l.startswith("flags"))
    key = hashlib.sha256((SOURCE.read_text() + " ".join(flags) + cpu).encode()).hexdigest()[:16]
    lib = BUILD / f"nbody-{key}.so"
    if not lib.exists():
        BUILD.mkdir(exist_ok=True)
        tmp = BUILD / f"{lib.name}.{os.getpid()}"            # atomic: several runs may start at once
        subprocess.run(["cc", *flags, str(SOURCE), "-o", str(tmp), "-lm"], check=True)
        os.replace(tmp, lib)
    fly = ctypes.CDLL(str(lib)).fly_batch
    i, d, p = ctypes.c_long, c_real, ctypes.c_void_p
    fly.argtypes = [i, i, i, i, p, p, p, p, p, d, d, i, p, p, ctypes.c_int]
    fly.restype = ctypes.c_int
    return fly


def fly(q, v, m, src, msrc, spec, slopes=False):
    """Fly B systems (all tensors float64 or all float32; shapes as in orrery.flight) and return the final q, v,
    plus, with slopes, the accumulated momenta conjugate to the masses: pi_m (B, N) and
    pi_s (B, P) (None without sources). The inputs are not modified."""
    B, N, _ = q.shape
    P = 0 if src is None else src.shape[1]
    q, v = (t.contiguous().clone() for t in (q, v))
    m, src, msrc = (None if t is None else t.contiguous() for t in (m, src, msrc))
    for t in (q, v, m, src, msrc):
        if t is not None and t.dtype != q.dtype:
            raise TypeError(f"all tensors must have the same precision, got {q.dtype} and {t.dtype}")
    pi_m = torch.empty(B, N, dtype=q.dtype) if slopes else None
    pi_s = torch.empty(B, P, dtype=q.dtype) if slopes and P else None
    ptr = lambda t: None if t is None else t.data_ptr()
    failed = _library(q.dtype)(B, N, spec.n_massive, P, ptr(q), ptr(v), ptr(m), ptr(src), ptr(msrc), spec.eps, spec.dt,
                        spec.n_steps, ptr(pi_m), ptr(pi_s), torch.get_num_threads())
    if failed:
        raise MemoryError("nbody.c could not allocate memory")
    return (q, v, pi_m, pi_s) if slopes else (q, v)
