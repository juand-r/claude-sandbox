"""Makes only the fine level (0) of a finished landmark again, or the levels that are named: the other levels, the collision mesh and the place stay as they are in the file.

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

FROM = common.DATA / "landmarks"


def _export(name, build, *_, rays=(96, 48, 32), threads=2, **__):
    out = Path(sys.argv[1])
    meta, a = container.read(FROM / f"{name}.bin")
    told = []
    for q in LEVELS:
        k = K._run(build, q)
        if [p["name"] for p in k.palette][:len(meta["palette"])] != [p["name"] for p in meta["palette"]]:
            raise ValueError(f"{name}: the script has other materials than the file; export it in full")
        if k.palette != meta["palette"] and LEVELS != [0, 1, 2]:
            raise ValueError(f"{name}: the script has other colours or more materials than the file; make all levels again (012)")
        model, light = K.lit(k, q, rays[q], threads)
        v, f = K.pack(model, k.palette, meta["unit"], light)
        told.append(f"level {q} {meta['lods'][q]['triangles']} -> {len(f)} triangles")
        a[f"v{q}"], a[f"i{q}"] = v, K.index_array(f, len(v))
        meta["lods"][q] = {"vertices": len(v), "triangles": len(f)}
    meta["palette"] = k.palette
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
