"""Figures of the report, each drawn from saved results.

usage: figures.py discovery BABBLE.npz ...        when random movement first hit each sound
       figures.py learning                        word error rate against practice, from evaluate/results/dev.jsonl
       figures.py stages PLANS.json=label ... "Sentence"      spectrograms of one sentence at several stages
       figures.py exam                            the final exam, from evaluate/results/exam.json
       figures.py vowels                          the vowels it found among those of 33 men, from evaluate/results/vowels.json (and vowels_first.json)
All go to report/fig/ as PDF (for the report) and PNG (to look at)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + "/../learn", HERE + "/../engine", HERE + "/../listener", HERE + "/../speak"]
FINAL = json.load(open(HERE + "/../page/settings.json"))["stages"][-1]["curve"]                # the plans of the last stage
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, subprocess
from matplotlib import font_manager

for face in ("regular", "bold"): font_manager.fontManager.addfont(subprocess.run(["kpsewhich", f"lmsans10-{face}.otf"], capture_output=True, text=True, check=True).stdout.strip())      # the report's own typeface
INK, SOFT, GRID, BLUE, ORANGE, AQUA = "#191919", "#666666", "#e4e4e4", "#257de0", "#f47230", "#00b894"
plt.rcParams.update({"font.family": "Latin Modern Sans", "font.size": 8.5, "axes.edgecolor": SOFT, "axes.labelcolor": INK, "text.color": INK, "xtick.color": SOFT, "ytick.color": SOFT, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.linewidth": .6, "xtick.major.width": .6, "ytick.major.width": .6, "pdf.fonttype": 42, "axes.titlesize": 9, "axes.titleweight": "bold", "axes.titlelocation": "left"})
WORD = dict(AA="father", AE="cat", AH="cup", AX="about", AO="law", AW="cow", AY="eye", EH="bed", ER="bird", EY="day", IH="sit", IY="see", OW="go", OY="boy", UH="book", UW="too",
            P="pea", B="bee", T="tea", D="day", K="key", G="go", CH="cheese", JH="joy", F="fee", V="van", TH="thin", DH="this", S="see", Z="zoo", SH="she", ZH="vision", HH="he", M="me", N="no", NG="sing", L="lee", R="ray", W="we", Y="yes")


def save(f, name):
    os.makedirs(f"{HERE}/fig", exist_ok=True); f.savefig(f"{HERE}/fig/{name}.pdf", bbox_inches="tight"); f.savefig(f"{HERE}/fig/{name}.png", bbox_inches="tight", dpi=200); print(f"report/fig/{name}.pdf")


def first_hits(path, level=.5):
    """-> {phoneme: seconds of babble before the listener was at least half sure, or None}, total seconds"""
    import motor as m
    d = np.load(path); h = d["hist"]; out = {}
    for p in range(1, m.P): k = np.where(h[:, p] >= level)[0]; out[m.PHONES[p]] = float(h[k[0], 0]) if len(k) else None
    return out, float(d["sec"])


def discovery(*paths):
    """Each babbler worked alone, so each has its own clock. Small dots: the babblers; large dot: the median of them."""
    import motor as m
    H, total = zip(*(first_hits(p) for p in paths)); total = min(total); never = total * 2.4; f, ax = plt.subplots(1, 2, figsize=(6.3, 4.3), sharex=True); med = {p: float(np.median([h[p] or np.inf for h in H])) for p in m.PHONES[1:]}
    for a, names, title in ((ax[0], [p for p in m.PHONES[1:] if p in m.VOWELS], "Vowels"), (ax[1], [p for p in m.PHONES[1:] if p not in m.VOWELS], "Consonants")):
        o = sorted(names, key=lambda p: (med[p], np.mean([h[p] or never for h in H]))); y = np.arange(len(o))[::-1]; a.set_title(title)
        for q, p in zip(y, o):
            t = [h[p] or never for h in H]; e = med[p] if med[p] < total else never; a.plot([1, e], [q, q], color=GRID, lw=.8, zorder=1); a.plot(t, [q] * len(t), "o", ms=2.6, color=BLUE, alpha=.45, mew=0, zorder=2); a.plot(e, q, "o", ms=5.5, color=BLUE if e < total else "white", mec="white" if e < total else SOFT, mew=.8, zorder=3)
        a.set_yticks(y); a.set_yticklabels([f"{p.lower()}  ({WORD[p]})" for p in o], color=INK); a.tick_params(axis="y", length=0); a.set_ylim(-.7, len(o) - .3); a.set_xscale("log"); a.spines["left"].set_visible(False)
        ticks = [x for x in (30, 300, 3600, 36000) if x < total]; a.set_xticks(ticks + [never]); a.set_xticklabels([{30: "30 s", 300: "5 min", 3600: "1 h", 36000: "10 h"}[x] for x in ticks] + ["not\nfound"]); a.minorticks_off(); a.set_xlim(15, never * 1.3); a.set_xlabel("babble before the sound was first heard")
    f.tight_layout(w_pad=2); save(f, "discovery"); order = sorted(med, key=med.get); print("babblers", len(H), "each %.1f h;" % (total / 3600), "median seconds:", " ".join(f"{p}:{med[p]:.0f}" for p in order))


def spectrogram(ax, y, fs, top=7000):
    from scipy.signal import spectrogram as sg
    f, t, S = sg(np.append(y[0], np.diff(y)), fs, "hann", int(.008 * fs), int(.006 * fs), 1024); k = f <= top; D = 10 * np.log10(S[k] + 1e-14); hi = np.percentile(D, 99.7); ax.imshow(D, origin="lower", aspect="auto", extent=[0, len(y) / fs, 0, top / 1000], cmap="Greys", vmin=hi - 48, vmax=hi, interpolation="bilinear")


def stages(*args):
    """One sentence as it sounded at several stages; the words are written above the last one"""
    import say
    from motor import v
    text = args[-1]; rows = [a.split("=") for a in args[:-1]]; f, ax = plt.subplots(len(rows), 1, figsize=(6.3, 1.15 * len(rows) + .5), sharex=True)
    for a, (plans, label) in zip(np.atleast_1d(ax), rows):
        sp = say.Speaker(plans); y = v.synth(sp.controls(text)); spectrogram(a, y, v.FS); a.set_title(label); a.set_yticks([0, 2, 4, 6]); a.set_ylabel("kHz"); a.spines["bottom"].set_visible(False); a.tick_params(axis="x", length=0)
    ph, bo, _, words, where = sp.score(text)
    for i, w in enumerate(words):
        k = np.where(where == i)[0]; a.text((bo[k[0]] + bo[k[-1] + 1]) / 2, -.35, w["word"], ha="center", va="top", fontsize=8)
        for x in {bo[k[0]], bo[k[-1] + 1]}: a.plot([x, x], [-.3, 0], color=SOFT, lw=.6, clip_on=False)
    a.set_xticks([]); f.tight_layout(h_pad=.6); save(f, "stages")


def learning():
    """Every development score, in the order of practice: practice aloud, then the rounds with the inner model; human recordings of the same sentences as a band"""
    R = HERE + "/../evaluate/results/"; rows = [json.loads(l) for l in open(R + "curve.jsonl")]; human = json.load(open(R + "curve_human.json")); f, ax = plt.subplots(figsize=(6.3, 3.0)); top = max(r["hours"] for r in rows) * 1.06
    ax.axhspan(100 * human["low"], 100 * human["high"], color="#8a8a8a", alpha=.22, lw=0); ax.annotate("recordings of people", (top * .03, 100 * human["high"]), xytext=(0, 3), textcoords="offset points", fontsize=8, color=SOFT)
    for k, (test, col) in enumerate(((lambda r: r["stage"] != "imagined sentences", BLUE), (lambda r: r["stage"] == "imagined sentences", ORANGE))):
        own = [r for r in rows if test(r)]; own = own if k == 0 else [max((r for r in rows if r["stage"] != "imagined sentences"), key=lambda r: r["hours"])] + own; own.sort(key=lambda r: r["hours"]); x = np.array([r["hours"] for r in own]); y, lo, hi = (100 * np.array([r[q] for r in own]) for q in ("wer", "low", "high"))
        ax.fill_between(x, lo, hi, color=col, alpha=.15, lw=0); ax.plot(x, y, "-", color=col, lw=1.6, zorder=3); ax.plot(x[k:], y[k:], "o", color=col, ms=4.5, mec="white", mew=.8, zorder=4)
    for name, text, shift in (("p_main/plans_00.json", "the best accidents of babbling", (8, -2)), ("p_talk/plans_04.json", "after syllables", (8, 2)), ("p_long/plans_16.json", "after sentences, by trial and error", (-96, 24)), (FINAL, "after practice with\nthe inner model", (-74, 16))):
        r = next(q for q in rows if q["plans"] == name); ax.annotate(text, (r["hours"], 100 * r["wer"]), xytext=shift, textcoords="offset points", fontsize=8, color=INK)
    ax.set_ylim(0, 112); ax.set_xlim(0, top); ax.yaxis.grid(True, color=GRID, lw=.6); ax.set_axisbelow(True); ax.set_xlabel("hours of its own voice in practice, all variations counted; the babbling before it is not counted"); ax.set_title("Words that a recogniser outside the training gets wrong (%)"); f.tight_layout(); save(f, "learning")


def exam(path=HERE + "/../evaluate/results/exam.json", name="exam"):
    """Word error rate of every voice under both judges, with 95% intervals"""
    R = json.load(open(path))["results"]; V = [("mouth", "This mouth"), ("mouth_8k", "This mouth, telephone quality"), ("espeak", "eSpeak, a formant synthesiser"), ("espeak_8k", "eSpeak, telephone quality"), ("human_8k", "Human recordings, telephone quality")]
    J = [("whisper-medium.en", BLUE, "Whisper medium", -.14), ("whisper-small.en", ORANGE, "Whisper small", .14)]; f, ax = plt.subplots(figsize=(6.3, 2.5)); top = 0
    for i, (v, label) in enumerate(V):
        for judge, col, _, dy in J:
            r = next((x for x in R.values() if x["system"] == v and x["judge"] == judge), None)
            if r is None: continue
            y = len(V) - 1 - i - dy; ax.plot([100 * r["low"], 100 * r["high"]], [y, y], color=col, lw=1.6, solid_capstyle="round", zorder=2); ax.plot(100 * r["wer"], y, "o", ms=5.5, color=col, mec="white", mew=.8, zorder=3); ax.annotate(f"{100 * r['wer']:.1f}", (100 * r["high"], y), xytext=(5, -2.6), textcoords="offset points", fontsize=7.5, color=INK); top = max(top, 100 * r["high"])
    ax.set_yticks(range(len(V))); ax.set_yticklabels([l for _, l in V][::-1], color=INK); ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False); ax.xaxis.grid(True, color=GRID, lw=.6); ax.set_axisbelow(True); ax.set_xlim(0, top * 1.12); ax.set_ylim(-.5, len(V) - .5); ax.set_xlabel("words wrong (%)")
    f.legend(handles=[plt.Line2D([], [], color=c, marker="o", ms=5, lw=1.6, label=l) for _, c, l, _ in J], loc="upper right", ncol=2, frameon=False, fontsize=8, bbox_to_anchor=(.98, 1.06)); f.tight_layout(); save(f, name)


def vowels():
    """First two resonances, both axes reversed as phoneticians draw them, so that the picture resembles a mouth that looks to the left"""
    import postures
    M = postures.men(); R = HERE + "/../evaluate/results/"; now = json.load(open(R + "vowels.json"))["vowels"]; first = json.load(open(R + "vowels_first.json"))["vowels"] if os.path.exists(R + "vowels_first.json") else {}
    f, ax = plt.subplots(figsize=(6.3, 4.3)); word = dict(IY="heed", IH="hid", EH="head", AE="had", AH="hud", AA="hod", AO="hawed", UH="hood", UW="who'd", ER="heard"); th = np.linspace(0, 2 * np.pi, 100)
    for k, X in M.items():
        L = np.log(X[:, :2]); mu = L.mean(0); w, V = np.linalg.eigh(np.cov(L.T)); e = np.exp(mu + (np.c_[np.cos(th), np.sin(th)] * np.sqrt(w * 5.99)) @ V.T); ax.fill(e[:, 1], e[:, 0], color="#8a8a8a", alpha=.13, lw=0, zorder=1); ax.plot(X[:, 1], X[:, 0], "o", ms=1.7, color="#9a9a9a", alpha=.55, mew=0, zorder=2)
    for k, o in now.items():
        x, y = o["F"][1], o["F"][0]
        if k in first and all(first[k]["F"][:2]): a, b = first[k]["F"][1], first[k]["F"][0]; ax.annotate("", (x, y), (a, b), arrowprops=dict(arrowstyle="-", color=BLUE, lw=.9, alpha=.6), zorder=3); ax.plot(a, b, "o", ms=4, color="white", mec=BLUE, mew=1, zorder=3)
        ax.plot(x, y, "o", ms=7, color=BLUE, mec="white", mew=1, zorder=4); ax.annotate(word[k], (x, y), xytext=(6, 4), textcoords="offset points", fontsize=8.5, color=INK, weight="bold", zorder=5)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(3000, 600); ax.set_ylim(950, 200); ax.set_xticks([700, 1000, 1500, 2000, 2500]); ax.set_xticklabels(["700", "1000", "1500", "2000", "2500"]); ax.set_yticks([250, 350, 500, 700, 900]); ax.set_yticklabels(["250", "350", "500", "700", "900"]); ax.minorticks_off(); ax.set_xlabel("second resonance (Hz)"); ax.set_ylabel("first resonance (Hz)")
    ax.legend(handles=[plt.Line2D([], [], color="#9a9a9a", marker="o", ms=3, lw=0, label="33 men, 1952 (area: 95% of a vowel)")] + ([plt.Line2D([], [], color="white", marker="o", ms=4.5, mec=BLUE, lw=0, label="this mouth, best accident of babbling")] if first else []) + [plt.Line2D([], [], color=BLUE, marker="o", ms=6.5, mec="white", lw=0, label="this mouth" + (", after practice" if first else ""))], loc="lower left", frameon=False, fontsize=8); f.tight_layout(); save(f, "vowels")


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
