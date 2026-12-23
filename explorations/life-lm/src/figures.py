"""Figures for the report (docs/paper). Each function writes one file into docs/paper/figs/.

    .venv/bin/python src/figures.py components timing
    .venv/bin/python src/figures.py overview data/out/run128 <sample index>
    .venv/bin/python src/figures.py unit data/out/closeup <image index>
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
        ax.text(f * S + N, y + 1.55, ('frame A: X slots carry x, Y slots 1 - x' if f == 0 else
                                      'frame B: the complement'), ha='center', fontsize=8.5)
        ax.annotate('', xy=(f * S + 2 * N, y + 1.15), xytext=(f * S, y + 1.15),
                    arrowprops=dict(arrowstyle='<->', color='#555555', lw=0.8))
        ax.text(f * S + 2 * N + G / 2, y + 1.15, 'guard', ha='center', va='center', fontsize=7.5, color='#555555')
        xc = f * S + 2 * N + 3.5
        ax.annotate('clock reads\nthe latches', xy=(xc, y - 0.05), xytext=(xc, y - 0.85), ha='center', fontsize=7.5,
                    color='#b36b00', arrowprops=dict(arrowstyle='->', color='#b36b00', lw=0.8))
    ax.text(0, -0.45, 'Each slot lasts 115 generations; one glider or none. Highlighted: the two slots written by unit %d. '
            'A frame pair carries one network state; time runs left to right.' % unit, fontsize=8)
    ax.set_xlim(-0.5, 2 * S + 0.5)
    ax.set_ylim(-0.7, 2.9)
    ax.axis('off')
    fig.tight_layout()
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(os.path.join(OUT, 'timing.pdf'))
    print('timing.pdf')


if __name__ == '__main__':
    for what in sys.argv[1:]:
        globals()[what]()
