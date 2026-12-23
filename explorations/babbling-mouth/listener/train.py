"""Train the listener on LibriSpeech train-clean-100 (about 100 hours, 251 speakers).
usage: train.py FEAT_DIR OUT.pt MINUTES [channels] [seed]"""
import sys, time, json, glob, math
import numpy as np, torch, torch.nn as nn
from net import Listener, normalise
from ears import PHONES, NMEL
fdir, out, minutes = sys.argv[1], sys.argv[2], float(sys.argv[3])
ch = int(sys.argv[4]) if len(sys.argv) > 4 else 320
seed = int(sys.argv[5]) if len(sys.argv) > 5 else 0
torch.manual_seed(seed); rng = np.random.default_rng(seed)
F = [np.load(f, mmap_mode="r") for f in sorted(glob.glob(f"{fdir}/train-clean-100.*.feat.npy"))]
L = [np.load(f) for f in sorted(glob.glob(f"{fdir}/train-clean-100.*.lab.npy"))]
size = np.array([len(l) for l in L]); prob = size / size.sum()
FD, LD = np.load(f"{fdir}/dev-clean.0.feat.npy", mmap_mode="r"), np.load(f"{fdir}/dev-clean.0.lab.npy")
BS, T = 96, 256


def batch():
    x = np.empty((BS, T, NMEL), np.float32); y = np.empty((BS, T), np.int64)
    for i in range(BS):
        s = rng.choice(len(F), p=prob); a = rng.integers(0, size[s] - T)
        x[i] = F[s][a:a + T]; y[i] = L[s][a:a + T]
    return torch.from_numpy(x).transpose(1, 2), torch.from_numpy(y)


def augment(m):
    """Other rooms, other microphones, other throats: so that the listener does not insist on one kind of voice."""
    B = m.shape[0]
    # stretch the frequency axis (longer or shorter vocal tracts)
    a = torch.exp(torch.empty(B, 1).uniform_(-0.16, 0.16)); pos = (torch.arange(NMEL)[None] * a).clamp(0, NMEL - 1.001)
    i = pos.long(); f = (pos - i)[:, :, None]
    lo = torch.gather(m, 1, i[:, :, None].expand(-1, -1, m.shape[2])); hi = torch.gather(m, 1, (i + 1)[:, :, None].expand(-1, -1, m.shape[2]))
    m = lo * (1 - f) + hi * f
    # smooth random equaliser and tilt
    k = torch.randn(B, 7) * 1.1; g = nn.functional.interpolate(k[:, None], NMEL, mode="linear", align_corners=True)[:, 0]
    m = m + g[:, :, None] + (torch.linspace(-1, 1, NMEL)[None] * torch.randn(B, 1) * 1.2)[:, :, None]
    # steady background noise with a random smooth spectrum, at 0 to 45 dB below the speech
    lev = torch.logsumexp(m, 1).mean(1) - math.log(NMEL)
    n = nn.functional.interpolate(torch.randn(B, 1, 5) * 1.5, NMEL, mode="linear", align_corners=True)[:, 0]
    n = n - n.mean(1, keepdim=True) + lev[:, None] - torch.empty(B, 1).uniform_(0.0, 10.4)
    m = torch.logaddexp(m, n[:, :, None] + torch.randn_like(m) * 0.45)
    # masks
    for b in range(B):
        for _ in range(2):
            w = int(rng.integers(0, 10)); s = int(rng.integers(0, NMEL - w)); m[b, s:s + w] = m[b].mean()
        w = int(rng.integers(0, 12)); s = int(rng.integers(0, T - w)); m[b, :, s:s + w] = m[b].min()
    return m


net = Listener(ch); print("parameters", sum(p.numel() for p in net.parameters()), "hours", size.sum() / 360000, flush=True)
opt = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=0.01)
lossf = nn.CrossEntropyLoss(ignore_index=-1, label_smoothing=0.05)


def evaluate():
    net.eval(); ok = tot = 0; r = np.random.default_rng(1)
    with torch.no_grad():
        for _ in range(12):
            st = r.integers(0, len(LD) - 400, 64)
            x = torch.from_numpy(np.stack([FD[a:a + 400] for a in st]).astype(np.float32)).transpose(1, 2)
            y = torch.from_numpy(np.stack([LD[a:a + 400] for a in st]).astype(np.int64))
            p = net(normalise(x)).argmax(1); k = y > 0; ok += (p == y)[k].sum().item(); tot += k.sum().item()
    net.train(); return ok / tot


t0 = time.time(); step = 0; run = 0.0
while True:
    frac = (time.time() - t0) / (60 * minutes)
    if frac >= 1:
        break
    for g in opt.param_groups:
        g["lr"] = 2.5e-3 * min(1, step / 200) * (0.5 * (1 + math.cos(math.pi * min(1, frac)))) + 1e-6
    x, y = batch(); x = normalise(augment(x))
    with torch.autocast("cpu", dtype=torch.bfloat16):
        z = net(x)
    loss = lossf(z.float(), y); opt.zero_grad(); loss.backward()
    nn.utils.clip_grad_norm_(net.parameters(), 2.0); opt.step(); run = 0.98 * run + 0.02 * loss.item(); step += 1
    if step % 200 == 0:
        print(f"step {step} min {(time.time() - t0) / 60:.1f} loss {run / (1 - 0.98 ** step):.3f} dev phone-frame accuracy {evaluate():.4f} audio seen {step * BS * T / 360000:.1f} h", flush=True)
        torch.save(dict(state=net.state_dict(), ch=ch, step=step), out)
print("final dev accuracy", evaluate(), flush=True); torch.save(dict(state=net.state_dict(), ch=ch, step=step), out)
