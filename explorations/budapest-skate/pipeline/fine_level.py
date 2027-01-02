"""Makes only the fine level (0) of a finished landmark again, or the levels that are named: the other levels, the collision mesh and the place stay as they are in the file. The pads (heights of the
ground round it) are those of the script.

    python fine_level.py <folder> name [levels]        reads web/data/landmarks/<name>.bin, writes <folder>/<name>.bin and .json;   levels: 0 (default) or e.g. 012

For changes of a script that skaters cannot feel.  The script must define the materials of the file, in the same order; colours may differ and
new materials may follow at the end, then name all levels.
"""
import json
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "landmarks")]
import common  # noqa: E402
import container  # noqa: E402
import kit  # noqa: E402
import kit.kit as K  # noqa: E402
from kit import windows  # noqa: E402
from kit.site import Site  # noqa: E402

FROM = common.DATA / "landmarks"


def _export(name, build, e=None, n=None, front=180, ground=None, rays=(96, 48, 32), threads=2, pads=(), **_):
    out = Path(sys.argv[1])
    meta, a = container.read(FROM / f"{name}.bin")
    told, made = [], []
    for q in LEVELS:
        k = K._run(build, q)
        if [p["name"] for p in k.palette][:len(meta["palette"])] != [p["name"] for p in meta["palette"]]:
            raise ValueError(f"{name}: the script has other materials than the file; export it in full")
        if windows.unmeasured([{**p, "sized": True} for p in k.palette]) != windows.unmeasured([{**p, "sized": True} for p in meta["palette"]]) and LEVELS != [0, 1, 2]:
            raise ValueError(f"{name}: the script has other colours or more materials than the file; make all levels again (012)")
        model, light = K.lit(k, q, rays[q], threads)
        v, f = K.pack(model, k.palette, meta["unit"], light)
        made.append((q, v, f))
        told.append(f"level {q} {meta['lods'][q]['triangles']} -> {len(f)} triangles")
        meta["lods"][q] = {"vertices": len(v), "triangles": len(f)}
    sized = {i for i, p in enumerate(meta["palette"]) if p.get("sized")}
    if LEVELS == [0, 1, 2] or sized:                                # a file whose windows have no sizes yet gets them for all its levels from pack_landmarks.py
        corners, meta["palette"] = windows.measured([(v, f) for _, v, f in made], k.palette, name, None if LEVELS == [0, 1, 2] else sized)
    else:
        corners, meta["palette"] = [v for _, v, _ in made], k.palette
    for v, (q, _, f) in zip(corners, made):
        a[f"v{q}"], a[f"i{q}"] = v, K.index_array(f, len(v))
    if pads:                                                        # the ground beside a model may be led in another way; the ground step has to run after it
        if ground is None or abs(ground - meta["place"]["y"]) > 0.002:
            raise ValueError(f"{name}: the pads hang on the height of the model, which is {ground} in the script and {meta['place']['y']} in the file")
        s = Site(e, n, front)
        new = [[[[round(float(q), 3) for q in s.to_world(x, y)] for x, y in p], round(ground + z, 3)] for p, z in pads]
        told += [f"{len(meta['pads'])} -> {len(new)} pads"] if new != meta["pads"] else []
        meta["pads"] = new
    container.write(out / f"{name}.bin", meta, {q: x if isinstance(x, tuple) else (x, "delta") if x.ndim == 2 else x for q, x in a.items()})       # a tuple brings its filter; what came back in rows was stored as differences
    (out / f"{name}.json").write_text(json.dumps(meta, separators=(",", ":")))
    print(f"{name}: {', '.join(told)}; {(FROM / f'{name}.bin').stat().st_size / 1024:.0f} -> {(out / f'{name}.bin').stat().st_size / 1024:.0f} KB")
    return out / f"{name}.bin"


if __name__ == "__main__":
    folder, name = sys.argv[1:3]
    LEVELS = sorted(map(int, sys.argv[3])) if len(sys.argv) > 3 else [0]
    Path(folder).mkdir(parents=True, exist_ok=True)
    if Path(folder).resolve() == FROM.resolve():
        raise SystemExit("write into a folder of your own first, compare, then copy")
    K.export = kit.export = _export
    runpy.run_path(str(HERE / "landmarks" / f"{name}.py"), run_name="__main__")
