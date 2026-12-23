"""Surface textures of the game: scans and code-made surfaces -> DATA/tex (WebP files and materials.json).

Usage: materials.py [layer ...]     without names everything is made; layers whose recipe has not changed are taken from BUILD/tex.
The other pictures (hatching, noise, water, grime, leaves) come from materials_extra.py.

Two files for each layer, n = 512 or 256 texels (materials_layers.texels):
  <name>_a.webp   512 x 512, colour: albedo in sRGB
  <name>_b.webp   2 n x 1.5 n, grey: normal x | normal y in the upper n rows; roughness | ao | height | tint in the lower n / 2 rows, each n / 2 x n / 2.
Why not two RGBA files: WebP stores colour at half the resolution and mixes the channels.  Normals kept in red and green lose their fine grain; kept as grey
pictures they are sharper and the files smaller.  The game unpacks them into its texture arrays with one draw per layer (docs/sources/materials.md).
"""
import hashlib
import inspect
import json
import re
import sys

import numpy as np

import common
import materials_fetch
import materials_gen
import materials_layers as table
import materials_lib as lib
import materials_webp as webp
from materials_lib import N, linear, shrink, srgb

OUT = common.DATA / "tex"
CACHE = common.BUILD / "tex"
QUALITY_A, MOST_A = 74, 60_000                                     # by eye, see docs; bytes above which the quality is lowered: grass and gravel hide coarse steps
QUALITY_B, MOST_B = 62, {512: 110_000, 256: 42_000}
LOWER, LOWEST = 0.72, 16
FULL = 0.96                                                        # normals are stretched so that nearly all of them fill this share of the range
LARGEST_GAIN = 8.0
OWN = "own work"                                                   # licence of what is drawn by code alone
CAVITY = 0.6                                                       # share of the shade in hollows that the game mixes into the colour (web/src/core/materials.js)


def bytes_of(a):
    return np.uint8(np.round(np.clip(a, 0, 1) * 255))


def fit(picture, quality, most):
    """WebP file, with a lower quality if it would become larger than `most` bytes."""
    data = webp.encode(picture, quality)
    while len(data) > most and quality * LOWER > LOWEST:
        quality *= LOWER
        data = webp.encode(picture, quality)
    return data


def coarser(m, n):
    """Normals at n texels: slopes are averaged, and what the average loses widens the highlight."""
    gx, gy = lib.to_slopes(m["normal"])
    sx, sy = shrink(gx, n), shrink(gy, n)
    lost = np.maximum(shrink(gx * gx + gy * gy, n) - sx * sx - sy * sy, 0)
    return lib.from_slopes(sx, sy), np.clip(shrink(m["rough"], n) ** 4 + lost, 0, 1) ** 0.25


def pack(m, n):
    """Layer -> the two pictures, and the numbers needed to read them."""
    normal, rough = (m["normal"], m["rough"]) if n == N else coarser(m, n)
    gain = float(np.clip(FULL / max(np.percentile(np.abs(normal), 99.8), 1e-3), 1.0, LARGEST_GAIN))
    h = m["height"] - m["height"].mean()
    reach = float(max(np.percentile(np.abs(h), 99.7) / 0.47, 1e-4))                                # metres for a change of the height value by 1
    small = lambda a: shrink(a.astype(np.float32), n // 2)
    tint = m.get("tint", np.ones((N, N), np.float32))
    b = np.vstack([np.hstack([0.5 + 0.5 * gain * normal[..., k] for k in (0, 1)]), np.hstack([small(a) for a in (rough, m["ao"], 0.5 + h / reach, tint)])])
    return bytes_of(srgb(m["albedo"])), np.repeat(bytes_of(b)[..., None], 3, 2), {"normal": round(1 / gain, 4), "height": round(reach, 5)}


def unpack(a, b, numbers):
    """What the loader of the game does, at 512 texels.  a, b: uint8 pictures."""
    b = b[..., 1].astype(np.float32) / 255
    n = b.shape[1] // 2
    low = [lib.grow(b[n:, k * n // 2:(k + 1) * n // 2], N) for k in range(4)]
    normal = np.dstack([b[:n, :n], b[:n, n:]]) * 2 - 1
    normal = normal if n == N else lib.grow(normal, N)
    return {"albedo": linear(a[..., :3].astype(np.float32) / 255), "normal": normal * numbers["normal"], "rough": low[0], "ao": low[1], "height": (low[2] - 0.5) * numbers["height"],
            "tint": low[3]}


def recipe(e):
    """Changes when anything changes that the layer depends on."""
    parts = [repr(e), inspect.getsource(table.scan), inspect.getsource(table.finish), inspect.getsource(lib), inspect.getsource(materials_fetch)]
    if ":" not in e.source:
        parts.append(inspect.getsource(materials_gen))
    return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:16]


def finished(e):
    """The same for the files."""
    parts = [recipe(e), table.texels(e), QUALITY_A, MOST_A, QUALITY_B, MOST_B, LOWER, LOWEST, FULL, LARGEST_GAIN, inspect.getsource(pack), inspect.getsource(coarser), inspect.getsource(fit), inspect.getsource(webp)]
    return hashlib.sha256("\n".join(map(str, parts)).encode()).hexdigest()[:16]


def layer(e):
    path, key = CACHE / f"{e.name}.npz", recipe(e)
    if path.exists():
        z = np.load(path)
        if str(z["key"]) == key:
            return {k: z[k].astype(np.float32) for k in z.files if k != "key"}
    m = table.build(e)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, key=key, **{k: v.astype(np.float16) if k != "height" else v for k, v in m.items()})
    return m


def entry(e, back, numbers, sizes):
    out = {"name": e.name, "size": e.size, "texels": table.texels(e), "albedo": [round(float(v), 4) for v in back["albedo"].mean((0, 1))], "rough": round(float(back["rough"].mean()), 3),
           "metal": e.metal, "tint": e.tint, "normal": numbers["normal"], "height": numbers["height"], "bytes": sizes}
    if e.tint and back["tint"].min() < 0.5:                        # bare patches lie lower than whole plaster: tint = smoothstep(first, second, height value)
        value = back["height"] / numbers["height"] + 0.5
        out["tint_above"] = [round(float(np.percentile(value[back["tint"] < 0.1], 90)), 3), round(float(np.percentile(value[back["tint"] > 0.9], 10)), 3)]
        w = back["tint"][..., None]
        out["albedo_tinted"] = [round(float(v), 4) for v in (back["albedo"] * w).sum((0, 1)) / w.sum()]
    assets = [a for a in [e.source, *e.extra] if ":" in a]
    out["source"] = ([] if ":" in e.source else ["made by code"]) + [materials_fetch.page(a) for a in assets]
    out["licence"] = "CC0 1.0" if assets else OWN
    return out


def mean_in_game(name, numbers):
    """Mean colour of the layer as the game stores it, darkened in the hollows (CAVITY in web/src/core/materials.js); the shaders divide by it.  With bare patches also
    the mean of the plaster alone."""
    back = unpack(*(webp.decode((OUT / f"{name}_{k}.webp").read_bytes()) for k in "ab"), numbers)
    c, w = back["albedo"] * (1 - CAVITY + CAVITY * back["ao"])[..., None], back["tint"][..., None]
    out = {"mean": [round(float(v), 4) for v in c.mean((0, 1))]}
    return {**out, "mean_tinted": [round(float(v), 4) for v in (c * w).sum((0, 1)) / w.sum()]} if "tint_above" in numbers else out


def numbered(rows):
    """Order in the table = layer; slot = place among the layers of the same size, which share a pair of texture arrays."""
    count = {}
    for i, r in enumerate(rows):
        r["layer"], r["slot"] = i, count.get(r["texels"], 0)
        count[r["texels"]] = r["slot"] + 1
    return count


def read_manifest():
    path = OUT / "materials.json"
    return json.loads(path.read_text()) if path.exists() else {}


def write_manifest(part, content):
    """Replaces one part of materials.json: "layers" (a list) or some entries of "extras"."""
    whole = read_manifest()
    if part == "extras":
        content = {**whole.get("extras", {}), **content}
    whole[part] = content
    text = json.dumps({"texels": N, **{k: whole[k] for k in ("arrays", "layers", "extras") if k in whole}}, indent=1)
    (OUT / "materials.json").write_text(re.sub(r"\[\n\s+([^\[\]{}]*?)\n\s+\]", lambda m: "[" + re.sub(r"\s*\n\s*", " ", m[1]) + "]", text))        # short lists on one line


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    unknown = set(names) - {e.name for e in table.LAYERS}
    if unknown:
        raise SystemExit(f"no such layer: {sorted(unknown)}")
    old = {x["name"]: x for x in read_manifest().get("layers", [])}
    rows = []
    for e in table.LAYERS:
        n, key = table.texels(e), finished(e)
        done = old.get(e.name, {}).get("recipe") == key and all((OUT / f"{e.name}_{k}.webp").exists() for k in "ab")
        if done or names and e.name not in names:
            if e.name not in old:
                raise SystemExit(f"{e.name} has never been made: run without names once")
            rows.append(old[e.name])
            continue
        m = layer(e)
        a, b, numbers = pack(m, n)
        files = {"a": fit(a, QUALITY_A, MOST_A), "b": fit(b, QUALITY_B, MOST_B[n])}
        for k, data in files.items():
            (OUT / f"{e.name}_{k}.webp").write_bytes(data)
        back = unpack(webp.decode(files["a"]), webp.decode(files["b"]), numbers)
        rows.append(dict(entry(e, back, numbers, [len(files["a"]), len(files["b"])]), recipe=key))
        off = [np.degrees(np.sqrt((d ** 2).sum(-1).mean())) for d in (back["normal"] - m["normal"], m["normal"])]
        print(f"{e.name:18s} {n} {len(files['a']) / 1000:5.0f} + {len(files['b']) / 1000:4.0f} KB  normals {off[0]:.1f} of {off[1]:.1f} degrees, x{1 / numbers['normal']:.1f}  "
              f"colour off by {np.abs(srgb(back['albedo']) - srgb(m['albedo'])).mean() * 255:.1f}/255", flush=True)
    for r in rows:
        if "mean" not in r:
            r.update(mean_in_game(r["name"], r))
    count = numbered(rows)
    write_manifest("arrays", {str(n): k for n, k in count.items()})
    write_manifest("layers", rows)
    memory = sum(k * 2 * 4 * n * n * 4 / 3 for n, k in count.items())
    print(f"{len(rows)} layers, {count}: {sum(sum(r['bytes']) for r in rows) / 1e6:.2f} MB to download, {memory / 1e6:.0f} MB on the graphics card")


if __name__ == "__main__":
    main(sys.argv[1:])
    if not sys.argv[1:]:
        import materials_extra                                     # not at the top: it takes helpers from this module
        materials_extra.main([])
