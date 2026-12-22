"""First look: activity, and how many letters back a linear readout can recall."""
import sys, time, numpy as np
from brain import *
gain, ticks = float(sys.argv[1]), int(sys.argv[2])
ids = text_ids(HERE + "/../life-lm/train/data/pg10.txt")
W, nr = load(5)
orn = np.flatnonzero((nr["class"] == "olfactory") & (nr.flow == "afferent"))
dn = np.flatnonzero(nr.super_class == "descending")
b = Brain(W, orn, gain=gain); B, T, burn = 64, 330, 30
b.reset(B); s = ids[: B * T].reshape(B, T).T; X = []; t0 = time.time()
for t in range(T):
    for _ in range(ticks): b.step(s[t])
    if t >= burn: X.append(b.x[dn].T.copy())
X = np.stack(X); act = (b.x > .01).mean()
X = (X - X.mean((0, 1))) / (X.std((0, 1)) + 1e-6)
tr, te = X[:, :48].reshape(-1, len(dn)), X[:, 48:].reshape(-1, len(dn))
G = np.linalg.inv(tr.T @ tr + 100 * np.eye(len(dn))) @ tr.T
out = []
for d in (-1, 0, 1, 2, 3, 5, 8):
    y = s[burn - d: T - d] if d >= 0 else np.vstack([s[burn + 1:], s[-1:]])
    p = te @ (G @ np.eye(28)[y[:, :48].reshape(-1)]); out.append(f"{'next' if d < 0 else d}:{(p.argmax(1) == y[:, 48:].reshape(-1)).mean():.2f}")
print(f"gain {gain} ticks {ticks} text {len(ids)} active {act:.3f} live outputs {(b.x[dn].std(1) > 1e-6).sum()}/{len(dn)} ms/tick {1e3*(time.time()-t0)/T/ticks:.0f} | recall", *out)
