"""The learner's feedback: what did the listener hear, and when?"""
import os
import sys
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "listener")]
from ears import logmel, to16k, PHONES                                 # noqa: E402
from net import Listener, normalise                                    # noqa: E402


class Ear:
    def __init__(self, path, noise=0.0, seed=0):
        d = torch.load(path, weights_only=False)
        self.net = Listener(d["ch"]).eval(); self.net.load_state_dict(d["state"])
        self.noise, self.g = noise, torch.Generator().manual_seed(seed)

    def logp(self, audio24, noise=None):
        """[B, samples at 24 kHz] -> log probabilities [B, frames of 10 ms, phones]"""
        noise = self.noise if noise is None else noise
        with torch.no_grad():
            x = to16k(audio24)
            x = x + 1e-5 * torch.randn(x.shape, generator=self.g)
            m = logmel(x)
            if noise:                                                  # a room that is not silent
                e = torch.logsumexp(m, 1); ref = e.topk(max(1, e.shape[1] // 5), 1).values.mean(1) - 4.38
                tilt = torch.linspace(1.0, -1.0, m.shape[1])[None, :, None] * 1.0
                m = torch.logaddexp(m, ref[:, None, None] - noise * 0.2303 + tilt + 0.4 * torch.randn(m.shape, generator=self.g))
            with torch.autocast("cpu", dtype=torch.bfloat16):
                z = self.net(normalise(m))
            return torch.log_softmax(z.float(), 1).transpose(1, 2).numpy()


def credit(logp, phones, bounds, lo=0.25, hi=0.9):
    """How well each segment was understood: log of the mean probability of the intended phoneme over the
    middle of its time span. logp [B, F, P] -> [B, S]"""
    out = np.empty((len(logp), len(phones)), np.float32)
    for i, p in enumerate(phones):
        a, b = bounds[i], bounds[i + 1]
        f0 = int(round((a + lo * (b - a)) * 100)); f1 = max(f0 + 1, int(round((a + hi * (b - a)) * 100)) + 1)
        out[:, i] = np.log(np.exp(logp[:, f0:f1, p]).mean(1) + 1e-6)
    return out
