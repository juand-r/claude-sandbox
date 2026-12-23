"""Level 0 language model: text as a system of point masses under Newtonian gravity in 3-D.

  * Character type c is a constellation of K bodies: trainable relative positions Q_c (K, 3),
    velocities V_c (K, 3) and masses M_c (K,).
  * Sequence position i launches its constellation from a trainable point P_i with a
    trainable extra velocity U_i.
  * All N*K bodies move under softened gravity for n_steps leapfrog steps. Causality is the
    restricted problem: a body of token i feels the bodies of tokens j < i and the other bodies
    of its own token; earlier tokens do not feel it.

The next-character scores at position i come from one of two read-outs (readout=...):

  * "linear" (the original): a linear map of the final state of token i's constellation,
    measured relative to its launch point: (q - P_i, v - U_i). A digital computation after the
    flight, so it does not meet the rule that the answer is read directly off the final state.
    With n_steps = 0 it can only be a bigram model (the read-out sees only the token's own
    launch state).
  * "moons" (fully physical, like the classifier's moons in newtonian.py): position i also
    launches one moon per character type c, from P_i + O_c with velocity U_i + W_c, where O and
    W (vocab, 3) are trainable and shared by all positions. Moons are massless test particles:
    the moons of position i feel every body of tokens j <= i (the same causal rule, derived
    from the same mask), never a later token, and act on nothing, so the constellations move
    exactly as they would without moons. Moons and constellations fly together, in the same
    leapfrog steps. The score for "next character = c" at position i is kappa times the final
    height z of moon (i, c), kappa = exp(log_kappa) trainable: the prediction is the highest
    moon, the probabilities are softmax(kappa z).
    With n_steps = 0 the moons do not move: the scores are kappa (P_i,z + O_c,z), and their
    softmax depends on neither the position nor the text. The model reduces to a unigram
    model; doing better requires gravity to carry information from the text to the moons.

Cost of the moons: at all N positions they are N * vocab test particles (4,160 at N = 64,
vocab = 65), each feeling up to N * K bodies, about vocab / K = 8 times the cost of the
constellations' own forces. Moon forces are computed moons-versus-bodies only (no moon-moon
terms). forward(idx, positions) flies moons only at the requested positions, so training can
use a random subset of positions and generation only the last one.
"""
import math

import torch
import torch.nn as nn

from . import gravity as gr

INIT_MASS = 0.3         # initial mass of every body
INIT_SPREAD = 0.7       # initial spread of a constellation's bodies, and of the moons, around the launch point
READOUTS = ("linear", "moons")


class NewtonianLM(nn.Module):
    def __init__(self, vocab, ctx_len=64, K=8, n_steps=8, dt=0.25, eps=0.5, spacing=1.0, readout="linear",
                 seed=0):
        super().__init__()
        if readout not in READOUTS:
            raise ValueError(f"readout must be one of {READOUTS}, got {readout!r}")
        g = torch.Generator().manual_seed(seed)
        self.ctx_len, self.K, self.n_steps, self.dt, self.eps = ctx_len, K, n_steps, dt, eps
        self.vocab, self.readout_kind = vocab, readout
        self.Q = nn.Parameter(torch.randn(vocab, K, 3, generator=g) * INIT_SPREAD)
        self.V = nn.Parameter(torch.zeros(vocab, K, 3))
        self.log_M = nn.Parameter(torch.full((vocab, K), math.log(INIT_MASS)))
        P = torch.zeros(ctx_len, 3)
        P[:, 0] = torch.arange(ctx_len) * spacing          # tokens launched along a line
        self.P = nn.Parameter(P)
        self.U = nn.Parameter(torch.zeros(ctx_len, 3))
        if readout == "linear":
            self.readout = nn.Linear(6 * K, vocab)
        else:
            self.O = nn.Parameter(torch.randn(vocab, 3, generator=g) * INIT_SPREAD)  # moon launch offsets
            self.W = nn.Parameter(torch.zeros(vocab, 3))                            # moon launch velocities
            self.log_kappa = nn.Parameter(torch.tensor(0.0))                       # unit of the height measurement
        n = ctx_len * K
        tok = torch.arange(n) // K
        mask = (tok[None, :] <= tok[:, None]).float() * (1 - torch.eye(n))
        self.register_buffer("mask", mask)                 # mask[a, b] = 1 if body b acts on body a

    def launch(self, idx):
        """Launch state of the constellations: positions and velocities (B, N*K, 3), masses (B, N*K)."""
        B, N = idx.shape
        K = self.K
        P, U = self.P[:N], self.U[:N]
        q = (self.Q[idx] + P[None, :, None, :]).reshape(B, N * K, 3)
        v = (self.V[idx] + U[None, :, None, :]).reshape(B, N * K, 3)
        m = self.log_M.exp()[idx].reshape(B, N * K)
        return q, v, m

    def launch_moons(self, N, pos):
        """Launch state of the moons of positions pos (n_pos,) in a window of N tokens: positions
        and velocities (n_pos * vocab, 3), ordered (position, character), the same for every window."""
        q = (self.P[:N][pos][:, None, :] + self.O[None]).reshape(-1, 3)
        v = (self.U[:N][pos][:, None, :] + self.W[None]).reshape(-1, 3)
        return q, v

    def moon_mask(self, N, pos):
        """(n_pos * vocab, N*K) mask: 1 where body b acts on the moons of position pos[p].

        The moons of position i feel the bodies that token i's own bodies feel, and token i's
        bodies themselves; with the causal mask these are the bodies of tokens j <= i. Derived
        from self.mask, so an ablation that edits self.mask (experiments/lm_reach.py) applies to
        the moons too.
        """
        NK = N * self.K
        mask = self.mask[:NK, :NK]
        own = torch.eye(NK, dtype=mask.dtype, device=mask.device)
        seen = (mask + own).view(N, self.K, NK).amax(1)    # seen[i, b]: body b acts on token i
        return seen[pos].repeat_interleave(self.vocab, 0)

    def simulate(self, idx, pos=None, n_steps=None, dt=None):
        """Launch and fly. Returns the final positions and velocities of the constellations
        (B, N*K, 3), and of the moons of positions pos (B, n_pos * vocab, 3), or None, None
        without moons (pos None)."""
        n_steps = self.n_steps if n_steps is None else n_steps
        dt = dt or self.dt
        B, N = idx.shape
        NK = N * self.K
        q, v, m = self.launch(idx)
        mask = self.mask[:NK, :NK]
        body_accel = lambda x: gr.cross_accel(x, x, m, 1.0, self.eps, mask)
        if pos is None:
            q, v = gr.leapfrog(q, v, body_accel, dt, n_steps)
            return q, v, None, None
        qm, vm = self.launch_moons(N, pos)
        moon_mask = self.moon_mask(N, pos)

        def accel(x):           # state = constellations, then moons; the moons act on nothing
            xb, xm = x[:, :NK], x[:, NK:]
            return torch.cat([body_accel(xb), gr.cross_accel(xm, xb, m, 1.0, self.eps, moon_mask)], 1)

        x = torch.cat([q, qm.expand(B, -1, -1)], 1)
        u = torch.cat([v, vm.expand(B, -1, -1)], 1)
        x, u = gr.leapfrog(x, u, accel, dt, n_steps)
        return x[:, :NK], u[:, :NK], x[:, NK:], u[:, NK:]

    def forward(self, idx, positions=None, n_steps=None, dt=None):
        """Next-character logits (B, n_pos, vocab) at the window positions `positions` (a 1-D
        sequence or LongTensor of indices into the window; negative ones count from its end), in
        the given order; all N positions when None. The constellations of all N tokens always
        fly; with the moons read-out, moons fly only at the requested positions."""
        B, N = idx.shape
        if positions is None:
            pos = torch.arange(N, device=idx.device)
        else:
            pos = torch.as_tensor(positions, dtype=torch.long, device=idx.device)
        if self.readout_kind == "moons":
            _, _, qm, _ = self.simulate(idx, pos, n_steps, dt)
            return self.log_kappa.exp() * qm[..., 2].reshape(B, len(pos), self.vocab)
        K = self.K
        q, v, _, _ = self.simulate(idx, None, n_steps, dt)
        rel_q = q.reshape(B, N, K, 3) - self.P[None, :N, None, :]
        rel_v = v.reshape(B, N, K, 3) - self.U[None, :N, None, :]
        feats = torch.cat([rel_q, rel_v], -1).reshape(B, N, 6 * K)
        return self.readout(feats if positions is None else feats[:, pos])

    def last_logits(self, idx):
        """Logits (B, vocab) for the character after the window's last one (moons fly only there)."""
        return self(idx, positions=[idx.shape[1] - 1])[:, 0]

    @torch.no_grad()
    def generate(self, idx, n_new, temperature=1.0, top_k=None):
        for _ in range(n_new):
            logits = self.last_logits(idx[:, -self.ctx_len:]) / temperature
            if top_k:
                vals, _ = logits.topk(top_k)
                logits[logits < vals[:, [-1]]] = -float("inf")
            idx = torch.cat([idx, torch.multinomial(logits.softmax(-1), 1)], 1)
        return idx
