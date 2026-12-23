"""What do the listeners hear in place of each intended sound? Development sentences, durations of the human reader.

usage: heard.py PLANS.json|human N LISTENER.pt[,LISTENER.pt]        human: the original recordings of the same sentences, for comparison
Prints for every plan: how often it occurred, the geometric mean of the probability given to the intended sound, and what was heard instead."""
import collections, json, os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../learn", HERE + "/../speak", HERE + "/../engine", HERE + "/../listener"]
import numpy as np, torch
import devscore as d, hear, motor as m
from motor import v
from ears import PHONES
torch.set_num_threads(int(os.environ["OMP_NUM_THREADS"]))


def middle(lp, bounds, step, first, lo=.25, hi=.9):
    """Mean probability of every phoneme over the middle of every sound [S, P]"""
    out = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        f0 = int(np.ceil((a + lo * (b - a) - first) / step)); f1 = int(np.floor((a + hi * (b - a) - first) / step)) + 1
        if f1 <= f0: f0 = int(round(((a + b) / 2 - first) / step)); f1 = f0 + 1
        f0, f1 = max(0, min(f0, len(lp) - 1)), max(1, min(f1, len(lp))); out.append(np.exp(lp[f0:f1]).mean(0))
    return np.array(out)


def listen(ears, y, bounds):
    """One recording at 24 kHz -> probabilities [S, P], mean over the listeners"""
    Q = []
    for e in ears:
        if isinstance(e, hear.BigEar): lp, _ = e.run(y[None], 25, False); Q.append(middle(lp[0], bounds, .020, .0125))
        else: Q.append(middle(e.logp(y[None], 25)[0], bounds, .010, .005))
    return np.mean(Q, 0)


def people(U):
    """The human recordings of the sentences at 24 kHz, shifted so that the phoneme times of devset.json fit"""
    import io, pyarrow.parquet as pq, soundfile as sf
    from scipy.signal import resample_poly
    from ears import phone_id
    late = {u["id"]: phone_id(u["phones"][0][2]) != 0 for u in json.load(open("/home/user/work/feat/dev-clean.0.meta.json"))}; want = {u["id"] for u in U}
    rows = {r["id"]: r for r in pq.read_table("/home/user/work/data/libri/dev-clean-0000.parquet", columns=["id", "audio"]).to_pylist() if r["id"] in want}; out = []
    for u in U: x, sr = sf.read(io.BytesIO(rows[u["id"]]["audio"]["bytes"])); assert sr == 16000; out.append(resample_poly(np.r_[np.zeros(1600 if late[u["id"]] else 0), x], 3, 2).astype(np.float32))
    return out


def main():
    n = int(sys.argv[2]); U = json.load(open("/home/user/work/devset.json"))[:n]; ears = hear.ears(sys.argv[3]); ys = people(U) if sys.argv[1] == "human" else d.speak(m.Plans.load(sys.argv[1]), U); right, got = collections.defaultdict(list), collections.defaultdict(lambda: np.zeros(m.P))
    for u, y in zip(U, ys):
        ph, bo = np.array(u["phones"]), np.array(u["bounds"]); Q = listen(ears, y, bo)
        for q, p, x in zip(m.plan_index(ph), ph, Q):
            if p > 0: right[int(q)].append(np.log(x[p] + 1e-6)); got[int(q)] += x
    order = sorted(right, key=lambda q: np.mean(right[q])); tot = np.concatenate([right[q] for q in right]); print("all sounds: %.3f (geometric mean), %d sounds" % (np.exp(tot.mean()), len(tot)))
    for q in order:
        x = got[q] / len(right[q]); top = np.argsort(-x)[:4]; print("%-4s %4d times  %.2f   heard as " % (m.name(q), len(right[q]), np.exp(np.mean(right[q]))) + " ".join("%s %.2f" % (PHONES[t], x[t]) for t in top))


if __name__ == "__main__":
    main()
