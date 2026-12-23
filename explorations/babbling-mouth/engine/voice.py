"""Python access to the voice engine (voice.cpp)."""
import ctypes as C
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_lib = C.CDLL(os.path.join(HERE, "libvoice.so"))

FS, FRAME, NV = 24000, 120, 40
FPS = FS // FRAME                      # 200 control frames per second
ART = ["JAW", "TBX", "TBY", "TTX", "TTY", "TRT", "LAP", "LPR", "VEL", "LAR", "TCH"]
CTL = ART + ["GLO", "F0", "PLU"]
IDX = {n: i for i, n in enumerate(CTL)}
NART, NCTL = len(ART), len(CTL)
LANES = _lib.vt_lanes()

ANAT_FIELDS = ["pharynx", "oral", "depth", "nose", "fold_len", "fold_scale", "f_nat", "palate_dome",
               "wall", "tremor", "noise", "loud", "larynx_tube"]
POSE_FIELDS = ["bx", "by", "rb", "tx", "ty", "rt", "rx", "ry", "rr", "jaw", "lip", "pro", "port", "larynx",
               "chan", "lix", "liy", "flx", "fly", "drop"]


class Anatomy(C.Structure):
    _fields_ = [(n, C.c_float) for n in ANAT_FIELDS]

    def copy(self, **kw):
        a = Anatomy(*[getattr(self, n) for n in ANAT_FIELDS])
        for k, v in kw.items():
            if k not in ANAT_FIELDS:
                raise KeyError(k)
            setattr(a, k, v)
        return a


_f = np.ctypeslib.ndpointer(dtype=np.float32, flags="C_CONTIGUOUS")
_u = np.ctypeslib.ndpointer(dtype=np.uint32, flags="C_CONTIGUOUS")
_lib.vt_default_anatomy.argtypes = [C.POINTER(Anatomy)]
_lib.vt_synth.argtypes = [C.POINTER(Anatomy), _u, C.c_int, _f, C.c_int, _f]
_lib.vt_trace.argtypes = [C.POINTER(Anatomy), _u, C.c_int, _f, C.c_int, _f]
_lib.vt_impulse.argtypes = [_f, _f, _f, C.c_int, C.c_int, _f, C.c_int]
_lib.vt_geometry.argtypes = [_f, C.POINTER(Anatomy), _f, _f, C.POINTER(C.c_float), _f]


def adult():
    a = Anatomy()
    _lib.vt_default_anatomy(C.byref(a))
    return a


def substeps(anats):
    """Internal steps per output sample that keep the shortest cell stable."""
    shortest = min(min(a.pharynx * 0.345, a.oral * 0.42, a.nose * 0.57) for a in anats)
    return max(4, int(np.ceil(35200 / 24000 / (shortest * 0.86))))   # tested with wild random movements


def _pad(ctl, anats, seeds):
    ctl = np.ascontiguousarray(ctl, np.float32)
    if ctl.ndim == 2:
        ctl = ctl[None]
    n = len(ctl)
    assert n <= LANES and ctl.shape[2] == NCTL, ctl.shape
    anats = [adult()] * n if anats is None else (list(anats) if isinstance(anats, (list, tuple)) else [anats] * n)
    seeds = np.arange(1, n + 1) if seeds is None else np.broadcast_to(np.asarray(seeds), (n,))
    pad = LANES - n
    full = np.concatenate([ctl, np.repeat(ctl[-1:], pad, 0)]) if pad else ctl
    arr = (Anatomy * LANES)(*(anats + [anats[-1]] * pad))
    sd = np.concatenate([seeds, np.zeros(pad, int)]).astype(np.uint32) + 17
    return np.ascontiguousarray(full, np.float32), arr, sd, n, substeps(anats)


def synth(ctl, anat=None, seeds=None):
    """ctl: [voices, frames, NCTL] (or [frames, NCTL]) -> audio [voices, frames*FRAME] at 24 kHz."""
    single = np.ndim(ctl) == 2
    c, arr, sd, n, sub = _pad(ctl, anat, seeds)
    out = np.empty((LANES, c.shape[1] * FRAME), np.float32)
    _lib.vt_synth(arr, sd, sub, c, c.shape[1], out)
    return out[0].copy() if single else out[:n].copy()


def synth_many(ctls, anat=None, seeds=None):
    """Any number of equally long voices."""
    outs = []
    for i in range(0, len(ctls), LANES):
        an = anat[i:i + LANES] if isinstance(anat, (list, tuple)) else anat
        sd = None if seeds is None else np.asarray(seeds)[i:i + LANES]
        outs.append(synth(np.asarray(ctls[i:i + LANES]), an, sd))
    return np.concatenate(outs)


def trace(ctl, anat=None, seed=1):
    """audio, glottal area, glottal flow, pressure below folds, mouth pressure, pitch, tension, fold position"""
    c, arr, sd, n, sub = _pad(ctl, anat, [seed])
    out = np.empty((c.shape[1] * FRAME, 8), np.float32)
    _lib.vt_trace(arr, sd, sub, c, c.shape[1], out)
    return out


def geometry(art, anat=None):
    a = anat or adult()
    A, dx, pose = np.zeros(NV, np.float32), np.zeros(NV, np.float32), np.zeros(20, np.float32)
    vp = C.c_float()
    v = np.zeros(NCTL, np.float32)
    v[:len(art)] = art
    _lib.vt_geometry(v, C.byref(a), A, dx, C.byref(vp), pose)
    return A, dx, vp.value, dict(zip(POSE_FIELDS, pose.tolist()))


def impulse(A, dx, vp=0.0, n=4096, walls=True, sub=None):
    """Lip (plus nose) flow after a flow impulse at the glottis, for fixed shapes.
    A, dx: [NV] or [shapes, NV]; vp: area of the port to the nose (scalar or per shape)."""
    A, dx = np.asarray(A, np.float32), np.asarray(dx, np.float32)
    single = A.ndim == 1
    A, dx = np.atleast_2d(A), np.atleast_2d(dx)
    vp = np.broadcast_to(np.asarray(vp, np.float32), (len(A),))
    sub = sub or max(4, int(np.ceil(35200 / 24000 / (dx.min() * 0.70))))
    outs = []
    for i in range(0, len(A), LANES):
        k = len(A[i:i + LANES]); idx = np.minimum(np.arange(LANES), k - 1) + i
        o = np.empty((LANES, n), np.float32)
        _lib.vt_impulse(np.ascontiguousarray(A[idx]), np.ascontiguousarray(dx[idx]), np.ascontiguousarray(vp[idx]), sub, n, o, int(walls))
        outs.append(o[:k])
    o = np.concatenate(outs)
    return o[0] if single else o


def transfer(A, dx, vp=0.0, n=4096, walls=True):
    h = impulse(A, dx, vp, n, walls)
    return np.fft.rfftfreq(4 * n, 1 / FS), np.fft.rfft(h, 4 * n)


def peaks(f, H, k=4, fmin=120, fmax=5500, drop=1.0):
    """Frequencies of the first k resonances of one transfer function (parabolic refinement)."""
    m = 20 * np.log10(np.abs(H) + 1e-12)
    i = np.where((m[1:-1] > m[:-2]) & (m[1:-1] >= m[2:]))[0] + 1
    i = [j for j in i if fmin < f[j] < fmax and m[j] - min(m[max(0, j - 40):j + 41]) > drop]
    out = []
    for j in i[:k]:
        a, b, c = m[j - 1], m[j], m[j + 1]
        out.append(f[j] + 0.5 * (a - c) / (a - 2 * b + c + 1e-12) * (f[1] - f[0]))
    return np.array(out + [np.nan] * (k - len(out)))


def formants(A, dx, vp=0.0, k=4, fmax=5500, walls=True, n=4096):
    f, H = transfer(A, dx, vp, n, walls)
    return peaks(f, H, k, fmax=fmax) if H.ndim == 1 else np.array([peaks(f, h, k, fmax=fmax) for h in H])


def neutral(frames, f0=120.0, pl=8.0, **kw):
    """Constant controls for a relaxed tract that is ready to voice."""
    base = dict(JAW=.35, TBX=.5, TBY=.5, TTX=.6, TTY=.42, TRT=.5, LAP=.5, LPR=.26, VEL=0., LAR=.5, TCH=0.,
                GLO=.3, F0=f0, PLU=pl)
    base.update(kw)
    c = np.zeros((frames, NCTL), np.float32)
    for n, v in base.items():
        c[:, IDX[n]] = v
    return c
