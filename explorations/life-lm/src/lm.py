"""The trained language model as exported by the training code (data/runs/best_*.npz / .json).

State x in {0,1}^N. Units 5j + k (j = 0..R-1, k = 0..4) are copy j of bit k of the current character's
code; the other units are hidden. One step: x_i <- [sum_j W_ij x_j >= theta_i] for all i at once.
A model with K network steps per character (npz field K, 1 if absent) runs K steps per character, and only
every K-th state stands for a character.
The character a state stands for is read bit by bit as the majority over the R copies; the two unused
codes read as '#'. See docs/TRAINING.md for the training and the meaning of each field.
"""
import json
import numpy as np


class LM:
    def __init__(s, base):
        """base: path without extension, e.g. 'data/runs/best_N128_F64'."""
        z = np.load(base + '.npz')
        s.meta = json.load(open(base + '.json'))
        s.W = z['W'].astype(int)
        s.theta = z['theta'].astype(int)
        s.R = int(z['R']) if 'R' in z.files else 1
        s.K = int(z['K']) if 'K' in z.files else 1
        s.N = s.W.shape[0]
        s.F = int((s.W[0] != 0).sum())
        assert s.R == s.meta['R'] and s.N == s.meta['N'] and s.F == s.meta['F']
        s.code = s.meta['code']                       # char -> 5-bit code
        s.char_of = {v: c for c, v in s.code.items()}
        s.copies = [[5 * j + k for j in range(s.R)] for k in range(5)]
        s.x0 = np.array(s.meta['x0'], dtype=int)
        s.prompts = [(b['prompt'], np.array(b['state_after_prompt'], dtype=int), b['greedy_continuation'])
                     for b in s.meta['boot_states']]

    def step(s, x):
        return (s.W @ x >= s.theta).astype(int)

    def char(s, x):
        code = 0
        for k in range(5):
            if 2 * int(x[s.copies[k]].sum()) > s.R:
                code |= 1 << k
        return s.char_of.get(code, '#')

    def teacher_force(s, x, c):
        x = x.copy()
        for k in range(5):
            x[s.copies[k]] = (s.code[c] >> k) & 1
        return x

    def state_after(s, prompt):
        x = s.x0.copy()
        for c in prompt:
            for _ in range(s.K):
                x = s.step(x)
            x = s.teacher_force(x, c)
        return x

    def generate(s, x, n):
        out = []
        for _ in range(n):
            for _ in range(s.K):
                x = s.step(x)
            out.append(s.char(x))
        return ''.join(out)
