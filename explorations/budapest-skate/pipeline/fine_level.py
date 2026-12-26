"""Makes only the fine level (0) of a finished landmark again: coarse levels, collision mesh and place stay as they are in the file.

    python fine_level.py <folder> name        reads web/data/landmarks/<name>.bin, writes <folder>/<name>.bin and .json

For changes of a script that concern only  k.lod == 0.  The script must define the materials of the file, in the same order.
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
CORNERS = ("v0", "v1", "v2", "cv", "nv")                          # arrays that are stored as differences, as in kit.export


def _export(name, build, *_, rays=(96, 48, 32), threads=2, **__):
    out = Path(sys.argv[1])
    meta, a = container.read(FROM / f"{name}.bin")
    k = K._run(build, 0)
    if [p["name"] for p in k.palette] != [p["name"] for p in meta["palette"]]:
        raise ValueError(f"{name}: the script has other materials than the file; export it in full")
    model, light = K.lit(k, 0, rays[0], threads)
    v, f = K.pack(model, k.palette, meta["unit"], light)
    old = meta["lods"][0]
    a["v0"], a["i0"] = v, K.index_array(f, len(v))
    meta["lods"][0] = {"vertices": len(v), "triangles": len(f)}
    container.write(out / f"{name}.bin", meta, {q: (x, "delta") if q in CORNERS else x for q, x in a.items()})
    (out / f"{name}.json").write_text(json.dumps(meta, separators=(",", ":")))
    print(f"{name}: level 0 {old['triangles']} -> {len(f)} triangles; {(FROM / f'{name}.bin').stat().st_size / 1024:.0f} -> {(out / f'{name}.bin').stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    folder, name = sys.argv[1:]
    Path(folder).mkdir(parents=True, exist_ok=True)
    if Path(folder).resolve() == FROM.resolve():
        raise SystemExit("write into a folder of your own first, compare, then copy")
    K.export = kit.export = _export
    runpy.run_path(str(HERE / "landmarks" / f"{name}.py"), run_name="__main__")
