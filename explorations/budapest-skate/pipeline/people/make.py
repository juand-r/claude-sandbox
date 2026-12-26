"""Builds everybody who walks, sits or flies in the streets: web/data/people/people.bin.

    python people/make.py                   from pipeline/.  Parts are kept in BUILD/kit_cache/people and computed again when one of the scripts in this folder has changed

File (container.py), read by web/src/world/people.js:
  v  i16 [n, 10]  x, y, z (0.1 mm) | slot, light | normal x, y | normal z, rim | four bones | four weights (0..255), two bytes in each number after z
  i  corners of the triangles
  rim: 1/1000 m, 0..255.  Cloth: how far the hem, cuff or neckline is; skin and hair: how far the other pieces of the part are (for the shade under a sleeve and the edge of the hair)
meta: bones; figures {name: {bone: joint}}; parts {"man/top_coat": [[first index, count] for each of the three levels]}; slots
"""
import hashlib
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import common  # noqa: E402
import container  # noqa: E402

import animals as A  # noqa: E402
import shape as S  # noqa: E402
import wardrobe as W  # noqa: E402
from figure import BONES, NUMBER, Figure  # noqa: E402

CACHE = common.BUILD / "kit_cache" / "people"
UNIT = 1e-4                                                        # metres
RIM = 1e-3                                                         # metres in one step of the distance to the rim
EXTRA_BONES = ["held", "root"]                                     # what a hand holds upright; what moves with the whole person
ALL_BONES = BONES + EXTRA_BONES
LEVELS = [(1.0, 0.86, 5), (2.0, 1.0, 7), (3.6, 1.0, 7)]            # for each level: step of the grid, share of the triangles that the wardrobe names, freedom of the simplification
DOGS = {"dog": (0.56, 0.44, 0.075), "terrier": (0.30, 0.34, 0.055, 1.25, "up", 0.8, 0.7)}
BIRDS = {"pigeon": dict(), "crow": dict(s=1.42, beak=1.7, span=1.05, tail=1.05), "gull": dict(s=1.15, beak=1.25, span=1.55, narrow=0.8)}


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def person_weights(g, v, skirt):
    """Share of each bone in each corner [n, bones]."""
    J, w = g.joint, np.zeros((len(v), len(ALL_BONES)))
    x, y, z = np.abs(v[:, 0]), v[:, 1], v[:, 2]
    u, sx, sy, hy = g.tall / 1.78, *g.shoulder, g.hip[1]
    left = v[:, 0] < 0
    # arm or body: divided by a surface that runs from the top of the shoulder through the arm pit and down between arm and body
    pit = sy - 0.10 * u
    border = sx - 0.012 * u + np.maximum(pit - y, 0) * 0.27
    width = np.interp(y, (pit - 0.06 * u, sy), (0.02 * u, 0.09 * u))
    arm = step((x - border) / width, -0.5, 0.5)
    # along the arm
    q = np.column_stack([x, y, z]) - J["armR"]
    t = q @ g.down
    fore, hand = step(t, g.upper - 0.045 * u, g.upper + 0.045 * u), step(t, g.upper + g.fore - 0.02 * u, g.upper + g.fore + 0.025 * u)
    # along the back
    chain = np.ones(len(v))
    for name, at, half in (("spine", J["spine"][1], 0.07 * u), ("chest", J["chest"][1], 0.07 * u), ("neck", J["neck"][1], 0.025 * u)):
        up = step(y, at - half, at + half)
        w[:, NUMBER[{"spine": "pelvis", "chest": "spine", "neck": "chest"}[name]]] += (1 - arm) * chain * (1 - up)
        chain = chain * up
    head = step(y - (J["head"][1] - 0.005 * u) - 0.45 * z, -0.016 * u, 0.016 * u)
    w[:, NUMBER["neck"]] += (1 - arm) * chain * (1 - head)
    w[:, NUMBER["head"]] += (1 - arm) * chain * head
    for s, m in (("L", left), ("R", ~left)):
        w[:, NUMBER["arm" + s]] += m * arm * (1 - fore)
        w[:, NUMBER["fore" + s]] += m * arm * fore * (1 - hand)
        w[:, NUMBER["hand" + s]] += m * arm * fore * hand
    # legs or the panels of a skirt take from the pelvis
    pelvis = w[:, 0].copy()
    side = step(v[:, 0], -0.025 * u, 0.025 * u)
    if skirt:
        leg = step(-y, -(hy + 0.08 * u), -(hy - 0.12 * u))
        front, side = step(-z, -0.07 * u, 0.07 * u), step(v[:, 0], -0.07 * u, 0.07 * u)
        for a, f in (("front", front), ("back", 1 - front)):
            for s, m in (("L", 1 - side), ("R", side)):
                w[:, NUMBER[a + s]] += pelvis * leg * f * m
    else:
        leg = step(-y, -(hy + 0.05 * u), -(hy - 0.10 * u))
        shin = step(-y, -(g.knee + 0.055 * u), -(g.knee - 0.055 * u))
        foot = np.maximum(step(-y, -(g.ankle + 0.03 * u), -(g.ankle - 0.01 * u)), step(-z, 0.045 * u, 0.075 * u) * (y < g.ankle + 0.06 * u))
        for s, m in (("L", 1 - side), ("R", side)):
            w[:, NUMBER["thigh" + s]] += pelvis * leg * m * (1 - shin)
            w[:, NUMBER["shin" + s]] += pelvis * leg * m * shin * (1 - foot)
            w[:, NUMBER["foot" + s]] += pelvis * leg * m * shin * foot
    w[:, 0] = pelvis * (1 - leg)
    return w


def near_weights(v, segments, sharp=6):
    """Share of each bone by its distance; segments: [(bone number, start, end, radius)]."""
    w = np.zeros((len(v), len(ALL_BONES)))
    for b, p, q, r in segments:
        p, q = np.array(p, float), np.array(q, float)
        d = q - p
        t = np.clip((v - p) @ d / max(d @ d, 1e-9), 0, 1)
        w[:, b] = np.maximum(w[:, b], (np.linalg.norm(v - p - t[:, None] * d, axis=1) / r + 0.05) ** -sharp)
    return w / w.sum(1)[:, None]


def dog_weights(J, h):
    n = {b: i for i, b in enumerate(A.DOG_BONES)}
    seg = [(n["body"], J["body"], (0, h * 0.82, 0.05 * h), 0.17 * h), (n["front"], J["front"], (0, h * 0.80, J["legB"][2]), 0.17 * h), (n["neck"], J["neck"], J["head"] + [0, -0.03 * h, 0.05 * h], 0.11 * h), (n["head"], J["head"], J["head"] + [0, 0, -0.3 * h], 0.10 * h),
           (n["tail"], J["tail"], J["tip"], 0.04 * h), (n["tip"], J["tip"], J["tip"] + [0, -0.14 * h, 0.18 * h], 0.03 * h)]
    for s in "ABCD":
        a, b = J["leg" + s], J["paw" + s]
        seg += [(n["leg" + s], a, b, 0.07 * h), (n["paw" + s], b, [b[0], 0.03 * h, b[2] + (0.0 if s in "AB" else -0.03) * h], 0.045 * h)]
    return lambda v: near_weights(v, seg)


def bird_weights(J, piece, v):
    n = {b: i for i, b in enumerate(A.BIRD_BONES)}
    w = np.zeros((len(v), len(ALL_BONES)))
    right = v[:, 0] > 0
    if piece.bones == "wing":
        x = np.abs(v[:, 0])
        tip = step(x, J["tipR"][0] * 0.88, J["tipR"][0] * 1.12)
        for s, m in (("L", ~right), ("R", right)):
            w[:, n["wing" + s]], w[:, n["tip" + s]] = m * (1 - tip), m * tip
    elif piece.bones == "leg":
        w[:, n["legL"]], w[:, n["legR"]] = ~right, right
    else:
        head = step(v[:, 1] - 0.6 * v[:, 2], (J["head"][1] - 0.6 * J["head"][2]) * 0.90, (J["head"][1] - 0.6 * J["head"][2]) * 1.02) if piece.bones == "head" else 0
        w[:, n["head"]], w[:, n["body"]] = head, 1 - head
    return w


def first_use(v_columns, f):
    """Corners in the order of their first use."""
    order, first = np.unique(f.reshape(-1), return_index=True)
    rank = np.empty(len(order), int)
    rank[np.argsort(first)] = np.arange(len(order))
    new = np.zeros(len(v_columns), int)
    new[order] = rank
    out = np.empty((len(order), v_columns.shape[1]), v_columns.dtype)
    out[rank] = v_columns[order]
    return out, new[f]


def build(pieces, weigh, scene):
    """-> for each level: corners [n, 10] as i16 and triangles."""
    empty = np.zeros((0, 10), np.int16), np.zeros((0, 3), int)
    levels = []
    for lv, (coarse, share, agg) in enumerate(LEVELS):
        rows, tris, base = [], [], 0
        for p in pieces:
            if not p.count[lv]:
                continue
            v, f = S.clean(*S.mesh(p.shape, p.lo, p.hi, p.step * (1 + (coarse - 1) * (0.3 if p.thin else 1))))
            seen = len(S.drop(v, f, p.hidden, p.depth)[1]) / len(f)                                # share of the surface that can be seen
            a, t = S.simplify(v, f, p.count[lv] * share / seen, agg)                               # closed first: an open rim would not become simpler
            a, t = S.drop(a, t, p.hidden, p.depth)
            a = S.onto(p.shape, a, 2)
            n = S.gradient(p.shape, a, p.soft * (1 + lv))
            light = S.shelter(scene(p), a, n)
            others = [q.shape for q in pieces if q is not p]
            rim = np.clip(np.round((p.rim(a) if p.rim else S.join(*others)(a) if others else np.full(len(a), 1.0)) / RIM), 0, 255)
            w = weigh(p, a)
            if not np.allclose(w.sum(1), 1, atol=1e-3):
                raise ValueError(f"weights of {p.slot}: {w.sum(1).min()} .. {w.sum(1).max()}")
            best = np.argsort(-w, axis=1)[:, :4]
            s = np.take_along_axis(w, best, 1)
            q = np.round(s / s.sum(1)[:, None] * 255).astype(int)
            q[:, 0] += 255 - q.sum(1)
            best = np.where(q > 0, best, 0)
            two = lambda lo, hi: ((np.asarray(lo).astype(int) & 255) | (np.asarray(hi).astype(int) & 255) << 8).astype(np.uint16).view(np.int16)
            m = np.round(n * 127).astype(int)
            xyz = np.round(a / UNIT)
            if np.abs(xyz).max() > 32767:
                raise ValueError("a corner lies more than 3.2 m from the origin")
            rows.append(np.column_stack([xyz.astype(np.int16), two(np.full(len(a), W.SLOT[p.slot]), np.round(light * 255)), two(m[:, 0], m[:, 1]), two(m[:, 2], rim), two(best[:, 0], best[:, 1]), two(best[:, 2], best[:, 3]), two(q[:, 0], q[:, 1]), two(q[:, 2], q[:, 3])]))
            tris.append(t + base)
            base += len(a)
        levels.append(first_use(np.concatenate(rows), np.concatenate(tris)) if rows else empty)
    return levels


def one_bone(name):
    def f(p, v):
        w = np.zeros((len(v), len(ALL_BONES)))
        w[:, ALL_BONES.index(name)] = 1
        return w
    return f


def jobs():
    """name -> function that builds the part."""
    out, figures = {}, {}
    for who in ("man", "woman", "child"):
        g = Figure(who)
        figures[who] = {**g.joint, "held": np.zeros(3), "root": np.zeros(3)}
        naked = [g.torso_shape(0.012), g.bare_legs(grow=0.02), g.arm_shape(0.012), g.face()]

        def weigh(p, v, g=g):
            return one_bone(p.bones)(p, v) if p.bones in ALL_BONES else person_weights(g, v, p.bones == "skirt")

        for name, pieces in W.parts(g).items():
            for p in pieces:
                if p.slot in ("shoes", "sole") and name.startswith("bottom") and not name.endswith("boots"):
                    p.bones = "foot"
            scene = lambda p, own=pieces, naked=naked: S.join(*[q.shape for q in own], *naked)
            w = lambda p, v, g=g, weigh=weigh: foot_weights(v) if p.bones == "foot" else weigh(p, v)
            out[f"{who}/{name}"] = lambda pieces=pieces, w=w, scene=scene: build(pieces, w, scene)
        if who != "child":
            for name, pieces in (("umbrella", A.umbrella()), ("pram", A.pram()), ("suitcase", A.suitcase())):
                out[f"{who}/{name}"] = lambda pieces=pieces: build(pieces, lambda p, v: one_bone(p.bones)(p, v), lambda p, own=pieces: S.join(*[q.shape for q in own]))
    for name, a in DOGS.items():
        J, pieces = A.dog(*a)
        figures[name] = {ALL_BONES[i]: J[b] for i, b in enumerate(A.DOG_BONES)}
        near = dog_weights(J, a[0])
        out[f"{name}/body"] = lambda pieces=pieces, near=near: build(pieces, lambda p, v: near(v) if p.bones == "near" else one_bone(ALL_BONES[A.DOG_BONES.index(p.bones)])(p, v), lambda p, own=pieces: S.join(*[q.shape for q in own]))
    for name, a in BIRDS.items():
        for pose in ("sit", "fly"):
            J, pieces = A.bird(**a, flying=pose == "fly")
            figures[name] = {ALL_BONES[i]: J[b] for i, b in enumerate(A.BIRD_BONES)}
            out[f"{name}/{pose}"] = lambda pieces=pieces, J=J: build(pieces, lambda p, v: bird_weights(J, p, v), lambda p, own=pieces: S.join(*[q.shape for q in own]))
    return out, figures


def foot_weights(v):
    w = np.zeros((len(v), len(ALL_BONES)))
    w[:, NUMBER["footL"]], w[:, NUMBER["footR"]] = v[:, 0] < 0, v[:, 0] >= 0
    return w


def main():
    state = hashlib.sha1(b"".join(f.read_bytes() for f in sorted(Path(__file__).resolve().parent.glob("*.py")))).hexdigest()[:12]
    CACHE.mkdir(parents=True, exist_ok=True)
    todo, figures = jobs()
    V, I, parts, base, at = [], [], {}, 0, 0
    for name, f in todo.items():
        file = CACHE / (name.replace("/", "_") + ".pkl")
        made, levels = pickle.loads(file.read_bytes()) if file.exists() else ("", None)
        if made != state:
            levels = f()
            file.write_bytes(pickle.dumps((state, levels)))
            print(name, [len(t) for _, t in levels], flush=True)
        parts[name] = []
        for v, t in levels:
            V.append(v)
            I.append(t.reshape(-1) + base)
            parts[name].append([at, t.size])
            base, at = base + len(v), at + t.size
    V, I = np.concatenate(V), np.concatenate(I).astype(np.uint32)
    out = common.DATA / "people" / "people.bin"
    out.parent.mkdir(parents=True, exist_ok=True)
    meta = {"bones": ALL_BONES, "unit": UNIT, "slots": W.SLOTS, "parts": parts, "figures": {k: {b: [round(float(x), 4) for x in p] for b, p in j.items()} for k, j in figures.items()}}
    size, raw = container.write(out, meta, {"v": (V, "steps"), "i": (I, "walk", [0])})
    print(f"{out}: {len(parts)} parts, {len(V)} corners, {len(I) // 3} triangles, {size / 1000:.0f} KB packed, {raw / 1000:.0f} KB raw")


if __name__ == "__main__":
    main()
