"""The stronger listeners: published speech networks (wav2vec 2.0 base, data2vec-audio base; both frozen) with a small phoneme head
trained here on LibriSpeech train-clean-100. They judge; they never produce sound.

usage: big.py train OUT.pt MINUTES [threads] [wav2vec2|data2vec]
       big.py test OUT.pt"""
import glob, io, json, math, os, queue, sys, threading, time
import numpy as np, torch, torch.nn as nn
import transformers; transformers.logging.set_verbosity_error(); transformers.logging.disable_progress_bar()
from transformers import AutoModel

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from ears import PHONES, phone_id
from fast import Filters
BASES = dict(wav2vec2="facebook/wav2vec2-base-960h", data2vec="facebook/data2vec-audio-base-960h"); TOP, LOW, SR, HOP = 9, 5, 16000, 320
LIBRI = "/home/user/work/data/libri"


class Big(nn.Module):
    """Phoneme scores every 20 ms from a weighted mix of the middle layers."""
    def __init__(self, base="wav2vec2"):
        super().__init__(); self.base = base
        self.body = AutoModel.from_pretrained(BASES[base]).eval(); self.body.encoder.layers = self.body.encoder.layers[:TOP]; self.body.feature_extractor = Filters(self.body.feature_extractor)
        self.body.requires_grad_(False); self.mix = nn.Parameter(torch.zeros(TOP - LOW + 1))
        self.head = nn.Sequential(nn.BatchNorm1d(768), nn.Conv1d(768, 256, 3, padding=1), nn.GELU(), nn.Dropout(0.1), nn.Conv1d(256, len(PHONES), 1))

    def features(self, x):
        x = (x - x.mean(1, keepdim=True)) / (x.std(1, keepdim=True) + 1e-7)
        with torch.no_grad(), torch.autocast("cpu", dtype=torch.bfloat16):
            return torch.stack(self.body(x, output_hidden_states=True).hidden_states[LOW:TOP + 1])

    def forward(self, x):
        h = self.features(x).float(); w = torch.softmax(self.mix, 0)
        return self.head((w[:, None, None, None] * h).sum(0).transpose(1, 2))                       # [B, P, T]

    def small(self):
        return dict(base=self.base, mix=self.mix.detach(), head=self.head.state_dict())


def load(path):
    d = torch.load(path, weights_only=False); b = Big(d.get("base", "wav2vec2")); b.mix.data = d["mix"]; b.head.load_state_dict(d["head"]); return b.eval()


def utterances(split, seed=0, forever=True):
    import pyarrow.parquet as pq, soundfile as sf
    meta = {u["id"]: u["phones"] for f in glob.glob(f"/home/user/work/feat/{split}.*.meta.json") for u in json.load(open(f))}; r = np.random.default_rng(seed)
    groups = [(f, g) for f in sorted(glob.glob(f"{LIBRI}/{split}-*.parquet")) for g in range(pq.ParquetFile(f).num_row_groups)]
    while True:
        for k in r.permutation(len(groups)):
            f, g = groups[k]; rows = pq.ParquetFile(f).read_row_group(g, columns=["audio", "id"]).to_pylist()
            for j in r.permutation(len(rows)):
                u = rows[j]
                if u["id"] in meta: yield sf.read(io.BytesIO(u["audio"]["bytes"]), dtype="float32")[0], meta[u["id"]]
        if not forever: return


def batches(split, seed, seconds=64, augment=True):
    r = np.random.default_rng(seed); src = utterances(split, seed); pool = [next(src) for _ in range(60)]
    while True:
        T = float(r.choice([1.0, 1.5, 2.5, 4.0])); B = int(seconds / T); N = int(T * SR); F = (N - 400) // HOP + 1; X = np.zeros((B, N), np.float32); Y = np.full((B, F), -1)
        for i in range(B):
            if r.uniform() < 0.25: pool[r.integers(len(pool))] = next(src)
            x, ph = pool[r.integers(len(pool))]; s = math.exp(r.uniform(-0.18, 0.18)) if augment else 1.0; n = int(N * s) + 2
            if len(x) <= n: continue
            a = int(r.integers(0, len(x) - n)); X[i] = np.interp(np.arange(N) * s, np.arange(n), x[a:a + n])
            t = (a + (np.arange(F) * HOP + 200) * s) / SR; st = np.array([p[0] for p in ph]); lab = np.array([phone_id(p[2]) if p[2] != "spn" else -1 for p in ph]); j = np.searchsorted(st, t, "right") - 1
            Y[i] = np.where((j >= 0) & (t < ph[-1][1]), lab[np.maximum(j, 0)], 0)
        if augment:
            S = np.fft.rfft(X); m = np.linspace(0, 1, S.shape[1]) ** 0.5; g = np.stack([np.interp(m, np.linspace(0, 1, 7), r.normal(0, 4.5, 7)) for _ in range(B)]); X = np.fft.irfft(S * 10 ** (g / 20), N).astype(np.float32)
            e = np.sqrt((X ** 2).mean(1, keepdims=True)) + 1e-6; col = np.fft.irfft(np.fft.rfft(r.normal(size=X.shape)) * 10 ** (np.stack([np.interp(m, np.linspace(0, 1, 5), r.normal(0, 5, 5)) for _ in range(B)]) / 20), N)
            X = X + (col / col.std(1, keepdims=True) * e * 10 ** (-r.uniform(3, 45, (B, 1)) / 20)).astype(np.float32)
        yield torch.from_numpy(X), torch.from_numpy(Y)


def accuracy(net, n=8):
    net.eval(); src = batches("dev-clean", 7, 48, augment=False); ok = tot = 0
    with torch.no_grad():
        for _ in range(n):
            x, y = next(src); z = net(x); L = min(z.shape[2], y.shape[1]); p = z[:, :, :L].argmax(1); y = y[:, :L]; k = y > 0; ok += (p == y)[k].sum().item(); tot += k.sum().item()
    net.train(); net.body.eval(); return ok / tot


def main():
    if sys.argv[1] == "test":
        torch.set_num_threads(2); n = load(sys.argv[2]); x = torch.randn(32, 16000); n.features(x); t = time.time(); [n(x) for _ in range(3)]; print("speed %.0f x real time" % (96 / (time.time() - t))); print("accuracy", accuracy(n)); return
    out, minutes = sys.argv[2], float(sys.argv[3]); torch.set_num_threads(int(sys.argv[4]) if len(sys.argv) > 4 else 3); torch.manual_seed(0)
    net = Big(sys.argv[5] if len(sys.argv) > 5 else "wav2vec2"); net.train(); net.body.eval(); opt = torch.optim.AdamW([net.mix, *net.head.parameters()], 1.5e-3, weight_decay=0.01); q = queue.Queue(6)
    threading.Thread(target=lambda: [q.put(b) for b in batches("train-clean-100", 0)], daemon=True).start(); t0 = time.time(); step = 0; run = 0; sec = 0
    while time.time() - t0 < 60 * minutes:
        fr = (time.time() - t0) / 60 / minutes
        for g in opt.param_groups: g["lr"] = 1.5e-3 * min(1, (step + 1) / 50) * (0.5 + 0.5 * math.cos(math.pi * min(1, fr))) + 1e-5
        x, y = q.get(); z = net(x); L = min(z.shape[2], y.shape[1]); l = nn.functional.cross_entropy(z[:, :, :L], y[:, :L], ignore_index=-1, label_smoothing=0.05); opt.zero_grad(); l.backward(); opt.step(); step += 1; sec += x.numel() / SR; run = 0.97 * run + 0.03 * l.item()
        if step % 100 == 0: print(f"step {step} min {(time.time() - t0) / 60:.1f} loss {run / (1 - 0.97 ** step):.3f} heard {sec / 3600:.2f} h", flush=True)
        if step % 300 == 0: print("  accuracy per 20 ms frame, held-out speakers: %.4f" % accuracy(net), "mix", np.round(torch.softmax(net.mix, 0).detach().numpy(), 2), flush=True); torch.save(net.small(), out)
    torch.save(net.small(), out); print("final accuracy %.4f after %.1f h" % (accuracy(net, 20), sec / 3600), flush=True)


if __name__ == "__main__":
    main()
