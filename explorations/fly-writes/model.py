"""FlyNet: a wiring diagram used as a trainable recurrent network.

Which neurons connect, and the sign of each connection, are fixed. Trained: the
strength of every connection, each neuron's bias and leak, the input embedding (one
vector per character, delivered to the input neurons) and a linear readout from the
output neurons. The equations are at the top of flycore.cpp.

A character is presented for K ticks; after its last tick the readout predicts the
next character. A BOS character starts each document and resets the state to zero,
so documents are independent, in training and in generation alike.
"""
import ctypes, os, subprocess
import numpy as np, scipy.sparse as sp, torch

HERE = os.path.dirname(os.path.abspath(__file__))
CHARS = "\x02\n" + "".join(chr(c) for c in range(32, 127))     # BOS, newline, printable ASCII
BOS = 0
V = len(CHARS)
CODE = {c: i for i, c in enumerate(CHARS)}


def encode(s):
    return np.array([CODE[c] for c in s], dtype=np.int64)


def decode(ids):
    return "".join(CHARS[i] for i in ids)


def readout(O, R, r0):
    """Logits from output-neuron rates O [..., n_out]: rates normalised across the output
    neurons at each moment (no learned scale), then a linear map."""
    On = (O - O.mean(-1, keepdim=True)) / (O.std(-1, keepdim=True) + 1e-4)
    return On @ R.T + r0


def _load(store16):
    name = "flycore16.so" if store16 else "flycore32.so"
    so, src = os.path.join(HERE, name), os.path.join(HERE, "flycore.cpp")
    if not os.path.exists(so) or os.path.getmtime(so) < os.path.getmtime(src):
        subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "-shared", "-fPIC"] + (["-DSTORE16"] if store16 else [])
                       + ["-o", so, src], check=True)
    lib = ctypes.CDLL(so)
    lib.fly_fwd.argtypes = [ctypes.c_long] * 2 + [ctypes.c_void_p] * 12
    lib.fly_bwd.argtypes = [ctypes.c_long] * 2 + [ctypes.c_void_p] * 15
    return lib


def _p(a):
    return None if a is None else a.ctypes.data


class FlyNet:
    def __init__(self, Wsigned, inputs, outputs, gain=2.0, B=32, K=3, store16=True, seed=0, unigram=None, leak0=0.5, bias0=0.0):
        """Wsigned: sparse [n, n], rows postsynaptic, values = signed synapse counts.
        leak0: every neuron's starting leak per tick (0.5 in all runs before 27 December);
        bias0: every neuron's starting bias (0 in those runs)."""
        W = sp.csr_matrix(Wsigned, dtype=np.float32, copy=True)     # never sort the caller's matrix in place
        W.sum_duplicates()
        W.sort_indices()
        self.n, self.B, self.K, self.nb = W.shape[0], B, K, B // 16
        assert B % 16 == 0 and self.nb in (1, 2, 4, 8)
        self.lib, self.sdt = _load(store16), (np.float16 if store16 else np.float32)
        self.ptr, self.col = W.indptr.astype(np.int32), W.indices.astype(np.int32)
        row = np.repeat(np.arange(self.n), np.diff(W.indptr))
        self.sign = np.sign(W.data).astype(np.float32)
        cnt = np.abs(W.data).astype(np.float64)
        tot = np.bincount(row, weights=cnt, minlength=self.n)
        # CSC copy for the backward pass: position p holds CSR entry perm[p]
        self.perm = np.lexsort((row, self.col))
        self.cptr = np.concatenate([[0], np.cumsum(np.bincount(self.col, minlength=self.n))]).astype(np.int32)
        self.crow = row[self.perm].astype(np.int32)
        self.inputs, self.outputs = np.asarray(inputs), np.asarray(outputs)
        self.slot = np.full(self.n, -1, np.int32)
        self.slot[self.inputs] = np.arange(len(self.inputs))
        g = torch.Generator().manual_seed(seed)
        self.p = {
            "theta": torch.tensor(np.log(gain * cnt / tot[row]), dtype=torch.float32),   # log strength
            "bias": torch.full((self.n,), float(bias0)),
            "rho": torch.full((self.n,), float(np.log(leak0 / (1 - leak0)))),           # leak = sigmoid(rho)
            "E": torch.randn(V, len(self.inputs), generator=g),
            "R": torch.zeros(V, len(self.outputs)),
            "r0": torch.zeros(V) if unigram is None else torch.log(torch.as_tensor(unigram, dtype=torch.float32) + 1e-6),
        }
        self.state = np.zeros((self.n, B), np.float32)
        self._buf = None

    # ---------------------------------------------------------------- helpers
    def _weights(self):
        w = np.ascontiguousarray((torch.from_numpy(self.sign) * torch.exp(self.p["theta"])).numpy())
        return w, np.ascontiguousarray(w[self.perm]), torch.sigmoid(self.p["rho"]).numpy()

    def _tick(self, w, a, E, cidx, cur, nxt, xs=None, ys=None):
        self.lib.fly_fwd(self.nb, self.n, _p(self.ptr), _p(self.col), _p(w), _p(self.p["bias"].numpy()), _p(a),
                         _p(self.slot), _p(E), _p(cidx), _p(cur), _p(nxt), _p(xs), _p(ys))

    def _readout(self, O):
        return readout(O, self.p["R"], self.p["r0"])

    # ---------------------------------------------------------------- training
    def train_step(self, chars):
        """chars: int array [L+1, B]. Forward, loss, backward; sets .grad on self.p. Returns mean loss (nats)."""
        L, B, K, n = chars.shape[0] - 1, self.B, self.K, self.n
        T = L * K
        if self._buf is None or self._buf[0].shape[0] < T + 1:
            self._buf = (np.empty((T + 1, n, B), self.sdt), np.empty((T + 1, n, B), self.sdt))
        xs, ys = self._buf
        w, wc, a = self._weights()
        E = np.ascontiguousarray(self.p["E"].numpy())
        nin = E.shape[1]
        cur, nxt = self.state.copy(), np.empty_like(self.state)
        xs[0] = cur
        outs = np.empty((L, len(self.outputs), B), np.float32)
        resets = []
        for t in range(L):
            r = np.flatnonzero(chars[t] == BOS)
            if len(r):
                cur[:, r] = 0
                xs[t * K][:, r] = 0
            resets.append(r)
            cidx = (chars[t] * nin).astype(np.int32)
            for k in range(K):
                tau = t * K + k + 1
                self._tick(w, a, E, cidx, cur, nxt, xs[tau], ys[tau])
                cur, nxt = nxt, cur
            outs[t] = cur[self.outputs]
        self.state = cur.copy()

        O = torch.from_numpy(outs).permute(0, 2, 1).requires_grad_(True)        # [L, B, n_out]
        for k in ("R", "r0"):
            self.p[k].requires_grad_(True)
            self.p[k].grad = None
        per = torch.nn.functional.cross_entropy(self._readout(O).reshape(-1, V), torch.from_numpy(chars[1:]).reshape(-1),
                                                reduction="none")
        loss = per.mean()
        loss.backward()
        for k in ("R", "r0"):
            self.p[k].requires_grad_(False)
        self.last_losses = None
        if getattr(self, "readout_only", False):          # frozen brain: no gradient through the network
            self.last_losses = per.detach().numpy().reshape(L, B)
            return loss.item()
        gO = np.ascontiguousarray(O.grad.permute(0, 2, 1).numpy())

        gx, gxp, gu = np.zeros((n, B), np.float32), np.empty((n, B), np.float32), np.empty((n, B), np.float32)
        gWc, gb, ga = np.zeros(len(w), np.float32), np.zeros(n, np.float32), np.zeros(n, np.float32)
        gE = np.zeros_like(E)
        for tau in range(T, 0, -1):
            t = (tau - 1) // K
            if tau % K == 0:
                gx[self.outputs] += gO[t]
            cidx = (chars[t] * nin).astype(np.int32)
            self.lib.fly_bwd(self.nb, n, _p(self.cptr), _p(self.crow), _p(wc), _p(a), _p(self.slot), _p(cidx),
                             _p(xs[tau - 1]), _p(ys[tau]), _p(gx), _p(gu), _p(gxp), _p(gWc), _p(gb), _p(ga), _p(gE))
            if (tau - 1) % K == 0 and len(resets[t]):
                gxp[:, resets[t]] = 0            # the state was reset before this character
            gx, gxp = gxp, gx
        gW = np.empty_like(gWc)
        gW[self.perm] = gWc
        self.p["theta"].grad = torch.from_numpy(gW * w)
        self.p["bias"].grad = torch.from_numpy(gb)
        self.p["rho"].grad = torch.from_numpy(ga * a * (1 - a))
        self.p["E"].grad = torch.from_numpy(gE)
        self.last_losses = per.detach().numpy().reshape(L, B)          # nats, per predicted character
        return loss.item()

    # ---------------------------------------------------------------- inference
    def run(self, seqs, sample=None, n_new=0, stop=None, temperature=1.0, seed=0, record=None):
        """Feed each sequence (list of int arrays, at most B) from a reset state.

        Returns per sequence the log-probabilities of its characters after the first,
        and, if n_new > 0, n_new generated characters (greedy if temperature == 0).
        record: optional list of neuron indices whose rates are saved after every tick.
        """
        assert len(seqs) <= self.B
        B, K = self.B, self.K
        rng = np.random.default_rng(seed)
        w, _, a = self._weights()
        E = np.ascontiguousarray(self.p["E"].numpy())
        cur, nxt = np.zeros((self.n, B), np.float32), np.empty((self.n, B), np.float32)
        lens = np.array([len(s) for s in seqs] + [1] * (B - len(seqs)))
        total = lens.max() + n_new
        feed = np.zeros((total, B), np.int64)
        for b, s in enumerate(seqs):
            feed[: len(s), b] = s
        logp = [[] for _ in seqs]
        gen = [[] for _ in seqs]
        done = np.zeros(B, bool)
        trace = []
        for t in range(total - 1):
            cidx = (feed[t] * E.shape[1]).astype(np.int32)
            for _ in range(K):
                self._tick(w, a, E, cidx, cur, nxt)
                cur, nxt = nxt, cur
                if record is not None:
                    trace.append(cur[record, : len(seqs)].copy())
            with torch.no_grad():
                lp = torch.log_softmax(self._readout(torch.from_numpy(cur[self.outputs].T.copy())), -1).numpy()
            for b in range(len(seqs)):
                if t + 1 < lens[b]:
                    logp[b].append(lp[b, feed[t + 1, b]])
                elif not done[b] and len(gen[b]) < n_new:
                    if temperature == 0:
                        c = int(lp[b].argmax())
                    else:
                        q = np.exp(lp[b] / temperature)
                        c = int(rng.choice(V, p=q / q.sum()))
                    gen[b].append(c)
                    feed[t + 1, b] = c
                    if stop is not None and CHARS[c] in stop:
                        done[b] = True
        out = {"logp": [np.array(l) for l in logp], "gen": [decode(g) for g in gen]}
        if record is not None:
            out["trace"] = np.stack(trace)
        return out

    def save(self, path, **extra):
        torch.save({"p": self.p, "state": self.state, **extra}, path)

    def load(self, path):
        d = torch.load(path, weights_only=False)
        self.p = d["p"]
        self.state = d["state"]
        return d
