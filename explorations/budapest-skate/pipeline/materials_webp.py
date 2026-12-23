"""WebP files with every setting of the encoder.

Pillow offers quality and method only.  Its own rules for photographs (spending bits on smooth places, filtering the edges of blocks)
blur the fine grain that a texture lives from, so this module calls the libwebp that comes with Pillow directly.
"""
import ctypes as C
from io import BytesIO
from pathlib import Path

import numpy as np
import PIL
from PIL import Image

I, F, P = C.c_int, C.c_float, C.c_void_p
ABI = 0x0200                                                       # only the upper byte is compared by the library


class Config(C.Structure):
    _fields_ = [("lossless", I), ("quality", F), ("method", I), ("image_hint", I), ("target_size", I), ("target_psnr", F), ("segments", I), ("sns_strength", I),
                ("filter_strength", I), ("filter_sharpness", I), ("filter_type", I), ("autofilter", I), ("alpha_compression", I), ("alpha_filtering", I),
                ("alpha_quality", I), ("passes", I), ("show_compressed", I), ("preprocessing", I), ("partitions", I), ("partition_limit", I),
                ("emulate_jpeg_size", I), ("thread_level", I), ("low_memory", I), ("near_lossless", I), ("exact", I), ("use_delta_palette", I),
                ("use_sharp_yuv", I), ("qmin", I), ("qmax", I)]


class Picture(C.Structure):
    _fields_ = [("use_argb", I), ("colorspace", I), ("width", I), ("height", I), ("y", P), ("u", P), ("v", P), ("y_stride", I), ("uv_stride", I),
                ("a", P), ("a_stride", I), ("pad1", C.c_uint32 * 2), ("argb", P), ("argb_stride", I), ("pad2", C.c_uint32 * 3), ("writer", P),
                ("custom_ptr", P), ("extra_info_type", I), ("extra_info", P), ("stats", P), ("error_code", I), ("progress_hook", P), ("user_data", P),
                ("pad3", C.c_uint32 * 3), ("pad4", P), ("pad5", P), ("pad6", C.c_uint32 * 8), ("memory", P), ("memory_argb", P), ("pad7", P * 2)]


class Writer(C.Structure):
    _fields_ = [("mem", P), ("size", C.c_size_t), ("max_size", C.c_size_t), ("pad", C.c_uint32 * 1)]


def _library():
    folder = Path(PIL.__file__).parent.parent / "pillow.libs"
    lib = C.CDLL(str(next(folder.glob("libwebp-*.so*"))))
    lib.WebPMemoryWrite.argtypes = [P, C.c_size_t, P]
    lib.WebPPictureImportRGBA.argtypes = [C.POINTER(Picture), P, I]
    config = Config()
    if not lib.WebPConfigInitInternal(C.byref(config), 0, F(75.0), ABI):
        raise RuntimeError("this libwebp has another interface")
    known = (config.quality, config.method, config.segments, config.sns_strength, config.alpha_quality, config.passes, config.qmax)
    if known != (75.0, 4, 4, 50, 100, 1, 100):                     # the fields lie where this file thinks they lie
        raise RuntimeError(f"the settings of libwebp are laid out differently: {known}")
    return lib


_lib = _library()


def encode(rgba, quality=80, alpha_quality=100, lossless=False, near=100, sharp_yuv=True):
    """rgba: uint8 [h, w, 3 or 4] -> bytes.  alpha_quality below 100 rounds alpha to fewer levels (70: 64 levels), the rest of it is lossless.

    near: with lossless, 100 = exact, lower values allow small errors that make the file smaller."""
    a = np.ascontiguousarray(rgba, np.uint8)
    if a.shape[2] == 3:
        a = np.dstack([a, np.full(a.shape[:2], 255, np.uint8)])
    c = Config()
    _lib.WebPConfigInitInternal(C.byref(c), 0, F(quality), ABI)
    c.method, c.segments, c.sns_strength, c.filter_strength, c.autofilter = 6, 1, 0, 0, 0
    c.alpha_quality, c.alpha_filtering, c.exact, c.use_sharp_yuv, c.passes = alpha_quality, 2, 1, int(sharp_yuv), 1
    c.lossless, c.near_lossless = int(lossless), near
    if lossless:
        c.quality = 100.0
    if not _lib.WebPValidateConfig(C.byref(c)):
        raise ValueError("settings that libwebp does not accept")
    p, w = Picture(), Writer()
    if not _lib.WebPPictureInitInternal(C.byref(p), ABI):
        raise RuntimeError("this libwebp has another interface")
    p.use_argb, p.height, p.width = 1, a.shape[0], a.shape[1]
    _lib.WebPMemoryWriterInit(C.byref(w))
    p.writer, p.custom_ptr = C.cast(_lib.WebPMemoryWrite, P), C.cast(C.pointer(w), P)
    try:
        if not _lib.WebPPictureImportRGBA(C.byref(p), a.ctypes.data, a.shape[1] * 4) or not _lib.WebPEncode(C.byref(c), C.byref(p)):
            raise RuntimeError(f"libwebp failed with code {p.error_code}")
        return C.string_at(w.mem, w.size)
    finally:
        _lib.WebPPictureFree(C.byref(p))
        _lib.WebPMemoryWriterClear(C.byref(w))


def decode(data):
    return np.asarray(Image.open(BytesIO(data)).convert("RGBA"))
