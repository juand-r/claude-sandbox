"""Seconds per training character on the full brain, for a few batch sizes."""
import sys, time, numpy as np
from brain import load
from model import FlyNet, V, BOS
W, nr = load(5)
orn = np.flatnonzero((nr["class"] == "olfactory") & (nr.flow == "afferent"))
dn = np.flatnonzero(nr.super_class == "descending")
for B in map(int, sys.argv[1:]):
    net = FlyNet(W, orn, dn, gain=2.0, B=B, K=3)
    L = 16
    chars = np.random.default_rng(0).integers(1, V, size=(L + 1, B))
    net.train_step(chars)                       # warm-up, allocates buffers
    t0 = time.time(); net.train_step(chars); dt = time.time() - t0
    w, wc, a = net._weights(); E = np.ascontiguousarray(net.p["E"].numpy())
    cur = np.random.default_rng(1).random((net.n, B)).astype(np.float32); nxt = np.empty_like(cur)
    cidx = (chars[0] * E.shape[1]).astype(np.int32)
    t1 = time.time()
    for _ in range(20): net._tick(w, a, E, cidx, cur, nxt)
    f = (time.time() - t1) / 20
    print(f"B={B}: train step {dt:.2f} s for {L*B} chars = {L*B/dt:.0f} chars/s; forward tick {1e3*f:.1f} ms; "
          f"backward+rest per tick {1e3*(dt/(L*3) - f):.1f} ms; active fraction {(net.state > 0.01).mean():.2f}", flush=True)
