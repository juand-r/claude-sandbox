"""The learner's feedback: what did the listeners hear, and when?

Ear     the small listener trained here from scratch (listener/net.py)
BigEar  the stronger one: wav2vec 2.0 with a phoneme head trained here (listener/big.py). It can also say how well
        the written words are recognised, using the letter output it was published with."""
import os
import sys
import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "listener")]
from ears import logmel, to16k, PHONES                                 # noqa: E402
from net import Listener, normalise                                    # noqa: E402


def credit(logp, phones, bounds, step=0.010, first=0.005, lo=0.25, hi=0.9):
    """How well each segment was understood: log of the mean probability of the intended phoneme over the
    middle of its time span. logp [B, F, P], one frame every step seconds, the first centred at first -> [B, S]"""
    out = np.empty((len(logp), len(phones)), np.float32); F = logp.shape[1]
    for i, p in enumerate(phones):
        a, b = bounds[i], bounds[i + 1]; f0 = int(np.ceil((a + lo * (b - a) - first) / step)); f1 = int(np.floor((a + hi * (b - a) - first) / step)) + 1
        if f1 <= f0: f0 = int(round(((a + b) / 2 - first) / step)); f1 = f0 + 1
        f0, f1 = max(0, min(f0, F - 1)), max(1, min(f1, F)); out[:, i] = np.log(np.exp(logp[:, f0:f1, p]).mean(1) + 1e-6)
    return out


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

    def credit(self, audio24, phones, bounds, noise=0, text=None):
        return credit(self.logp(audio24, noise), phones, bounds), None


class BigEar:
    def __init__(self, path, seed=0, letters=True):
        import big
        from transformers import Wav2Vec2ForCTC
        self.net = big.load(path); self.g = torch.Generator().manual_seed(seed); self.TOP, self.LOW = big.TOP, big.LOW; self.ctc = None
        if letters:                                                    # keep all twelve layers and the published letter output
            full = Wav2Vec2ForCTC.from_pretrained(big.BASE).eval(); self.ctc = full.lm_head; self.net.body = full.wav2vec2
            self.abc = {c: i for i, c in enumerate("<pad> <s> </s> <unk> | E T A O N I H S R D L U M W C F G Y P B V K ' X J Q Z".split())}

    def credit(self, audio24, phones, bounds, noise=0, text=None):
        """-> credit of each segment [B, S]; mean log likelihood per letter of the text [B] (or None)"""
        with torch.no_grad():
            x = to16k(audio24); s = x.std(1, keepdim=True) + 1e-6; w = torch.randn(x.shape, generator=self.g)
            if noise: w = 0.6 * w + 0.8 * torch.nn.functional.avg_pool1d(w[:, None], 5, 1, 2)[:, 0] * 2.2; x = x + w * s * 10 ** (-noise / 20)
            x = (x - x.mean(1, keepdim=True)) / (x.std(1, keepdim=True) + 1e-7)
            with torch.autocast("cpu", dtype=torch.bfloat16):
                o = self.net.body(x, output_hidden_states=True); h = torch.stack(o.hidden_states[self.LOW:self.TOP + 1]); q = self.ctc(o.last_hidden_state) if text and self.ctc is not None else None
            mix = torch.softmax(self.net.mix, 0); z = self.net.head((mix[:, None, None, None] * h.float()).sum(0).transpose(1, 2)); lp = torch.log_softmax(z, 1).transpose(1, 2).numpy(); read = None
            if q is not None:
                ids = torch.tensor([self.abc[c] for c in text.upper().replace(" ", "|") if c in self.abc]); B = len(x); l = torch.log_softmax(q.float(), 2).transpose(0, 1)
                read = -torch.nn.functional.ctc_loss(l, ids.repeat(B, 1), torch.full((B,), l.shape[0]), torch.full((B,), len(ids)), reduction="none", zero_infinity=True).numpy() / len(ids)
        return credit(lp, phones, bounds, 0.020, 0.0125), read


def ears(paths, seed=0):
    """'small.pt,big.pt' -> list of listeners"""
    return [BigEar(p, seed) if "big" in os.path.basename(p) else Ear(p, seed=seed) for p in paths.split(",")]
