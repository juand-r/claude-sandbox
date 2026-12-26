"""Makes the collision meshes of finished landmarks again, without baking their light: seconds instead of many minutes for each.

    python mend_landmark.py <folder> name             reads web/data/landmarks/<name>.bin, writes <folder>/<name>.bin

Runs landmarks/<name>.py with the light left out, up to the point where kit.export knows its solids (kit.solids), and puts these into a copy of the finished file: only the arrays
cv, ci (collision mesh) and nv, ni (not solid on purpose) are new, all others stay byte for byte (container.replace).  The file must come from the script as it is now: the place and the corners
of the levels are compared, and a difference is an error; then the landmark has to be exported in full.
"""
import runpy
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "landmarks")]
import numpy as np  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

import common  # noqa: E402
import container  # noqa: E402
import kit  # noqa: E402
import kit.kit as K  # noqa: E402
from kit.site import Site  # noqa: E402

write = container.write                                            # some of the scripts put their own in its place
OUT, FROM = Path(sys.argv[1]), common.DATA / "landmarks"
AGREE, SAME, MOVED = 0.98, 0.01, 0.1                               # share of the corners of each level of the script that the file must have; metres between corners that are the same;
                                                                   # metres by which the ground may have moved since the export


def _checked(name, meta, old, kits, unit, site, ground):
    """Raises when the file is not of this script.  -> units by which the file stands higher than the model of the script: the terrain, from which some models take their heights, may have
    been measured again since."""
    place = {"x": round(site.o[0], 3), "y": round(ground, 3), "z": round(-site.o[1], 3), "yaw": round((180 - site.front) % 360, 3)}
    off = {k: (meta["place"][k], v) for k, v in place.items() if abs(meta["place"][k] - v) > (MOVED if k == "y" else 0.0015)}
    if off:
        raise ValueError(f"{name}: the file has another place than the script: {off}")
    moved = 0
    for i, k in enumerate(kits):
        script = K.collision(k, unit)[0].reshape(-1, 3).astype(float)
        if len(script):
            tree = cKDTree(old[f"v{i}"][:, :3].astype(float))
            up = float(np.median(old[f"v{i}"][tree.query(script)[1], 1] - script[:, 1]))
            same = (tree.query(script + (0, up, 0))[0] * unit < SAME).mean()
            if same < AGREE or abs(up * unit) > MOVED:
                raise ValueError(f"{name}: only {same:.1%} of the corners of level {i} of the script are in the file, which stands {up * unit:.3f} m higher; export it in full")
            moved = up
    return round(moved)


def _export(name, build, e=None, n=None, front=180, ground=None, out=None, solid_level=1, ways=(), **_):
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
    up = _checked(name, meta, old, kits, meta["unit"], site, ground)
    local = lambda line: [(*site.to_local(e, n), *rest) for e, n, *rest in line]                             # the ground round it as the file has it, in the frame of the kit
    new = K.solids(kits, solid_level, meta["unit"], site, ground, [local(p) for p in meta.get("cut", ())], [(local(p), z - ground) for p, z in meta.get("pads", ())],
                   [local(line) for line in meta.get("deck", ())], ways)
    for v in {"cv", "nv"} & set(new):
        new[v][0][:, 1] += up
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
