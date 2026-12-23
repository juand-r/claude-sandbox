"""Compile orrery/nbody.c on first use and call it with torch tensors.

The library is built with the system's C compiler for this machine's processor and kept in
orrery/_build/ under a name that contains a hash of the source, the flags and the processor's
features, so a change of any of them triggers a rebuild. It is compiled with -c and linked in
a second step without -ffast-math: linking a shared library with -ffast-math can add start-up
code that sets flush-to-zero for the whole process when the library is loaded (clang does).
"""
import ctypes
import functools
import hashlib
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
SOURCE, BUILD = HERE / "nbody.c", HERE / "_build"
REALS = {torch.float64: ("double", ctypes.c_double), torch.float32: ("float", ctypes.c_float)}
# -fno-finite-math-only: with -ffast-math alone, NaN source masses act as zero and distances beyond
# 1.8e19 give NaN
FLAGS = ["-O3", "-march=native", "-ffast-math", "-fno-finite-math-only", "-mprefer-vector-width=512", "-fopenmp",
         "-fPIC"]
LINK_FLAGS = ["-shared", "-fopenmp"]
NEEDS = "the C simulator needs x86 Linux with a C compiler (cc); engine=\"torch\" works everywhere"


def _cpu_flags():
    """The flags line of /proc/cpuinfo: the processor's features, part of the library's key."""
    cpuinfo = Path("/proc/cpuinfo")
    text = cpuinfo.read_text() if cpuinfo.exists() else ""
    lines = [l for l in text.splitlines(keepends=True) if l.startswith("flags")]
    if not lines:
        raise RuntimeError(f"/proc/cpuinfo is missing or has no flags line: {NEEDS}")
    return lines[0]


def _build(text, flags, lib):
    """Compile the C source text into the shared library lib. The library is written under a
    unique temporary name and renamed when complete, so several runs may build it at once."""
    if shutil.which("cc") is None:
        raise RuntimeError(f"no C compiler found: {NEEDS}")
    BUILD.mkdir(exist_ok=True)
    temporary = []
    for suffix in (".o", ".so.tmp"):
        fd, name = tempfile.mkstemp(dir=BUILD, prefix=f"{lib.stem}-", suffix=suffix)
        os.close(fd)
        temporary.append(name)
    obj, tmp = temporary
    try:
        subprocess.run(["cc", *flags, "-c", "-x", "c", "-", "-o", obj], input=text, text=True, check=True)
        subprocess.run(["cc", *LINK_FLAGS, obj, "-o", tmp, "-lm"], check=True)
        os.chmod(tmp, 0o755)                                   # mkstemp made it private to its owner
        with open(tmp, "rb") as f:
            os.fsync(f.fileno())
        os.replace(tmp, lib)
    finally:                                                   # errors still propagate
        for name in temporary:
            if os.path.exists(name):
                os.remove(name)


@functools.cache
def _library(dtype):
    real, c_real = REALS[dtype]
    flags = [*FLAGS, f"-DREAL={real}"]
    text = SOURCE.read_text()
    key = hashlib.sha256((text + " ".join(flags + LINK_FLAGS) + _cpu_flags()).encode()).hexdigest()[:16]
    lib = BUILD / f"nbody-{key}.so"
    if not lib.exists():
        _build(text, flags, lib)
    fly = ctypes.CDLL(str(lib)).fly_batch
    i, d, p = ctypes.c_long, c_real, ctypes.c_void_p
    fly.argtypes = [i, i, i, i, p, p, p, p, p, d, d, i, p, p, ctypes.c_int]
    fly.restype = ctypes.c_int
    return fly


def _check_layout(name, t, shape, dtype):
    """Raise unless t is what nbody.c reads through its pointer: contiguous, of this shape."""
    if tuple(t.shape) != shape:
        raise ValueError(f"{name} must have shape {shape}, got {tuple(t.shape)}")
    if t.dtype != dtype:
        raise TypeError(f"all tensors must have the same precision, got {dtype} and {t.dtype} ({name})")
    if not t.is_contiguous():
        raise ValueError(f"{name} must be contiguous")


def fly(q, v, m, src, msrc, spec, slopes=False):
    """Fly B systems (all tensors float64 or all float32) and return the final q, v, plus, with
    slopes, the accumulated momenta conjugate to the masses: pi_m (B, N) and pi_s (B, P) (None
    without sources). Shapes: q, v (B, N, 3), m (B, N), src (B, P, 3), msrc (B, P), or src =
    msrc = None; inputs of any memory layout are made contiguous first, and are not modified.
    Not differentiable: no input may require a gradient while gradients are enabled."""
    tensors = {"q": q, "v": v, "m": m, "src": src, "msrc": msrc}
    if torch.is_grad_enabled() and any(t is not None and t.requires_grad for t in tensors.values()):
        raise ValueError("nbody.fly is not differentiable: call it under torch.no_grad(), or use orrery.flight.fly")
    if (src is None) != (msrc is None):
        raise ValueError("give both src and msrc, or neither")
    if q.dim() != 3:
        raise ValueError(f"q must have shape (B, N, 3), got {tuple(q.shape)}")
    B, N, _ = q.shape
    if src is not None and src.dim() != 3:
        raise ValueError(f"src must have shape (B, P, 3), got {tuple(src.shape)}")
    P = 0 if src is None else src.shape[1]
    if not 0 <= spec.n_massive <= N:
        raise ValueError(f"spec.n_massive must be between 0 and N = {N}, got {spec.n_massive}")
    q, v = (t.contiguous().clone() for t in (q, v))
    m, src, msrc = (None if t is None else t.contiguous() for t in (m, src, msrc))
    shapes = {"q": (B, N, 3), "v": (B, N, 3), "m": (B, N), "src": (B, P, 3), "msrc": (B, P)}
    for name, t in zip(shapes, (q, v, m, src, msrc)):
        if t is not None:
            _check_layout(name, t, shapes[name], q.dtype)
    pi_m = torch.empty(B, N, dtype=q.dtype) if slopes else None
    pi_s = torch.empty(B, P, dtype=q.dtype) if slopes and src is not None else None
    ptr = lambda t: None if t is None else t.data_ptr()
    failed = _library(q.dtype)(B, N, spec.n_massive, P, ptr(q), ptr(v), ptr(m), ptr(src), ptr(msrc), spec.eps, spec.dt,
                        spec.n_steps, ptr(pi_m), ptr(pi_s), torch.get_num_threads())
    if failed:
        raise MemoryError("nbody.c could not allocate memory")
    return (q, v, pi_m, pi_s) if slopes else (q, v)
