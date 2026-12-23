"""The learner's feedback: what did the listeners hear, and when?

Ear     the small listener trained here from scratch (listener/net.py)
BigEar  the stronger ones: wav2vec 2.0 or data2vec with a phoneme head trained here (listener/big.py). They also say how well
        the written words are recognised, using the letter output they were published with.
Reader  a third one that only reads: data2vec-audio, as published. It gives no verdict on single sounds."""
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

    def listen(self, audio24, phones, bounds, noise=0, words=None):
        return self.credit(audio24, phones, bounds, noise)


ABC = {c: i for i, c in enumerate("<pad> <s> </s> <unk> | E T A O N I H S R D L U M W C F G Y P B V K ' X J Q Z".split())}


def hum(audio24, noise, g):
    """24 kHz audio -> 16 kHz with room noise (noise = decibels below the voice; 0 = none), normalised as wav2vec expects"""
    x = to16k(audio24); s = x.std(1, keepdim=True) + 1e-6; w = torch.randn(x.shape, generator=g)
    if noise: w = 0.6 * w + 0.8 * torch.nn.functional.avg_pool1d(w[:, None], 5, 1, 2)[:, 0] * 2.2; x = x + w * s * 10 ** (-noise / 20)
    return (x - x.mean(1, keepdim=True)) / (x.std(1, keepdim=True) + 1e-7)


def read_words(q, words, margin=0.06, inside=0.04):
    """How well each word is read: mean log likelihood per letter, looking only at the time around the word.
    q: log probabilities of letters [B, F, letters], every 20 ms; words: list of (text, begin, end in seconds) -> [B, W]
    Near its two ends the window may contain letters of the neighbouring words. A joker before and after the word absorbs them at no cost.
    The joker can stop at several moments, which adds about 4 to the log likelihood of a well read word; that is taken off again."""
    B, F, C = q.shape; bar = ABC["|"]; q = q.clone(); q[:, :, 0] = torch.logaddexp(q[:, :, 0], q[:, :, bar]); q[:, :, bar] = -1e4          # a gap between words is as good as silence
    cut = [(max(0, int((a - margin) / .02)), min(F, int(np.ceil((b + margin) / .02)))) for _, a, b in words]; ids = [[C] + [ABC[c] for c in w.upper() if c in ABC] + [C] for w, _, _ in words]
    T = max(b - a for a, b in cut); L = max(map(len, ids)); N = len(words); l = torch.zeros(T, N, B, C + 1); l[..., C] = -1e4; y = torch.zeros(N, L, dtype=torch.long)
    for i, (a, b) in enumerate(cut):
        n = b - a; e = int(round((margin + inside) / .02)); l[:n, i, :, :C] = q[:, a:b].transpose(0, 1); l[:min(e, n), i, :, C] = 0; l[max(0, n - e):n, i, :, C] = 0; y[i, :len(ids[i])] = torch.tensor(ids[i])
    nT = torch.tensor([b - a for a, b in cut]).repeat_interleave(B); nL = torch.tensor([len(i) for i in ids]).repeat_interleave(B)
    r = torch.nn.functional.ctc_loss(l.reshape(T, N * B, C + 1), y.repeat_interleave(B, 0), nT, nL, reduction="none", zero_infinity=False)
    return np.maximum((-r.reshape(N, B).T.numpy() - 4) / np.array([len(i) - 2 for i in ids]), -12.0)


class BigEar:
    def __init__(self, path, seed=0, letters=True):
        import big
        from fast import Filters
        from transformers import AutoModelForCTC
        self.net = big.load(path); self.g = torch.Generator().manual_seed(seed); self.TOP, self.LOW = big.TOP, big.LOW; self.ctc = None
        if letters:                                                    # keep all twelve layers and the published letter output
            full = AutoModelForCTC.from_pretrained(big.BASES[self.net.base]).eval(); self.ctc = full.lm_head; self.net.body = full.base_model
            self.net.body.feature_extractor = Filters(self.net.body.feature_extractor)      # big.load has already done this for the shorter network

    def run(self, audio24, noise, letters):
        """-> log probabilities of phonemes [B, F, P] and of letters [B, F, letters] (or None), every 20 ms"""
        with torch.no_grad():
            x = hum(audio24, noise, self.g)
            with torch.autocast("cpu", dtype=torch.bfloat16):
                o = self.net.body(x, output_hidden_states=True); h = torch.stack(o.hidden_states[self.LOW:self.TOP + 1]); q = self.ctc(o.last_hidden_state) if letters and self.ctc is not None else None
            mix = torch.softmax(self.net.mix, 0); z = self.net.head((mix[:, None, None, None] * h.float()).sum(0).transpose(1, 2))
            return torch.log_softmax(z, 1).transpose(1, 2).numpy(), None if q is None else torch.log_softmax(q.float(), 2)

    def credit(self, audio24, phones, bounds, noise=0, text=None):
        """-> credit of each segment [B, S]; mean log likelihood per letter of the text [B] (or None)"""
        lp, q = self.run(audio24, noise, bool(text)); read = None
        if q is not None:
            ids = torch.tensor([ABC[c] for c in text.upper().replace(" ", "|") if c in ABC]); B = len(q); l = q.transpose(0, 1)
            read = -torch.nn.functional.ctc_loss(l, ids.repeat(B, 1), torch.full((B,), l.shape[0]), torch.full((B,), len(ids)), reduction="none", zero_infinity=True).numpy() / len(ids)
        return credit(lp, phones, bounds, 0.020, 0.0125), read

    def listen(self, audio24, phones, bounds, noise=0, words=None):
        """-> credit of each segment [B, S]; how well each word is read [B, W], or None"""
        lp, q = self.run(audio24, noise, bool(words)); return credit(lp, phones, bounds, 0.020, 0.0125), None if q is None else read_words(q, words)


class Reader:
    NAME = "facebook/data2vec-audio-base-960h"

    def __init__(self, seed=0):
        from fast import Filters
        from transformers import Data2VecAudioForCTC
        self.net = Data2VecAudioForCTC.from_pretrained(self.NAME).eval(); body = self.net.data2vec_audio; body.feature_extractor = Filters(body.feature_extractor); self.g = torch.Generator().manual_seed(seed)

    def listen(self, audio24, phones, bounds, noise=0, words=None):
        """-> None (no verdict on single sounds); how well each word is read [B, W], or None"""
        if not words: return None, None
        with torch.no_grad(), torch.autocast("cpu", dtype=torch.bfloat16): q = self.net(hum(audio24, noise, self.g)).logits
        return None, read_words(torch.log_softmax(q.float(), 2), words)


def ears(paths, seed=0):
    """'small.pt,big.pt,reader' -> list of listeners"""
    return [Reader(seed) if p == "reader" else BigEar(p, seed) if "big" in os.path.basename(p) else Ear(p, seed=seed) for p in paths.split(",")]
