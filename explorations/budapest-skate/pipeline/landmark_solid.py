"""Makes the collision meshes of finished landmarks again, without baking their light: seconds instead of many minutes for each.

    python landmark_solid.py <folder> name             reads web/data/landmarks/<name>.bin, writes <folder>/<name>.bin

Runs landmarks/<name>.py with the light left out, up to the point where kit.export knows its solids (kit.solids), and puts these into a copy of the finished file: only the arrays
cv, ci (collision mesh) and nv, ni (not solid on purpose) are new, all others stay byte for byte (container.replace).  The file must come from the script as it is now: the place, the cuts and
pads and the triangles of the old collision mesh are compared, and a difference is an error; then the landmark has to be exported in full.
"""
import runpy
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "landmarks")]
import numpy as np  # noqa: E402

import common  # noqa: E402
import container  # noqa: E402
import kit  # noqa: E402
import kit.kit as K  # noqa: E402
from kit.site import Site  # noqa: E402

write = container.write                                            # some of the scripts put their own in its place
OUT, FROM = Path(sys.argv[1]), common.DATA / "landmarks"
AGREE = 0.98                                                       # share of the old collision mesh that must come from the levels of the script


def _keys(v, f):
    """One number for each triangle [m, 3] of the corners v [n, 3]; the order of its corners does not count."""
    q = v.astype(np.int64)[f] @ np.array([1, 1 << 17, 1 << 34])
    q.sort(axis=1)
    return q[:, 0] * 31 + q[:, 1] * 1009 + q[:, 2] * 65537


def _checked(name, meta, old, kits, unit, site, ground, cut, pads):
    place = {"x": round(site.o[0], 3), "y": round(ground, 3), "z": round(-site.o[1], 3), "yaw": round((180 - site.front) % 360, 3)}
    off = {k: (meta["place"][k], v) for k, v in place.items() if abs(meta["place"][k] - v) > 0.0015}
    if off or len(meta.get("cut", ())) != len(cut) or len(meta.get("pads", ())) != len(pads):
        raise ValueError(f"{name}: the file has another place, cut or pads than the script: {off}")
    if "cv" in old:
        have = np.concatenate([_keys(*K.collision(k, unit)) for k in kits])
        same = np.isin(_keys(old["cv"].reshape(-1, 3), old["ci"].reshape(-1, 3)), have).mean()
        if same < AGREE:
            raise ValueError(f"{name}: only {same:.1%} of the collision mesh in the file comes from the script as it is now; export it in full")


def _export(name, build, e=None, n=None, front=180, ground=None, out=None, solid_level=1, deck=(), cut=(), pads=(), **_):
    t = time.process_time()
    path = FROM / f"{name}.bin"
    for m in list(sys.modules.values()):                           # the finished file is not to be sorted again (landmarks/shared_group8.py)
        if hasattr(m, "squeeze_file"):
            m.squeeze_file = lambda path: 0
    if e is None:
        print(f"{name}: has no place of its own, left as it is")
        return
    meta, old = container.read(path)
    site = Site(e, n, front)
    ground = site.altitude() if ground is None else ground
    kits = [K._run(build, i) for i in range(max(1, solid_level) + 1)]
    _checked(name, meta, old, kits, meta["unit"], site, ground, cut, pads)
    new = K.solids(kits, solid_level, meta["unit"], site, ground, cut, pads, deck)
    container.write = write
    size, _ = container.replace(path, OUT / path.name, {"cv": None, "ci": None, "nv": None, "ni": None, **new})
    count = lambda a: (a[0] if isinstance(a, tuple) else a).size // 3 if a is not None else 0
    print(f"{name}: collision mesh {count(old.get('ci'))} -> {count(new.get('ci'))} triangles, {count(new.get('ni'))} not solid on purpose, {path.stat().st_size / 1024:.0f} -> {size / 1024:.0f} KB, "
          f"{time.process_time() - t:.1f} s", flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if OUT.resolve() == FROM.resolve():
        raise SystemExit("write into a folder of your own first, compare, then copy")
    K.export = kit.export = _export
    (name,) = sys.argv[2:]
    sys.argv = [str(HERE / "landmarks" / f"{name}.py")]
    runpy.run_path(sys.argv[0], run_name="__main__")
