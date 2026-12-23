"""Voice onset time measured from sound alone, the same way for the simulated mouth and for the human reader.

Release: the steepest rise of energy above 1.5 kHz. Voice: the first moment after it when the energy between 80 and 500 Hz comes within
15 dB of the vowel's level. If that energy is already there at the release, the stop counts as voiced throughout (0 ms).
usage: onset.py check PLANS.json             against the true moment in the simulation
       onset.py human ALIGN_GLOB [N]         stops at the start of a word, before a stressed vowel, in LJ Speech -> evaluate/results/onset_human.json
       onset.py mouth PLANS.json ALIGN_GLOB [N]    the same sentences spoken by the mouth -> evaluate/results/onset_mouth.json"""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + "/../learn", HERE + "/../engine", HERE + "/../listener", HERE + "/../report", HERE + "/../speak"]
import numpy as np
from scipy.signal import butter, sosfiltfilt

STEP = .001


def energy(x, fs, band, width):
    """Log energy (dB) in a band, one value per millisecond, averaged over a window of the given width in seconds"""
    sos = butter(4, band, "band" if len(band) == 2 else "high", fs=fs, output="sos") if len(band) == 2 else butter(4, band[0], "high", fs=fs, output="sos")
    e = np.cumsum(np.r_[0, sosfiltfilt(sos, x) ** 2]); t = np.arange(0, len(x) / fs, STEP); a = np.clip(((t - width / 2) * fs).astype(int), 0, len(x)); b = np.clip(((t + width / 2) * fs).astype(int), 1, len(x)); return 10 * np.log10((e[b] - e[a]) / np.maximum(1, b - a) + 1e-12)


def onset(x, fs, start, end, vowel_end):
    """x: audio; the stop lies between start and end (s), the vowel after it ends at vowel_end -> milliseconds, or None"""
    hi, lo = energy(x, fs, (1500,), .004), energy(x, fs, (80, 500), .012); k = lambda t: int(round(t / STEP)); a, b = k(start + .01), k(end + .04); d = 4
    if a < d or b + d >= len(hi): return None
    rise = hi[a + d:b + d] - hi[a - d:b - d]; j = a + int(rise.argmax()); top = np.percentile(lo[k(end):k(vowel_end)], 90); on = np.where(lo[j:k(vowel_end)] > top - 15)[0]
    return None if rise.max() < 8 or not len(on) else float(on[0])


def check(path):
    import motor as m, postures as p
    from motor import v
    pl = m.Plans.load(path); T, S = [], []
    for name in "PTKBDG":
        for vw in ("AA", "IY", "EH", "AO", "AY"):
            ph = [0, m.PID["AX"], m.PID[name], m.PID[vw], 0]; bo = np.array([0, .1, .18, .29, .55, .75]); c = m.controls(pl, np.array(ph), bo, 118.)[0]; A, _ = p.areas(c); tr = v.trace(c); a = A[:, 17:].min(1); s0 = int(.15 * v.FPS); closed = np.where(a[s0:int(.36 * v.FPS)] < .02)[0]
            if not len(closed): continue
            rel = .15 + (closed[-1] + 1) / v.FPS; on = [x for x in np.arange(rel, rel + .2, .001) if p.vibrates(tr, x) and p.vibrates(tr, x + .012)]; s = onset(tr[:, 0], v.FS, .18, .29, .55)
            if on and s is not None: T.append(1000 * (on[0] - rel)); S.append(s)
    T, S = np.array(T), np.array(S); print(len(T), "stops: true", np.round(T).astype(int).tolist(), "\n measured from sound", np.round(S).astype(int).tolist(), "\n median error %.0f ms, median absolute error %.0f ms, correlation %.2f" % (np.median(S - T), np.median(np.abs(S - T)), np.corrcoef(S, T)[0, 1]))


def tokens(words, spans, x, fs, out):
    """Every word-initial stop before a vowel. words: [(word, phones, ...)]; spans: {(word, sound): (start, end)} in seconds"""
    from motor import VOWELS
    bare = lambda q: "".join(c for c in q if not c.isdigit())
    for i, w in enumerate(words):
        p = [bare(q) for q in w[1]]
        if len(p) < 2 or p[0] not in out or p[1] not in VOWELS or p[1] == "AX" or (i, 0) not in spans or (i, 1) not in spans: continue
        o = onset(x, fs, *spans[(i, 0)], spans[(i, 1)][1])
        if o is not None: out[p[0]].append(o)


def summary(out, name, **info):
    r = {k: dict(n=len(z), median=float(np.median(z)), quarter=float(np.percentile(z, 25)), three_quarters=float(np.percentile(z, 75))) for k, z in out.items() if z}
    for k, q in r.items(): print(f"{k}: median {q['median']:.0f} ms, middle half {q['quarter']:.0f} to {q['three_quarters']:.0f} ms, {q['n']} cases")
    os.makedirs(HERE + "/results", exist_ok=True); json.dump(dict(info, stops=r), open(f"{HERE}/results/onset_{name}.json", "w"), indent=1)


def chosen(pattern, n):
    U = [u for f in sorted(glob.glob(pattern)) for u in json.load(open(f)) if u["score"] > -1.2]; np.random.default_rng(3).shuffle(U); return U[:int(n)]


def human(pattern, n=400):
    import soundfile as sf
    out = {k: [] for k in "PTKBDG"}
    for u in chosen(pattern, n): x, fs = sf.read(f"/home/user/work/data/LJSpeech-1.1/wavs/{u['id']}.wav"); tokens(u["words"], {(s[0], s[1]): (s[2] / 100, s[3] / 100) for s in u["segs"]}, x, fs, out)
    summary(out, "human", source="LJ Speech, one reader", sentences=int(n))


def mouth(plans, pattern, n=64):
    import devscore, say
    from motor import v
    out = {k: [] for k in "PTKBDG"}; sp = say.Speaker(plans); text = {l.split("|")[0]: l.rstrip("\n").split("|")[-1] for l in open("/home/user/work/data/LJSpeech-1.1/metadata.csv", encoding="utf8")}; U = [text[u["id"]] for u in chosen(pattern, n)]
    ys = devscore.speak_controls([sp.controls(t) for t in U])
    for t, y in zip(U, ys):
        _, bo, _, words, where = sp.score(t); spans, c = {}, {}
        for s, i in enumerate(where):
            if i >= 0: k = c.get(i, 0); spans[(int(i), k)] = (bo[s], bo[s + 1]); c[i] = k + 1
        tokens([(w["word"], w["phones"]) for w in words], spans, y, v.FS, out)
    summary(out, "mouth", plans="/".join(plans.split("/")[-2:]), sentences=int(n))


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
