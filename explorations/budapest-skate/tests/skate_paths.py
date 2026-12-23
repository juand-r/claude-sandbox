"""python tests/skate_paths.py paths.json skating.png   Draws the ways that skate_paths.mjs has recorded: one picture with a field for each scene."""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BLUE, ORANGE, AQUA, INK, SOFT, GRID, SOLID = "#257de0", "#f47230", "#00b894", "#191919", "#666666", "#e4e4e2", "#d3d2cd"
COLORS = [BLUE, ORANGE, AQUA, INK]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.edgecolor": GRID, "axes.labelcolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT, "axes.linewidth": 1,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True})
S = json.load(open(sys.argv[1]))
T, X, Y, Z, V, STATE, HEAD = range(7)


def col(run, k):
    return np.array([a[k] for a in run["at"]], float)


def field(ax, title, x, y, equal=True):
    ax.set_title(title, loc="left", fontsize=10.5, fontweight="bold")
    ax.set_xlabel(x), ax.set_ylabel(y)
    if equal:
        ax.set_aspect("equal")
    ax.tick_params(length=0)


def way(ax, run, u, v, color, every=0.2):
    """The line of his wheels with a dot for each fifth of a second; thick where he slides on an edge or rides a wall."""
    ax.plot(u, v, color=color, lw=2, solid_capstyle="round", zorder=4)
    t, k = col(run, T), 0
    for i in range(len(t)):
        if t[i] >= k * every - 1e-6:
            ax.plot(u[i], v[i], "o", ms=5, color=color, mec="white", mew=1, zorder=5)
            k += 1


def note(ax, text, xy, dx=6, dy=6, **kw):
    ax.annotate(text, xy, (dx, dy), textcoords="offset points", fontsize=8.5, color=INK, zorder=6, **kw)


fig = plt.figure(figsize=(13, 18), layout="constrained")
grid = fig.add_gridspec(6, 2, height_ratios=[0.7, 1.15, 0.5, 1.0, 0.9, 0.7])

# ---- gap ----
s = S["gap"]
ax = fig.add_subplot(grid[0, :])
field(ax, "Jump over a gap of 7 m (side view, a dot every 0.2 s)", "metres from the edge", "height above the ground, m")
for a, b in ((-12, 0), (s["width"], 24)):
    ax.fill_between([a, b], 0, 4, color=SOLID, lw=0)
for r, c in zip(s["runs"], COLORS):
    d, h = -col(r, Z), col(r, Y) - 100
    m = (d > -9) & (d < 22)
    r["at"] = [a for a, ok in zip(r["at"], m) if ok]
    way(ax, r, d[m], h[m], c)
    i = int(np.argmax(h[m]))
    first = next(k for k, a in enumerate(r["at"]) if a[STATE] == "air")
    down = next((k for k in range(first, len(r["at"])) if r["at"][k][STATE] == "ride"), len(r["at"]) - 1)
    text = f"{r['name']}: {h[m][i] - 4:.1f} m up, {d[m][down] - d[m][first]:.1f} m far"
    if c == BLUE:                                                # below the others, there is room for its words in the gap only
        note(ax, text.replace(" up, ", " up,\n") + ", so he catches the edge", (0, 4), 5, -27)
    else:
        note(ax, text, (d[m][i], h[m][i]), 0, 7, ha="right" if c == ORANGE else "left")
ax.set_xlim(-10, 23), ax.set_ylim(2.2, 6.8)

# ---- turn ----
s = S["turn"]
ax = fig.add_subplot(grid[1, 0])
field(ax, "A quarter turn (top view)", "metres east", "metres north")
for r, c in zip(s["runs"], COLORS):
    x, n = col(r, X), -col(r, Z)
    m = x < 22
    r["at"] = [a for a, ok in zip(r["at"], m) if ok]
    way(ax, r, x[m], n[m], c)
    h = col(r, HEAD)
    i = int(np.argmin(abs(h - np.pi / 4)))
    dh = np.gradient(np.unwrap(h), col(r, T))
    radius = col(r, V)[i] / dh[i]
    note(ax, f"{r['name']}: radius {radius:.1f} m", (x[m][-1], n[m][-1]), 7, {BLUE: 0, INK: -10}.get(c, -3))
ax.set_xlim(-2, 40), ax.set_ylim(-1.5, 26)

# ---- up walls ----
s = S["wall"]
ax = fig.add_subplot(grid[1, 1])
field(ax, "Straight up a wall (height over time)", "seconds", "height above the ground, m", equal=False)
for r, c in zip(s["up"], COLORS):
    t, h = col(r, T), col(r, Y) - 100
    way(ax, r, t, h, c)
    note(ax, f"{r['name']} at the foot: {h.max():.1f} m (v\u00b2/19 = {r['expected']:.1f})", (t[-1], h[-1]), 7, -3)
ax.set_ylim(-0.5, 20), ax.set_xlim(-0.1, 4.6)

# ---- along a facade ----
ax = fig.add_subplot(grid[2, :])
r = s["runs"][0]
field(ax, "Along a facade (seen from the street)", "metres along the wall", "height, m")
d, h = -col(r, Z), col(r, Y) - 100
d -= d[0]
ax.axhspan(0, 4.5, color=SOLID, lw=0, alpha=0.55), way(ax, r, d, h, BLUE)
st = [a[STATE] for a in r["at"]]
a, b = st.index("wall"), len(st) - 1 - st[::-1].index("wall")
note(ax, f"on the wall for {r['at'][b][T] - r['at'][a][T]:.1f} s and {d[b] - d[a]:.0f} m, {h.max():.1f} m high; {r['at'][a][V]:.1f} m/s at the start, {r['at'][b][V]:.1f} m/s at the end", (d[int(np.argmax(h))], h.max()), 0, 9, ha="center")
ax.set_ylim(-0.4, 4.5)

# ---- kerb ----
s = S["kerb"]
ax = fig.add_subplot(grid[3, 0])
field(ax, "Sliding on a kerb that bends (top view)", "metres east", "metres north")
e = np.array(s["edge"])
ax.plot(e[:, 0], -e[:, 1], color=SOLID, lw=7, solid_joinstyle="round", zorder=2)
r = s["runs"][0]
x, n = col(r, X), -col(r, Z)
way(ax, r, x, n, BLUE)
st = [a[STATE] for a in r["at"]]
a, b = st.index("grind"), len(st) - 1 - st[::-1].index("grind")
note(ax, f"on the edge from here at {r['at'][a][V]:.1f} m/s", (x[a], n[a]), 10, -3)
note(ax, f"to here at {r['at'][b][V]:.1f} m/s", (x[b], n[b]), 0, -16, ha="center")


def beside(q):
    """Distance of a point from the line of the edge."""
    a0, d = E[:-1], np.diff(E, axis=0)
    u = np.clip(((q - a0) * d).sum(1) / (d * d).sum(1), 0, 1)
    return np.hypot(*(a0 + d * u[:, None] - q).T).min()


E = np.column_stack([e[:, 0], -e[:, 1]])
off = [beside(np.array([x[i], n[i]])) for i in range(a + 12, b)]
note(ax, f"at most {max(off) * 100:.0f} cm beside the edge", (x[(a + b) // 2], n[(a + b) // 2]), 12, -12)

# ---- roofs ----
s = S["roofs"]
ax = fig.add_subplot(grid[3, 1])
field(ax, "From roof to roof: a street of 7 m, a court of 11 m (side view)", "metres", "height above the street, m")
for a, b, y in s["roofs"]:
    ax.fill_between([-a, -b], 12, y - 100, color=SOLID, lw=0)
r = s["runs"][0]
d, h = -col(r, Z), col(r, Y) - 100
way(ax, r, d, h, BLUE)
ax.set_xlim(-16, 58), ax.set_ylim(12, 24)

# ---- hill ----
if "hill" in S:
    a1, a2 = fig.add_subplot(grid[4, :]), fig.add_subplot(grid[5, :])
    field(a1, "Down two streets of Castle Hill (heights 4 times exaggerated)", "metres along the way", "metres above the sea", equal=False)
    a1.set_aspect(4)
    field(a2, "The same ways: speed, forward held, braking only for curves", "metres along the way", "m/s", equal=False)
    for r, c in zip(S["hill"]["runs"], COLORS):
        x, z, y, v = col(r, X), col(r, Z), col(r, Y), col(r, V)
        d = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(z)))])
        a1.plot(d, y, color=c, lw=2), a2.plot(d, v, color=c, lw=2)
        k = int(np.argmin(abs(d - (100 if c == BLUE else 235))))
        note(a1, r["name"], (d[k], y[k]), 8, 8)
        i = int(np.argmax(v))
        note(a2, f"{r['name']}: up to {v[i]:.1f} m/s", (d[i], v[i]), 0, 6, ha="center" if d[i] > 60 else "left")
    a2.set_ylim(0, 24)
fig.savefig(sys.argv[2], dpi=100)
