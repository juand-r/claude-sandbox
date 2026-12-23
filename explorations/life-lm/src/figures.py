"""Figures for the report (docs/paper). Each function writes one file into docs/paper/figs/.

    .venv/bin/python src/figures.py components timing overview unit

`unit` is the first image of the close-up (src/closeup.py must have been run), cropped to the cells.
"""
import json, os, sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))

OUT = os.path.join(os.path.dirname(__file__), '..', 'docs', 'paper', 'figs')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'mathtext.default': 'regular'})


def _cells_ax(ax, cells, title, glider=None):
    a = np.array(sorted(cells))
    b = np.array(sorted(set(cells) | set(glider or ())))
    x0, y0 = b.min(0) - 2
    x1, y1 = b.max(0) + 2
    ax.set_xlim(x0, x1 + 1)
    ax.set_ylim(y1 + 1, y0)
    for x, y in a:
        ax.add_patch(Rectangle((x, y), 1, 1, color='#33415c'))
    if glider is not None:
        for x, y in glider:
            ax.add_patch(Rectangle((x, y), 1, 1, color='#d4880f'))
    ax.set_aspect('equal')
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color('#bbbbbb')
    ax.set_title(title, fontsize=9)


def _incoming(cells, tr, gap=6):
    """Cells of the glider on trajectory tr at the moment it is `gap` projection units before `cells`.
    A glider's projection d.(x, y) grows by 2 every 4 generations."""
    from parts import glider_at, glider_pos
    d = tr[0]
    pmin = min(d[0] * x + d[1] * y for x, y in cells)
    gx, gy = glider_pos(tr, 0)
    t = 4 * ((pmin - gap - (d[0] * gx + d[1] * gy)) // 2)
    return glider_at(tr, t)


def components():
    from circuit import SNARKS, SPLIT_CELLS, SPLIT_TIN, CC, EATER
    from unit import LATCH_HOME
    fig, axs = plt.subplots(1, 5, figsize=(10, 2.6), gridspec_kw=dict(width_ratios=[1.2, 1.6, 1, 1.1, 0.5]))
    sn, tin = SNARKS[0][0], SNARKS[0][1]
    _cells_ax(axs[0], sn, 'Snark (reflector)', _incoming(sn, tin))
    _cells_ax(axs[1], SPLIT_CELLS, 'splitter', _incoming(SPLIT_CELLS, SPLIT_TIN))
    _cells_ax(axs[2], CC.cells, 'CC semi-Snark', _incoming(CC.cells, CC.tin))
    _cells_ax(axs[3], LATCH_HOME, 'bistable switch')
    _cells_ax(axs[4], EATER, 'eater')
    fig.tight_layout()
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(os.path.join(OUT, 'components.pdf'))
    print('components.pdf')


def timing(N=8, G=7):
    """Bus frame structure for a small example (N units): two frames in time order, X/Y slot pairs,
    the slots one unit writes, and the clock reads."""
    S = 2 * N + G
    unit = 2
    fig, ax = plt.subplots(figsize=(10, 2.7))
    y = 1.0
    for f in range(2):
        for s in range(S):
            x = f * S + s
            if s < 2 * N:
                j = N - 1 - s // 2
                is_x = s % 2 == 0
                mine = j == unit
                ax.add_patch(Rectangle((x, y), 0.92, 0.9, color='#f2c46d' if mine else ('#c9d3e6' if is_x else '#e8ecf3'),
                                       ec='#7d8aa3', lw=0.6))
                ax.text(x + 0.46, y + 0.45, ('X' if is_x else 'Y') + '%d' % j, ha='center', va='center', fontsize=6.5)
            else:
                ax.add_patch(Rectangle((x, y), 0.92, 0.9, color='white', ec='#bbbbbb', ls=':', lw=0.6))
        ax.text(f * S + N, y + 1.55, ('frame A: X slots carry x, Y slots 1 \u2212 x' if f == 0 else
                                      'frame B: the complement'), ha='center', fontsize=8.5)
        ax.annotate('', xy=(f * S + 2 * N, y + 1.15), xytext=(f * S, y + 1.15),
                    arrowprops=dict(arrowstyle='<->', color='#555555', lw=0.8))
        ax.text(f * S + 2 * N + G / 2, y + 1.15, 'guard', ha='center', va='center', fontsize=7.5, color='#555555')
        xc = f * S + 2 * N + 3.5
        ax.annotate('clock reads\nthe latches', xy=(xc, y - 0.05), xytext=(xc, y - 0.85), ha='center', fontsize=7.5,
                    color='#b36b00', arrowprops=dict(arrowstyle='->', color='#b36b00', lw=0.8))
    ax.set_xlim(-0.5, 2 * S + 0.5)
    ax.set_ylim(-0.2, 2.9)
    ax.axis('off')
    fig.tight_layout()
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(os.path.join(OUT, 'timing.pdf'))
    print('timing.pdf')


def _uv(cells):
    a = np.array(sorted(cells), dtype=float)
    return (a[:, 0] - a[:, 1]) / 2, (a[:, 0] + a[:, 1]) / 2


def _centre(cells):
    u, v = _uv(cells)
    return u.mean(), v.mean()


def compiled_lm(model='data/runs/best_N128_F64'):
    from compiler import Compiled
    from lm import LM
    lm = LM(model)
    return Compiled(lm.W, lm.theta, lambda m: [x for _, x, _ in lm.prompts[:m]]), lm


def overview(model='data/runs/best_N128_F64'):
    """The whole machine in rotated coordinates (u = (x - y)/2 to the right, v = (x + y)/2 down; every
    glider path is horizontal or vertical): still lifes as dots, glider paths between parts as lines."""
    from machine import T_BODY
    from unit import shift_loop
    from unit import NE, SW
    C, lm = compiled_lm(model)
    g, N = C.g, C.N
    fig, ax = plt.subplots(figsize=(10, 5.2))
    # ROM loops: polygon through the loop's parts (splitter, then four Snarks)
    for i in range(N):
        Lr = shift_loop(g.rom, i * T_BODY[0], i * T_BODY[1])
        pts = [_centre(c) for c in Lr['parts']] + [_centre(Lr['parts'][0])]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color='#d9b77c', lw=0.35, zorder=1)
    for loop, name in ((C.src, 'bus source'), (C.clk, 'clock source')):
        pts = [_centre(c) for c in loop['parts']] + [_centre(loop['parts'][0])]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color='#7a5c99', lw=0.8, zorder=2)
    colour = lambda n: ('#c0392b' if n.startswith('write') else '#2e6da4' if n.startswith('read') else
                        '#2a9d5c' if n.startswith('clock') else '#7a5c99')
    for name, tr, a, b in C.legs:
        ua, va = _centre(a)
        ub, vb = _centre(b)
        if tr[0] in (NE, SW):
            v = tr[1] / 2
            ax.plot([ua, ub], [v, v], color=colour(name), lw=0.9, zorder=3)
        else:
            u = tr[1] / 2
            ax.plot([u, u], [va, vb], color=colour(name), lw=0.9, zorder=3)
    lab = dict(fontsize=8, color='#222222', zorder=6)
    arrow = dict(arrowstyle='-', color='#777777', lw=0.6)
    uS, vS = _centre(C.src['cells'])
    uK, vK = _centre(C.clk['cells'])
    ax.annotate('bus source\n(2N gliders per frame)', (uS, vS), (1500, 7600), arrowprops=arrow, **lab)
    ax.annotate('clock source\n(1 glider per frame)', (uK, vK), (1500, -3300), arrowprops=arrow, **lab)
    # the return Snarks are A, B, C, D in the code and 1, 2, 3, 4 in the report (A and B also name frames there)
    for name, txt, dx, dy in (('A', '1', 250, 200), ('B', '2', 250, -150), ('C', '3', -900, -150),
                              ('D', '4', -900, 300)):
        ua, va = _centre(C.R['parts'][name])
        ax.text(ua + dx, va + dy, txt, fontsize=8, color='#7a5c99', zorder=6)
    ax.text(12800, -6550, 'return path (Snarks 1, 2, 3, 4)', ha='center', **lab)
    ax.text(12800, -5650, 'output leg, from Snark 2 to Snark 3: the decoder reads the frames here', ha='center', **lab)
    u0, v0 = _centre(g.body_cells(0, 0, include_rom=False))
    uN, vN = _centre(g.body_cells(N - 1, 0, include_rom=False))
    ax.annotate('unit 0', (u0, v0 - 150), (u0 + 600, v0 - 1500), arrowprops=arrow, **lab)
    ax.annotate('unit %d' % (N - 1), (uN, vN - 150), (uN - 2600, vN - 1700), arrowprops=arrow, **lab)
    ax.text(9000, -700, 'read leg (blue) and clock line (green): every unit copies them', **lab)
    ax.text(9500, 3300, 'ROM loops, one per unit: gliders that delete unused inputs',
            bbox=dict(facecolor='white', edgecolor='none', alpha=0.85, pad=1.5), **lab)
    ax.text(1500, 9500, 'write leg (red): each unit deletes the bus glider in one of its two slots', **lab)
    ax.set_aspect('equal')
    ax.invert_yaxis()
    ax.set_xlabel('u = (x \u2212 y)/2 (cells)')
    ax.set_ylabel('v = (x + y)/2 (cells)')
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)
    os.makedirs(OUT, exist_ok=True)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, 'overview.pdf'))
    print('overview.pdf')


def unit(closeup='data/out/closeup'):
    """The first image of the close-up without its text panel, so that the labels print at a readable size."""
    from closeup import WIN, PX, CELLS_AT
    im = Image.open(os.path.join(os.path.dirname(__file__), '..', closeup, 'png', '00000.png'))
    x0, y0 = CELLS_AT
    pad = 14
    box = (x0 - pad, y0 - pad, x0 + WIN[2] * PX + pad, y0 + WIN[3] * PX + pad)
    im.crop(box).save(os.path.join(OUT, 'unit.png'))
    print('unit.png', im.crop(box).size)


if __name__ == '__main__':
    for what in sys.argv[1:]:
        globals()[what]()
