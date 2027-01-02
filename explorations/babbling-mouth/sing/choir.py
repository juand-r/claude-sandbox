"""Sing the chorale: sixteen simulated throats, four to a part, each with its own size, using the plans learned for speech.

usage: choir.py PLANS.json OUT_DIR                                        -> choir.wav, choir.mp3, tracks for the page
       choir.py Soprano=A.json,Alto=B.json,Tenor=C.json,Bass=D.json OUT_DIR    each part with the movements it practised itself
What is set by hand here: notes and words (Bach, Troutbeck), tempo, how long consonants last, vibrato, breath pressure, the room."""
import base64, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + "/../learn", HERE + "/../engine", HERE + "/../listener"]
import numpy as np
import motor as m
from motor import v
from ears import phone_id, PHONES

BEAT = 60 / 63                                   # seconds per beat
HOLD, BREATHE = 0.55, 0.42                       # extra beats on the last note of a line; seconds for a breath
CONS = dict(P=.085, B=.07, T=.085, D=.06, K=.09, G=.07, CH=.11, JH=.09, F=.10, V=.07, TH=.09, DH=.05, S=.115, Z=.09, SH=.12, ZH=.09, HH=.07, M=.075, N=.07, NG=.08, L=.07, R=.07, W=.07, Y=.06)
GLIDE = 0.17                                     # a sung diphthong holds its first half and moves at the end
# tract length, depth, folds, natural pitch, breath pressure (cm of water), opening of the folds, place on the stage (-1 left .. 1 right).
# The high voices need more breath: at 10 cm of water the soprano's folds stay shut on half of her notes.
PARTS = {"Soprano": dict(pharynx=.79, oral=.87, depth=.92, nose=.88, fold_len=.95, fold_scale=.70, f_nat=330, larynx_tube=.80, level=18.0, pan=-.65, gain=.95, glo=.34),
         "Alto": dict(pharynx=.85, oral=.92, depth=.95, nose=.92, fold_len=1.08, fold_scale=.80, f_nat=230, larynx_tube=.78, level=16.0, pan=-.22, gain=.9, glo=.34),
         "Tenor": dict(pharynx=.98, oral=.99, depth=1.0, nose=1.0, fold_len=1.35, fold_scale=.95, f_nat=160, larynx_tube=.75, level=14.0, pan=.25, gain=.95, glo=.33),
         "Bass": dict(pharynx=1.12, oral=1.06, depth=1.04, nose=1.05, fold_len=1.6, fold_scale=1.1, f_nat=105, larynx_tube=.75, level=12.0, pan=.65, gain=1.05, glo=.32)}
FOUR = 4


def clock(beat, line):
    """Time of a beat, with a hold and a breath at the end of every line."""
    return 0.6 + (beat + (16 if line >= 2 else 0)) * BEAT + line * (HOLD * BEAT + BREATHE)


def lay_out(voice, r, spread, clock=clock):
    """Syllables -> phones with times. Vowels start on the beat; consonants borrow time from the note before."""
    ph, st, fade = [0], [0.0], [0]; marks = []
    vowel = lambda q: q[-1].isdigit() or q in m.VOWELS
    for i, s in enumerate(voice):
        L = s["line"]; late = r.normal(0, spread); t0 = clock(s["beat"], L) + late; t1 = clock(s["beat"] + s["beats"], L) + (HOLD * BEAT if s["last"] else 0)
        k = next(j for j, q in enumerate(s["phones"]) if q in m.VOWELS); on, vw, off = s["phones"][:k], s["phones"][k], s["phones"][k + 1:]
        nxt = voice[i + 1] if i + 1 < len(voice) else None
        lead = 0 if s["last"] or nxt is None else sum(CONS[q] for q in nxt["phones"][:next(j for j, q in enumerate(nxt["phones"]) if q in m.VOWELS)])
        a = t0 - sum(CONS[q] for q in on); end = t1 - lead
        if i == 0 or voice[i - 1]["last"]: ph.append(0); st.append(st[-1] + 1e-3 if i == 0 else st[-1]); 
        for q in on: ph.append(phone_id(q)); st.append(a); a += CONS[q]
        cod = sum(CONS[q] for q in off); ve = max(end - cod, t0 + 0.12); shrink = min(1.0, max(0.4, (end - ve) / cod)) if cod else 1.0
        if vw in ("AY", "EY", "OW", "AW", "OY") and ve - t0 > GLIDE + 0.1: ph += [-phone_id(vw), phone_id(vw)]; st += [t0, ve - GLIDE]
        else: ph.append(phone_id(vw)); st.append(t0)
        a = ve
        for q in off: ph.append(phone_id(q)); st.append(a); a += CONS[q] * shrink
        marks.append((t0, ve))
        if s["last"]: ph.append(0); st.append(t1)
    return np.array(ph), np.array(st), marks


def throat(name, r=None):
    """-> anatomy of a singer of this part (with r: one of slightly different size), breath pressure, opening of the folds"""
    p = dict(PARTS[name]); level, glo = p.pop("level"), p.pop("glo"); p.pop("pan"); p.pop("gain"); wide = r.normal if r is not None else lambda mean, sd: mean
    size = 1 + wide(0, .02); anat = v.adult().copy(**{k: q * (size * (1 + wide(0, .012)) if k in ("pharynx", "oral", "depth", "nose") else 1 + wide(0, .03)) for k, q in p.items()}); anat.tremor = 0.8
    return anat, level, glo


def perform(name, voice, total, r, level, glo, solo=False, clock=clock):
    """How the part is sung, apart from the movements of the mouth -> phones (negative: the held first half of a diphthong), bounds, pitch, lung pressure, extra opening of the folds"""
    ph, st, marks = lay_out(voice, r, 0.0 if solo else 0.012, clock); keep = np.r_[True, np.diff(st) > 1e-6]                       # drop empty segments
    ph, st = ph[keep], np.maximum.accumulate(st[keep]); bounds = np.r_[st, total]; bounds[1:] = np.maximum(bounds[1:], bounds[:-1] + 0.012)
    F = int(np.ceil(total * v.FPS)); t = (np.arange(F) + .5) / v.FPS; a = np.abs(ph)
    voiced = np.array([PHONES[q] in m.VOWELS + ["M", "N", "NG", "L", "R", "W", "Y"] for q in a]); on = np.interp(t, (bounds[1:] + bounds[:-1]) / 2, voiced.astype(float)); folds = (glo - 0.30) * np.clip(on, 0, 1)
    # melody
    note = np.full(F, np.nan)
    for i, s in enumerate(voice):
        L = s["line"]
        for o, d, midi in s["tune"]:
            x0, x1 = clock(s["beat"] + o, L), clock(s["beat"] + o + d, L) + (HOLD * BEAT + BREATHE if s["last"] else 0); note[(t >= x0 - .02) & (t < x1)] = midi
    k = np.where(~np.isnan(note))[0]; note = np.interp(np.arange(F), k, note[k]); g = np.exp(-np.arange(-12, 13) ** 2 / (2 * 4.0 ** 2)); smooth = np.convolve(np.pad(note, 12, "edge"), g / g.sum(), "valid")
    change = np.r_[0, np.where(np.abs(np.diff(note)) > .1)[0] + 1]; since = np.arange(F) - change[np.searchsorted(change, np.arange(F), "right") - 1]; grow = np.clip((since / v.FPS - .18) / .35, 0, 1)
    rate = r.uniform(5.2, 5.9); depth = r.uniform(.28, .42) * (.8 if name == "Bass" else 1); wob = np.cumsum(rate * (1 + .06 * np.interp(t, np.arange(0, total + 1, .5), r.normal(size=len(np.arange(0, total + 1, .5))))) / v.FPS)
    drift = np.interp(t, np.arange(0, total + 1, .7), r.normal(0, .035, len(np.arange(0, total + 1, .7))))
    pitch = 440 * 2 ** ((smooth - 69 + (0 if solo else r.normal(0, .04)) + drift + depth * grow * np.sin(2 * np.pi * (wob + r.uniform()))) / 12)
    # breath: each line swells and relaxes
    env = np.ones(F)
    for L in range(voice[-1]["line"] + 1):
        own = [s for s in voice if s["line"] == L]; x0, x1 = clock(own[0]["beat"], L), clock(own[-1]["beat"] + own[-1]["beats"], L) + HOLD * BEAT; q = (t - x0) / (x1 - x0); k = (q >= -.1) & (q <= 1.02); env[k] = .86 + .22 * np.sin(np.pi * np.clip(q[k], 0, 1)) ** 1.0
    return ph, bounds, pitch, m.breath(bounds, list(a), F, level) * env * (1 + .012 * (note - note.mean())), folds


def sing(pl, name, voice, seed, solo=False):
    """-> controls [frames, NCTL], anatomy"""
    r = np.random.default_rng(seed); anat, level, glo = throat(name, r); ph, bounds, pitch, lungs, folds = perform(name, voice, clock(48, 7) + 1.6, r, level, glo, solo); a = np.abs(ph)
    T, W, D = pl.string(a, bounds); T[ph < 0, 1] = T[ph < 0, 0]                                                # held first half of a diphthong
    c = np.empty((len(pitch), v.NCTL), np.float32); c[:, :m.NA] = m.movements(T[None], W[None], D[None], bounds, len(pitch), pl.F)[0]; c[:, m.GLO] += folds; c[:, v.IDX["F0"]] = pitch; c[:, v.IDX["PLU"]] = lungs
    return c, anat, bounds, ph


def room(x, seconds=2.6, seed=0, fs=v.FS):
    """A stone church: late sound that dies away, faster at high pitch. Made from noise, not from a recording."""
    r = np.random.default_rng(seed); n = int(seconds * 1.3 * fs); t = np.arange(n) / fs; ir = np.zeros((2, n))
    from scipy.signal import butter, sosfilt
    for lo, hi, rt in ((60, 300, 1.15), (300, 900, 1.05), (900, 2500, .85), (2500, 5000, .6), (5000, 10000, .38)):
        w = sosfilt(butter(2, [lo, hi], "band", fs=fs, output="sos"), r.normal(size=(2, n))); ir += w * np.exp(-6.91 * t / (seconds * rt)) * np.sqrt(1 / (hi - lo)) * 30
    ir *= np.clip((t - .018) / .03, 0, 1); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True))
    from scipy.signal import fftconvolve
    return np.stack([fftconvolve(x[i], ir[i]) for i in (0, 1)])


def tuning(y, voice, fs=v.FS):
    """Sung pitch against the score: cents of error in the second half of each note longer than half a second."""
    err = []
    for s in voice:
        for o, d, midi in s["tune"]:
            if d * BEAT < .5: continue
            a = clock(s["beat"] + o + d * .45, s["line"]); w = y[int(a * fs):int((a + .19) * fs)]; f = 440 * 2 ** ((midi - 69) / 12); lags = np.arange(int(fs / f / 2 ** .25), int(fs / f * 2 ** .25) + 2)
            w = w - w.mean(); r = np.array([np.dot(w[:-k], w[k:]) for k in lags]); j = np.clip(r.argmax(), 1, len(r) - 2); k = lags[j] + .5 * (r[j - 1] - r[j + 1]) / (r[j - 1] - 2 * r[j] + r[j + 1] - 1e-12); err.append(1200 * np.log2(fs / k / f))
    return np.array(err)


def main():
    import soundfile as sf
    of = dict(q.split("=") for q in sys.argv[1].split(",")) if "=" in sys.argv[1] else {n: sys.argv[1] for n in PARTS}; pl = {n: m.Plans.load(of[n]) for n in PARTS}; out = sys.argv[2]; os.makedirs(out, exist_ok=True); score = json.load(open(f"{HERE}/chorale.json"))["voices"]; names = list(PARTS)
    J = [(n, i) for n in names for i in range(FOUR)]; S = [sing(pl[n], n, score[n], 100 * names.index(n) + i, solo=False) for n, i in J]; F = min(len(s[0]) for s in S)
    y = v.synth_many(np.stack([s[0][:F] for s in S]), [s[1] for s in S], seeds=np.arange(1, 17)); print("sung", y.shape[1] / v.FS, "s; loudness of each voice", np.round(np.sqrt((y ** 2).mean(1)), 4))
    for (n, i), q in zip(J, y): e = tuning(q, score[n]); print(f"  {n} {i + 1}: {len(e)} notes, median error {np.median(e):+.0f} cents, {np.mean(np.abs(e) < 50) * 100:.0f}% within half a semitone")
    r = np.random.default_rng(5); dry = np.zeros((2, y.shape[1])); per = {}
    for (n, i), q in zip(J, y):
        q = q / np.sqrt((q ** 2).mean()) * PARTS[n]["gain"]; pan = np.clip(PARTS[n]["pan"] + (i - 1.5) * .09, -1, 1); th = (pan + 1) * np.pi / 4; d = int(r.uniform(0, .012) * v.FS); q = np.r_[np.zeros(d), q[:len(q) - d]]
        dry[0] += q * np.cos(th); dry[1] += q * np.sin(th); per.setdefault(n, []).append(q)
    wet = room(dry)[:, :dry.shape[1] + int(1.6 * v.FS)]; mix = wet * .55; mix[:, :dry.shape[1]] += dry * .75; mix /= np.abs(mix).max() / .89
    sf.write(f"{out}/choir.wav", mix.T, v.FS); import imageio_ffmpeg
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", f"{out}/choir.wav", "-b:a", "160k", f"{out}/choir.mp3"], check=True)
    for n in names: q = np.mean(per[n], 0); sf.write(f"{out}/{n.lower()}.wav", q / np.abs(q).max() * .8, v.FS)
    # tracks for the drawing: 50 frames a second, 11 articulators and loudness, one byte each; the first singer of each part
    st = 4; tr = []
    for k, n in enumerate(names):
        c = S[k * FOUR][0][:F:st, :11]; q = y[k * FOUR][:F * v.FRAME].reshape(F, v.FRAME); e = np.sqrt((q ** 2).mean(1)); e = np.convolve(e, np.ones(st) / st, "same")[::st]; tr.append(np.c_[np.clip(c, 0, 1), np.clip(e / np.percentile(e, 98), 0, 1)])
    tr = np.round(np.stack(tr) * 255).astype(np.uint8); json.dump(dict(bytes=base64.b64encode(tr.tobytes()).decode()), open(f"{out}/choir_tracks.json", "w"))
    lines = ["Break forth, O beauteous heav'nly light,", "and usher in the morning.", "O shepherds, shrink not with affright,", "but hear the angel's warning.", "This child, now weak in infancy,", "our confidence and joy shall be,", "the pow'r of Satan breaking,", "our peace eternal making."]
    starts = [clock([0, 8, 0, 8, 16, 24, 32, 40][L], L) for L in range(8)]
    fields = v.ANAT_FIELDS; json.dump(dict(audio="data/choir.mp3", tracks="data/choir_tracks.json", fps=v.FPS / st, frames=tr.shape[1], singers=[dict(name=n, anatomy={f: round(getattr(S[k * FOUR][1], f), 4) for f in fields}) for k, n in enumerate(names)], lines=[dict(t=round(a, 2), text=b) for a, b in zip(starts, lines)]), open(f"{out}/choir.json", "w"))


if __name__ == "__main__":
    main()
