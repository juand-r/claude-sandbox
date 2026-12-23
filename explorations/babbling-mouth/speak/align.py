"""Find when each phoneme is spoken in the LJ Speech recordings (one reader, 24 h, public domain) and the pitch there.

The trained listener scores every 10 ms; dynamic programming finds the best timing for the known phoneme string.
usage: align.py LISTENER.pt OUT.json WORKER NWORKERS [max files]"""
import json, os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../listener", HERE + "/../learn"]
import numpy as np, soundfile as sf, torch, pyworld
from scipy.signal import resample_poly
import text as tx
from ears import logmel, phone_id, PHONES
from net import Listener, normalise
torch.set_num_threads(1)
LJ = "/home/user/work/data/LJSpeech-1.1"


def viterbi(lp, states, optional):
    """lp [T, P] log-likelihoods; states: phone ids; optional[s]: silence that may be skipped. -> state per frame"""
    T, S = len(lp), len(states); e = lp[:, states]; NEG = -1e9
    a = np.full(S, NEG); a[0] = e[0, 0]
    if optional[0]: a[1] = e[0, 1]
    back = np.zeros((T, S), np.int8); skip = np.zeros(S, bool); skip[2:] = optional[1:-1]
    for t in range(1, T):
        b1 = np.concatenate([[NEG], a[:-1]]); b2 = np.where(skip, np.concatenate([[NEG, NEG], a[:-2]]), NEG)
        st = np.stack([a, b1, b2]); j = st.argmax(0); back[t] = j; a = st[j, np.arange(S)] + e[t]
    s = S - 1 if (not optional[-1] or a[S - 1] >= a[S - 2]) else S - 2
    sc = a[s] / T; path = np.empty(T, int)
    for t in range(T - 1, -1, -1):
        path[t] = s; s -= int(back[t, s])
    return path, sc


def main():
    ck, out, w, nw = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); lim = int(sys.argv[5]) if len(sys.argv) > 5 else 10 ** 9
    d = torch.load(ck, weights_only=False); net = Listener(d["ch"]).eval(); net.load_state_dict(d["state"]); lex = tx.Lexicon()
    rows = [l.rstrip("\n").split("|") for l in open(f"{LJ}/metadata.csv", encoding="utf8")][:lim][w::nw]; res = []
    for uid, _, txt in rows:
        try: words = tx.transcribe(txt, lex)
        except KeyError: continue
        x, sr = sf.read(f"{LJ}/wavs/{uid}.wav", dtype="float64")
        y = resample_poly(x, 320, 441).astype(np.float32)
        with torch.no_grad(), torch.autocast("cpu", dtype=torch.bfloat16): z = net(normalise(logmel(y[None])))
        lp = torch.log_softmax(z.float(), 1)[0].T.numpy()
        st, opt, src = [0], [True], [(-1, -1)]
        for i, wd in enumerate(words):
            for k, p in enumerate(wd["phones"]): st.append(phone_id(p)); opt.append(False); src.append((i, k))
            st.append(0); opt.append(True); src.append((i, -1))
        if len(lp) < len(st) + 5: continue
        path, sc = viterbi(lp, np.array(st), np.array(opt))
        f0, t = pyworld.dio(x, sr, f0_floor=90, f0_ceil=450, frame_period=5.0); f0 = pyworld.stonemask(x, f0, t, sr)
        segs = []
        for s in range(len(st)):
            fr = np.where(path == s)[0]
            if len(fr) == 0: continue
            a, b = fr[0], fr[-1] + 1; f = f0[2 * a:2 * b]; n = len(f); pts = []
            for q in range(3):
                g = f[q * n // 3:max(q * n // 3 + 1, (q + 1) * n // 3)]; g = g[g > 0]; pts.append(round(float(np.median(g)), 1) if len(g) else 0)
            i, k = src[s]; e = float(np.log(np.mean(x[int(a * sr / 100):int(b * sr / 100)] ** 2) + 1e-9))
            segs.append([i, k, int(a), int(b), pts, round(e, 2)])
        res.append(dict(id=uid, score=round(float(sc), 3), words=[(q["word"], q["phones"], q["brk"], int(q["func"])) for q in words], segs=segs))
        if len(res) % 200 == 0: print(w, len(res), np.mean([r["score"] for r in res]), flush=True)
    json.dump(res, open(out, "w")); print("done", w, len(res), flush=True)


if __name__ == "__main__":
    main()
