"""Checks of the finished textures in DATA/tex.  Reads the files with OpenCV, which has its own WebP decoder, and measures them without the code that made them.

Usage: materials_check.py      prints a table and every failure; ends with an error if there is one.
"""
import gzip
import json
import sys

import cv2
import numpy as np

import common

TEX = common.DATA / "tex"
MOST_BYTES = 9_000_000
MOST_MEMORY = 90_000_000                                           # bytes of the texture arrays with mipmaps
# wanted brightness (linear) by the first part of the name
RANGES = {"plaster": (0.35, 0.60), "asphalt": (0.06, 0.12), "grass": (0.05, 0.10), "brick": (0.15, 0.25), "limestone": (0.30, 0.50), "sandstone": (0.30, 0.50), "granite": (0.30, 0.50),
          "marble": (0.30, 0.50), "rock": (0.30, 0.50)}
SEAM = 1.3                                                         # see jumps()
LEAST = 0.004                                                      # one step of 8 bits: smaller changes are not counted
LONG = 0.01                                                        # allowed share of slopes that compression has made longer than 1; the game has to limit them
LEAN = 1.8                                                         # degrees; tiles of a roof overlap and really lean, up to ROOF_LEAN
ROOF_LEAN = 4.0
AGREE = 0.35                                                       # least correlation of slopes with the heights, except on nearly flat surfaces
FLAT = 1.2                                                         # degrees
BLADES = {"grass_long"}                                            # its slopes are those of the single blades, its heights those of the top of the grass
SLOW = 0.09                                                        # largest allowed change of brightness between quarters of a tile
failures = []


def expect(ok, text):
    if not ok:
        failures.append(text)
    return ok


def linear(a):
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def picture(name):
    a = cv2.imread(str(TEX / name), cv2.IMREAD_UNCHANGED)
    if a is None:
        raise RuntimeError(f"{name} cannot be read")
    if a.shape[2] == 4:
        a = a[..., [2, 1, 0, 3]]
    else:
        a = a[..., ::-1]
    return a.astype(np.float64) / 255


def jumps(a):
    """Change over the edge of the tile against the largest change between neighbouring lines inside.  Joints of bricks or slabs may lie on the edge, so 1 is fine."""
    out = []
    for axis in (0, 1):
        d = np.abs(np.diff(a, axis=axis, append=np.take(a, [0], axis))).mean(axis=tuple(k for k in range(a.ndim) if k != axis))
        out.append(d[-1] / max(d[:-1].max(), LEAST))
    return max(out)


def pieces(a, n):
    return [a[y:y + n, x:x + n] for y in range(0, a.shape[0], n) for x in range(0, a.shape[1], n)]


def check_layer(e):
    a, b = picture(e["name"] + "_a.webp")[..., :3], picture(e["name"] + "_b.webp")[..., 1]
    n = e["texels"]
    expect(a.shape == (512, 512, 3) and b.shape == (3 * n // 2, 2 * n), f"{e['name']}: size of the pictures")
    colour = linear(a)
    mean = colour.mean((0, 1))
    bright = float(mean @ (0.2126, 0.7152, 0.0722))
    expect(np.abs(mean - e["albedo"]).max() < 0.004, f"{e['name']}: mean colour {mean} is not that of the manifest {e['albedo']}")
    normal = (np.dstack([b[:n, :n], b[:n, n:]]) * 2 - 1) * e["normal"]
    rough, ao, height, tint = pieces(b[n:], n // 2)[:4]
    expect(abs(rough.mean() - e["rough"]) < 0.01, f"{e['name']}: roughness")
    size = (normal ** 2).sum(-1)
    expect((size > 1).mean() < LONG, f"{e['name']}: {(size > 1).mean() * 100:.2f} % of the slopes are longer than 1")
    tilt, steep = np.degrees(np.abs(normal.mean((0, 1))).max()), np.degrees(np.sqrt(size.mean()))
    expect(tilt < (ROOF_LEAN if e["name"].startswith("roof_") else LEAN), f"{e['name']}: the surface leans by {tilt:.1f} degrees")
    # normals against the slopes of the height map: both must rise to the same side.  Softened a little, because 8 bits are coarse for the finest bumps
    soft = lambda q: cv2.GaussianBlur(q, (0, 0), 1.5, borderType=cv2.BORDER_REFLECT_101)
    small, h = soft(cv2.resize(normal, (n // 2, n // 2), interpolation=cv2.INTER_AREA)), soft(height)
    gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, 1, 0) - np.roll(h, -1, 0)
    slopes, bumps = -np.stack([gx, gy], -1), small - small.mean((0, 1))
    fit = float((slopes * bumps).sum() / max(np.sqrt((slopes ** 2).sum() * (bumps ** 2).sum()), 1e-9))
    expect(fit > AGREE or steep < FLAT or e["name"] in BLADES, f"{e['name']}: slopes and heights do not agree, {fit:.2f}")
    lum = colour @ (0.2126, 0.7152, 0.0722)
    quarters = cv2.resize(cv2.blur(np.tile(lum, (2, 2)), (128, 128))[128:640, 128:640], (16, 16), interpolation=cv2.INTER_AREA)
    slow = float(quarters.std() / lum.mean())
    expect(slow < SLOW, f"{e['name']}: slow changes of brightness of {slow:.3f}")
    seams = jumps(a), jumps(normal)
    expect(max(seams) < SEAM, f"{e['name']}: seam {seams}")
    for start, (lo, hi) in RANGES.items():
        if e["name"].startswith(start):
            expect(lo <= bright <= hi, f"{e['name']}: brightness {bright:.3f} outside {lo} to {hi}")
    if e["name"].startswith("plaster"):
        seen = np.array(e.get("albedo_tinted", e["albedo"]))
        expect(seen.max() / seen.min() < 1.06, f"{e['name']}: not neutral, {seen}")
    print(f"{e['name']:18s} {n} {e['size']:5.2f} m  {sum(e['bytes']) / 1000:4.0f} KB  brightness {bright:.3f}  slow {slow:.3f}  seam {seams[0]:.2f} {seams[1]:.2f}  steep {steep:4.1f}  slopes with heights {fit:.2f}  lean {tilt:.1f}")


def check_extras(x):
    h = x["hatch"]
    ink = pieces(picture(h["file"])[..., 1], h["side"])
    means = [float(a.mean()) for a in ink]
    lost = [float(np.maximum(a - b, 0).mean()) for a, b in zip(ink[:-1], ink[1:])]
    print("hatch: ink", np.round(means, 3), " ink that a darker tone loses", np.round(lost, 4), " seam", np.round([jumps(a) for a in ink], 2))
    expect(all(b - a > 0.08 for a, b in zip(means[:-1], means[1:])), "hatch: tones too close")
    expect(max(lost) < 0.012, "hatch: tones do not nest")
    expect(max(jumps(a) for a in ink) < SEAM, "hatch: seam")
    p = x["paper"]
    for name, a in zip(p["maps"], pieces(picture(p["file"])[..., 1], p["side"])):
        share = np.histogram(a, 8, (0, 1))[0] / a.size
        print(f"paper {name}: seam {jumps(a):.2f}, share of eight steps {np.round(share, 2)}")
        expect(jumps(a) < SEAM, f"paper {name}: seam")
        expect(np.abs(share - 0.125).max() < 0.06, f"paper {name}: values not evenly spread")
    b = picture(x["blue"]["file"])[..., 1]
    power = np.abs(np.fft.fft2(b - b.mean())) ** 2
    k = np.hypot(*np.meshgrid(np.fft.fftfreq(b.shape[0]), np.fft.fftfreq(b.shape[0])))
    slow = power[(k > 0) & (k < 0.1)].mean() / power.mean()
    print(f"blue noise: slow changes have {slow:.5f} of the average power (white noise: 1); mean {b.mean():.3f}")
    expect(slow < 0.01, "blue noise is not blue")
    c = x["clouds"]
    d = np.frombuffer(gzip.decompress((TEX / c["file"]).read_bytes()), np.uint8).reshape(c["shape"]).astype(np.float32)
    turn = [float(np.abs(np.take(d, 0, k) - np.take(d, -1, k)).mean() / np.abs(np.diff(d, axis=k)).mean()) for k in range(3)]
    print(f"clouds: mean {d.mean():.0f}, change over the seam against inside {np.round(turn, 2)}")
    expect(max(turn) < 1.4, "clouds: seam")
    w = x["water"]
    maps = [(a * 2 - 1) * w["range"] for a in pieces(picture(w["file"])[..., 1], w["side"])]
    print("water: mean and deviation", [(round(float(a.mean()), 3), round(float(a.std()), 2)) for a in maps], "seam", np.round([jumps(a) for a in maps], 2))
    expect(all(abs(a.mean()) < 0.05 for a in maps) and all(jumps(a) < SEAM for a in maps), "water: leaning or seam")
    g = x["grime"]
    for name, a in zip(g["maps"], pieces(picture(g["file"])[..., 1], g["side"])):
        side = float(np.abs(a[:, 0] - a[:, -1]).mean() / max(np.abs(np.diff(a, axis=1)).mean(0).max(), LEAST))
        print(f"grime {name}: mean {a.mean():.3f}, seam to the sides {side:.2f}, clean edge {a[0].mean() if name == 'splash' else a[-1].mean():.3f}")
        expect(side < SEAM, f"grime {name}: seam")
    f = x["leaves"]
    a, n = picture(f["file"]), picture(f["normals"])
    expect(a.shape == (f["side"], f["side"], 4) and n.shape[:2] == (f["side"], 2 * f["side"]), "leaves: size of the pictures")
    for name, q in zip(f["maps"], pieces(a, f["cell"])):
        rim = max(q[0, :, 3].max(), q[-1, :, 3].max(), q[:, 0, 3].max(), q[:, -1, 3].max())
        cover = (q[..., 3] > 0.5).mean()
        expect(rim < 0.05, f"leaves {name}: touches the edge of its cell")
        expect(cover > 0.01 or not name, f"leaves {name}: empty")
        print(f"leaves {name or '(empty)'}: covers {cover:.2f}", end="; ")
    print()


def main():
    m = json.loads((TEX / "materials.json").read_text())
    for e in m["layers"]:
        check_layer(e)
    check_extras(m["extras"])
    wanted = {"materials.json"} | {f"{e['name']}_{k}.webp" for e in m["layers"] for k in "ab"} | {x[k] for x in m["extras"].values() for k in ("file", "normals") if k in x}
    there = {p.name: p.stat().st_size for p in TEX.iterdir()}
    expect(set(there) == wanted, f"files missing {sorted(wanted - set(there))}, not in the manifest {sorted(set(there) - wanted)}")
    expect(sum(there.values()) < MOST_BYTES, "too many bytes")
    memory = sum(k * 2 * 4 * int(n) ** 2 * 4 / 3 for n, k in m["arrays"].items())
    expect(memory < MOST_MEMORY, "too much memory")
    print(f"{len(m['layers'])} layers, {len(there)} files, {sum(there.values()) / 1e6:.2f} MB; texture arrays {memory / 1e6:.1f} MB")
    if failures:
        print("\n".join(["FAILED:", *failures]))
        sys.exit(1)
    print("all checks passed")


if __name__ == "__main__":
    main()
