"""Exact integer model of the Life machine's binary threshold network (numpy only).

Checkpoint (.npz): W (int8, N x N, entries -1/0/+1, exactly F nonzeros per row), theta (int32, N),
h0 (uint8, N-5R), code (30 ints: the 5-bit code of each symbol of ALPHA, in ALPHA order), and optionally R
(copies of each char bit, default 1).

Semantics (what the hardware computes), all units at once:
    C_i(t) = #{j : W_ij = +1, x_j(t) = 1} + #{j : W_ij = -1, x_j(t) = 0}
    T_i    = clip(theta_i + I_i, 1, F),   I_i = #{j : W_ij = -1}
    x_i(t+1) = 1 iff C_i(t) >= T_i
Char units: unit j*5 + k (j = 0..R-1, k = 0..4) holds bit k of the current character's code (with R = 1:
units 0..4); units 5R..N-1 are hidden. The character a state encodes is read bit by bit as the majority over
the R copies (R odd). Generation starts from x(0) = [code('\\n') in all copies, h0] and feeds the whole new
state back each step, copies as computed. Teacher forcing: all char units of every new state are overwritten
with the true character.

usage:
  python src/exact_model.py CKPT.npz --data data/open_k1000.txt     # teacher-forced accuracy on the val split
  python src/exact_model.py CKPT.npz --gen 300 [--prompt "one day, "]  # greedy generation
"""
import argparse
import numpy as np

ALPHA = "\n ,.abcdefghijklmnopqrstuvwxyz"
NB = 5            # character bits = units 0..4
VAL_FRACTION = 20  # validation split = first len(data) // VAL_FRACTION characters


def load_split(path):
    """Characters of the file as alphabet indices; returns (train, val), val = first 5%."""
    raw = np.frombuffer(open(path, "rb").read(), dtype=np.uint8)
    lut = np.full(256, -1, dtype=np.int64)
    for i, c in enumerate(ALPHA):
        lut[ord(c)] = i
    d = lut[raw]
    assert (d >= 0).all(), f"{path}: character outside the alphabet"
    nv = len(d) // VAL_FRACTION
    return d[nv:], d[:nv]


def load_model(path):
    z = np.load(path)
    return ExactModel(z["W"], z["theta"], z["h0"], z["code"], int(z["R"]) if "R" in z else 1,
                      int(z["K"]) if "K" in z else 1)


class ExactModel:
    def __init__(self, W, theta, h0, code, R=1, K=1):
        self.W = np.asarray(W).astype(np.int64)
        theta = np.asarray(theta).astype(np.int64)
        self.h0 = np.asarray(h0).astype(np.int64)
        self.code = np.asarray(code).astype(np.int64)
        N = self.W.shape[0]
        assert self.W.shape == (N, N) and np.isin(self.W, (-1, 0, 1)).all()
        nnz = (self.W != 0).sum(1)
        self.F = int(nnz[0])
        assert (nnz == self.F).all(), "rows must have exactly F nonzeros"
        assert self.F & (self.F - 1) == 0 and self.F <= N, "F must be a power of two <= N"
        assert R % 2 == 1, "R must be odd (majority decoding)"
        self.R, self.nc = R, NB * R
        assert K >= 1
        self.K = K                                  # network steps per character
        assert self.h0.shape == (N - self.nc,) and np.isin(self.h0, (0, 1)).all()
        assert self.code.shape == (len(ALPHA),) and len(set(self.code.tolist())) == len(ALPHA)
        assert self.code.min() >= 0 and self.code.max() < 2 ** NB
        self.N = N
        self.Wp = (self.W == 1).astype(np.int64)   # +1 entries
        self.Wm = (self.W == -1).astype(np.int64)  # -1 entries
        self.I = self.Wm.sum(1)
        self.T_raw = theta + self.I
        self.n_clamped = int(((self.T_raw < 1) | (self.T_raw > self.F)).sum())
        self.T = np.clip(self.T_raw, 1, self.F)
        self.decode = {int(c): ALPHA[i] for i, c in enumerate(self.code)}   # unknown codes -> '#'
        self.bits = (self.code[:, None] >> np.arange(NB)) & 1                # (30, NB) bits of each symbol
        self.xbits = np.tile(self.bits, (1, R))                               # (30, 5R) char-unit states

    def step(self, x):
        """One synchronous update of all units: x(t) -> x(t+1)."""
        C = self.Wp @ x + self.Wm @ (1 - x)
        return (C >= self.T).astype(np.int64)

    def x0(self):
        return np.concatenate([self.xbits[ALPHA.index("\n")], self.h0])

    def bits_of(self, x):
        """The 5 bits a state encodes: majority over the R copies of each bit."""
        return (2 * x[:self.nc].reshape(self.R, NB).sum(0) > self.R).astype(np.int64)

    def char_of(self, x):
        return self.decode.get(int((self.bits_of(x) << np.arange(NB)).sum()), "#")

    def teacher_forced(self, chars):
        """Run one continuous teacher-forced stream from x(0) over the alphabet indices `chars`; after K steps
        the state's char units are compared with chars[t] and then overwritten with it.
        Returns (#all 5 bits right, #bits right)."""
        x = self.x0()
        ok = okbits = 0
        for c in chars:
            for _ in range(self.K):
                x = self.step(x)
            nb = int((self.bits_of(x) == self.bits[c]).sum())
            okbits += nb
            ok += nb == NB
            x[:self.nc] = self.xbits[c]
        return ok, okbits

    def prompt_state(self, prompt=""):
        """State after teacher-forcing the prompt, starting from x(0) (which encodes '\\n'): its char units
        hold the last prompt character. With an empty prompt this is x(0)."""
        x = self.x0()
        for c in prompt:
            for _ in range(self.K):
                x = self.step(x)
            x[:self.nc] = self.xbits[ALPHA.index(c)]
        return x

    def run_free(self, x, n):
        """Greedy generation of n characters from state x; every state is fed back as computed, and every K-th
        state is read as a character."""
        out = []
        for _ in range(n):
            for _ in range(self.K):
                x = self.step(x)
            out.append(self.char_of(x))
        return "".join(out)

    def generate(self, n, prompt=""):
        """Teacher-force the prompt (after the initial '\\n'), then generate n characters greedily."""
        return prompt + self.run_free(self.prompt_state(prompt), n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ckpt")
    ap.add_argument("--data", default="data/open_k1000.txt")
    ap.add_argument("--nval", type=int, default=0, help="evaluate only the first nval val chars (0 = all)")
    ap.add_argument("--gen", type=int, default=0, help="generate this many characters greedily")
    ap.add_argument("--prompt", default="")
    a = ap.parse_args()
    m = load_model(a.ckpt)
    print(f"{a.ckpt}: N={m.N} F={m.F} R={m.R} thresholds clamped to [1,F]: {m.n_clamped}")
    if a.gen:
        print(repr(m.generate(a.gen, a.prompt)))
        return
    _, val = load_split(a.data)
    if a.nval:
        val = val[:a.nval]
    ok, okbits = m.teacher_forced(val)
    print(f"teacher-forced exact accuracy {ok / len(val):.4f} ({ok} of {len(val)} chars, all 5 bits right); "
          f"bit accuracy {okbits / (NB * len(val)):.4f}")


if __name__ == "__main__":
    main()
