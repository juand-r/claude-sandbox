"""What did it find? Three measurements on the learned plans that a phonetician would make on a person.

usage: postures.py place PLANS.json     where the tract is narrowest during each consonant, whether the nose is open and the folds vibrate,
                                        beside what a textbook says
       postures.py vot PLANS.json       voice onset time: from the release of a stop at the start of a syllable to the first vibration of the folds
       postures.py vowels PLANS.json [NAME]    resonances of the vowels in "heed, hid, head, had, hod, hawed, hood, who'd, hud, heard", the words that Peterson and
                                        Barney (1952) recorded with 33 men; compared with their measurements
Results go to evaluate/results/place.json, vot.json and vowels.json."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + "/../learn", HERE + "/../engine", HERE + "/../listener"]
import numpy as np
import motor as m
from motor import v

# cells of the tract from the folds (0) to the lips (39), by the wall opposite the tongue
REGIONS = [(5, 17, "throat"), (17, 27, "soft palate"), (27, 33, "hard palate"), (33, 35, "behind the ridge"), (35, 37, "gum ridge"), (37, 38, "teeth"), (38, 40, "lips")]
BOOK = dict(P=("lips", 0, 0), B=("lips", 0, 1), M=("lips", 1, 1), W=("lips", 0, 1), F=("lips", 0, 0), V=("lips", 0, 1), TH=("teeth", 0, 0), DH=("teeth", 0, 1), T=("gum ridge", 0, 0), D=("gum ridge", 0, 1), N=("gum ridge", 1, 1),
            S=("gum ridge", 0, 0), Z=("gum ridge", 0, 1), L=("gum ridge", 0, 1), SH=("behind the ridge", 0, 0), ZH=("behind the ridge", 0, 1), CH=("behind the ridge", 0, 0), JH=("behind the ridge", 0, 1), R=("behind the ridge", 0, 1),
            Y=("hard palate", 0, 1), K=("soft palate", 0, 0), G=("soft palate", 0, 1), NG=("soft palate", 1, 1))
region = lambda k: next(n for a, b, n in REGIONS if a <= k < b)


def vibrates(tr, t, width=.022):
    """Do the folds open and close around time t? tr: columns of v.trace"""
    g = tr[max(0, int((t - width / 2) * v.FS)):int((t + width / 2) * v.FS), 1]; return bool(g.max() - g.min() > .015 and g.min() < .35 * g.max())


def areas(c):
    """-> area of every cell [frames, 40], opening to the nose [frames]"""
    g = [v.geometry(x[:11]) for x in c]; return np.array([q[0] for q in g]), np.array([q[2] for q in g])


def place(path):
    pl = m.Plans.load(path); out = {}
    for name, (where, nose, voice) in BOOK.items():
        got = []
        for vw in ("AA", "IY", "UW", "EH"):
            ph = [0, m.PID[vw], m.PID[name], m.PID[vw], 0]; bo = np.array([0, .1, .3, .41, .62, .8]); c = m.controls(pl, np.array(ph), bo, 118.)[0]; A, vp = areas(c); tr = v.trace(c); f0, f1 = int(.30 * v.FPS), int(.41 * v.FPS); B = A[f0:f1, 5:]; f, k = np.unravel_index(B.argmin(), B.shape)
            got.append(dict(vowel=vw, region=region(k + 5), cell=int(k + 5), area=round(float(B[f, k]), 3), nose=round(float(vp[f0 + f]), 2), voiced=vibrates(tr, .3 + (f + .5) / v.FPS)))
        rs = [g["region"] for g in got]; top = max(set(rs), key=rs.count); n = np.mean([g["nose"] > .1 for g in got]) >= .5; w = np.mean([g["voiced"] for g in got]) >= .5
        out[name] = dict(region=top, agree=rs.count(top), book=where, same_place=top == where, nose=bool(n), same_nose=bool(n) == bool(nose), voiced=bool(w), same_voice=bool(w) == bool(voice), area=round(float(np.median([g["area"] for g in got])), 3), contexts=got)
        o = out[name]; print(f"{name:3s} narrowest at the {top:17s} ({rs.count(top)} of 4 contexts, {o['area']:.2f} cm2), book: {where:17s} {'' if o['same_place'] else '<- differs':10s} nose {'open' if n else 'shut'}{'' if o['same_nose'] else ' <- differs'}, folds {'vibrate' if w else 'still'}{'' if o['same_voice'] else ' <- differs'}")
    print("place as in the book: %d of %d; nose: %d; voice: %d" % tuple([sum(o["same_place"] for o in out.values()), len(out)] + [sum(o[k] for o in out.values()) for k in ("same_nose", "same_voice")])); json.dump(dict(plans="/".join(path.split("/")[-2:]), consonants=out), open(HERE + "/../evaluate/results/place.json", "w"), indent=1)


def vot(path):
    pl = m.Plans.load(path); out = {}
    for name in "PTKBDG":
        ms = []
        for vw in ("AA", "IY", "EH", "AO", "AY"):
            ph = [0, m.PID[name], m.PID[vw], 0]; bo = np.array([0, .15, .26, .56, .75]); c = m.controls(pl, np.array(ph), bo, 118.)[0]; A, _ = areas(c); tr = v.trace(c); a = A[:, 17:].min(1); closed = np.where(a[int(.10 * v.FPS):int(.36 * v.FPS)] < .02)[0]
            if not len(closed): continue
            rel = .10 + (closed[-1] + 1) / v.FPS; t = np.arange(rel - .12, rel + .2, .002); on = [x for x in t if vibrates(tr, x) and vibrates(tr, x + .012)]                    # voicing that lasts
            if on: ms.append(1000 * (on[0] - rel))
        out[name] = dict(ms=[round(x) for x in ms], median=float(np.median(ms)) if ms else None); print(name, "voice onset", "no closure or no voice found" if not ms else f"{np.median(ms):+.0f} ms after the release (single cases {' '.join('%+.0f' % x for x in ms)})")
    json.dump(dict(plans="/".join(path.split("/")[-2:]), stops=out), open(HERE + "/../evaluate/results/vot.json", "w"), indent=1)


def men(path="/home/user/work/data/pb52/orig/PetersonBarney/verified_pb.data"):
    """-> {vowel: [66, 3] first three resonances of 33 men, two recordings each}"""
    out = {}
    for l in open(path):
        q = l.split()
        if q[0] == "1": out.setdefault(q[3].lstrip("*"), []).append([float(x) for x in q[5:8]])
    return {k: np.array(x) for k, x in out.items()}


def vowels(path, name="vowels"):
    """The resonances are computed from the shape of the mouth and throat in the middle of the vowel, with the nose shut: an open nose adds resonances of its
    own, which would be counted as F1 or F2. How far the nose is really open is reported beside them. A vowel counts as inside the men's range if it is no farther
    from their average (Mahalanobis distance on log F1 and log F2) than 95% of the men's own recordings."""
    pl = m.Plans.load(path); M = men(); assert all(len(x) == 66 for x in M.values()); out = {}
    for vw, X in M.items():
        ph = np.array([0, m.PID["HH"], m.PID[vw], m.PID["D"], 0]); bo = np.array([0, .12, .20, .42, .50, .65]); c = m.controls(pl, ph, bo, 118.)[0]; g = [v.geometry(x[:11]) for x in c[int(.29 * v.FPS):int(.33 * v.FPS)]]
        F = np.median(v.formants(np.array([q[0] for q in g]), np.array([q[1] for q in g]), np.zeros(len(g)), k=3), 0); nose = float(np.median([q[2] for q in g])); L = np.log(X[:, :2]); mu, C = L.mean(0), np.linalg.inv(np.cov(L.T)); d = lambda q: float(np.sqrt((q - mu) @ C @ (q - mu))); near = {k: float(np.sqrt((np.log(F[:2]) - np.log(Y[:, :2]).mean(0)) @ np.linalg.inv(np.cov(np.log(Y[:, :2]).T)) @ (np.log(F[:2]) - np.log(Y[:, :2]).mean(0)))) for k, Y in M.items()}
        out[vw] = dict(F=[round(float(x)) for x in F], men=[round(float(x)) for x in X.mean(0)], distance=round(d(np.log(F[:2])), 2), limit=round(float(np.percentile([d(q) for q in L], 95)), 2), nearest=min(near, key=near.get)); o = out[vw]; o["nose_cm2"] = round(nose, 2); o["inside"] = o["distance"] <= o["limit"]
        print(f"{vw:3s} F1 F2 F3 = {o['F']}  men's average {o['men']}  distance {o['distance']:.1f} (95% of men within {o['limit']:.1f}) {'inside' if o['inside'] else 'OUTSIDE'}, nearest {o['nearest']}; nose open {nose:.2f} cm2")
    print("inside the range of the men:", sum(o["inside"] for o in out.values()), "of", len(out), "; nearest to its own vowel:", sum(o["nearest"] == k for k, o in out.items())); json.dump(dict(plans="/".join(path.split("/")[-2:]), vowels=out), open(f"{HERE}/../evaluate/results/{name}.json", "w"), indent=1)


if __name__ == "__main__":
    os.makedirs(HERE + "/../evaluate/results", exist_ok=True); globals()[sys.argv[1]](*sys.argv[2:])
