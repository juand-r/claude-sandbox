"""An ordinary recurrent network (GRU) with the same interface as FlyNet, as a control.

Hidden size 1000 gives 3.4 million parameters, close to the fly's 3.3 million.
Input is one character per step (one-hot); the state resets at BOS, as in FlyNet.
"""
import numpy as np, torch
from model import V, BOS, decode


class GRUNet:
    def __init__(self, hidden=1000, B=32, seed=0, unigram=None):
        torch.manual_seed(seed)
        self.cell = torch.nn.GRUCell(V, hidden)
        self.out = torch.nn.Linear(hidden, V)
        if unigram is not None:                     # start the output bias at letter frequencies, as in FlyNet
            with torch.no_grad():
                self.out.bias.copy_(torch.log(torch.as_tensor(unigram, dtype=torch.float32) + 1e-6))
        self.p = {"cell_" + k: v for k, v in self.cell.named_parameters()} | {"out_" + k: v for k, v in self.out.named_parameters()}
        self.B, self.hidden = B, hidden
        self.state = torch.zeros(B, hidden)

    def _steps(self, chars, h):
        x = torch.nn.functional.one_hot(torch.from_numpy(chars), V).float()
        keep = torch.from_numpy((chars != BOS).astype(np.float32))[..., None]
        out = []
        for t in range(chars.shape[0]):
            h = self.cell(x[t], h * keep[t])
            out.append(self.out(h))
        return torch.stack(out), h

    def train_step(self, chars):
        L, B = chars.shape[0] - 1, chars.shape[1]
        for v in self.p.values():
            v.grad = None
        logits, h = self._steps(chars[:-1], self.state)
        per = torch.nn.functional.cross_entropy(logits.reshape(-1, V), torch.from_numpy(chars[1:]).reshape(-1), reduction="none")
        loss = per.mean()
        loss.backward()
        self.state = h.detach()
        self.last_losses = per.detach().numpy().reshape(L, B)
        return loss.item()

    @torch.no_grad()
    def run(self, seqs, sample=None, n_new=0, stop=None, temperature=1.0, seed=0, record=None):
        assert len(seqs) <= self.B
        rng = np.random.default_rng(seed)
        B = self.B
        lens = np.array([len(s) for s in seqs] + [1] * (B - len(seqs)))
        total = lens.max() + n_new
        feed = np.zeros((total, B), np.int64)
        for b, s in enumerate(seqs):
            feed[: len(s), b] = s
        h = torch.zeros(B, self.hidden)
        logp, gen, done = [[] for _ in seqs], [[] for _ in seqs], np.zeros(B, bool)
        for t in range(total - 1):
            keep = torch.from_numpy((feed[t] != BOS).astype(np.float32))[:, None]
            h = self.cell(torch.nn.functional.one_hot(torch.from_numpy(feed[t]), V).float(), h * keep)
            lp = torch.log_softmax(self.out(h), -1).numpy()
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
                    if stop is not None and decode([c]) in stop:
                        done[b] = True
        return {"logp": [np.array(l) for l in logp], "gen": [decode(g) for g in gen]}

    def save(self, path, **extra):
        torch.save({"p": {k: v.detach() for k, v in self.p.items()}, "state": self.state, **extra}, path)

    def load(self, path):
        d = torch.load(path, weights_only=False)
        with torch.no_grad():
            for k, v in self.p.items():
                v.copy_(d["p"][k])
        self.state = d["state"]
        return d
