"""The exam: 190 Harvard sentences that were never practised, judged by Whisper, which was never used before.

usage: final.py say PLANS.json OUT_DIR             speak all sentences (this voice, eSpeak, human recordings cut into sentences)
       final.py judge OUT_DIR SYSTEM MODEL [threads]   e.g. judge OUT mouth medium.en
       final.py report OUT_DIR"""
import glob, html, json, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + "/../speak", HERE + "/../learn", HERE + "/../engine", HERE + "/../listener"]
import numpy as np
DATA = "/home/user/work/data"; SYSTEMS = ["mouth", "mouth_8k", "espeak", "espeak_8k", "human_8k"]


def harvard():
    s = open(f"{DATA}/harvard/harvard.html", errors="replace").read(); L = re.findall(r"<li>\s*(.*?)\s*(?=<li>|</ol>|</li>)", s, re.S | re.I)
    L = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip() for x in L]; assert len(L) == 720; return [L[i:i + 10] for i in range(0, 720, 10)]


def recorded():
    """{file: list number from 0}, the first recording of each list"""
    out = {}
    for f, k in sorted(json.load(open(f"{DATA}/osr/lists.json")).items()):
        if k not in out.values(): out[f] = k
    return out


def norm(s):
    """Lower case, no punctuation, numbers as words: the same treatment for the reference and for what was heard."""
    import text as tx
    s = tx.expand(s.replace("-", " ")); return re.sub(r"\s+", " ", re.sub(r"[^a-z' ]", " ", s)).replace(" '", " ").strip()


def telephone(x, fs):
    """Reduce to 8 kHz sampling and back to 16 kHz."""
    from scipy.signal import resample_poly
    g = np.gcd(int(fs), 8000); return resample_poly(resample_poly(x, 8000 // g, int(fs) // g), 2, 1)


def full(x, fs):
    from scipy.signal import resample_poly
    g = np.gcd(int(fs), 16000); return resample_poly(x, 16000 // g, int(fs) // g)


def cut(f):
    """The ten sentences of one human recording, at 8 kHz."""
    import soundfile as sf
    x, fs = sf.read(f"{DATA}/osr/{f}"); assert fs == 8000; e = json.load(open(f"{DATA}/osr/cuts.json"))[f]; return [x[int(a * fs):int(b * fs)] for a, b in zip(e[:-1], e[1:])]


def say_all(plans, out):
    import soundfile as sf
    from say import Speaker
    from devscore import speak_controls
    H = harvard(); lists = recorded(); items = [(f, k, i, H[k][i]) for f, k in lists.items() for i in range(10)]; assert len(items) == 190
    [os.makedirs(f"{out}/{s}", exist_ok=True) for s in SYSTEMS]; sp = Speaker(plans); ys = speak_controls([sp.controls(t) for *_, t in items]); level = lambda y: y / (np.abs(y).max() + 1e-9) * .7
    save = lambda s, n, y: sf.write(f"{out}/{s}/{n}.wav", level(y), 16000); ref = {}; cuts = {f: cut(f) for f in lists}
    for (f, k, i, t), y in zip(items, ys):
        n = f"{k + 1:02d}_{i}"; ref[n] = t; save("mouth", n, full(y, 24000)); save("mouth_8k", n, telephone(y, 24000))
        subprocess.run(["espeak-ng", "-v", "en-us", "-s", "160", "-w", "/tmp/es.wav", t], check=True); e, fs = sf.read("/tmp/es.wav"); save("espeak", n, full(e, fs)); save("espeak_8k", n, telephone(e, fs)); save("human_8k", n, full(cuts[f][i], 8000))
    json.dump(ref, open(f"{out}/reference.json", "w"), indent=1); print(len(ref), "sentences")


def judge(out, system, model, threads=4):
    import soundfile as sf, torch, transformers; transformers.logging.set_verbosity_error(); torch.set_num_threads(int(threads))
    from transformers import WhisperForConditionalGeneration, WhisperProcessor
    name = f"openai/whisper-{model}"; P = WhisperProcessor.from_pretrained(name); N = WhisperForConditionalGeneration.from_pretrained(name).eval(); files = sorted(glob.glob(f"{out}/{system}/*.wav")); heard = {}
    for b in range(0, len(files), 8):
        x = P([sf.read(f, dtype="float32")[0] for f in files[b:b + 8]], sampling_rate=16000, return_tensors="pt").input_features
        with torch.no_grad(), torch.autocast("cpu", dtype=torch.bfloat16): g = N.generate(x, num_beams=1, do_sample=False, max_new_tokens=60)
        for f, s in zip(files[b:b + 8], P.batch_decode(g, skip_special_tokens=True)): heard[os.path.basename(f)[:-4]] = s.strip()
        print(system, model, len(heard), flush=True)
    json.dump(heard, open(f"{out}/heard_{system}_{model}.json", "w"), indent=1)


def report(out):
    """Word error rates with 95% intervals (sentences drawn again 2000 times) -> printed, and written to evaluate/results/exam.json with every answer"""
    import jiwer
    ref = json.load(open(f"{out}/reference.json")); r = np.random.default_rng(0); K = sorted(ref); res = {}
    for f in sorted(glob.glob(f"{out}/heard_*.json")):
        name = os.path.basename(f)[6:-5]; model = name.rsplit("_", 1)[1]; h = json.load(open(f)); E = np.array([(lambda o: (o.substitutions + o.deletions + o.insertions, o.substitutions + o.deletions + o.hits))(jiwer.process_words(norm(ref[k]), norm(h[k]))) for k in K]); w = E[:, 0].sum() / E[:, 1].sum()
        B = [(lambda q: E[q, 0].sum() / E[q, 1].sum())(r.integers(0, len(K), len(K))) for _ in range(2000)]; lo, hi = np.percentile(B, [2.5, 97.5]); right = float(np.mean(E[:, 0] == 0))
        res[name] = dict(system=name.rsplit("_", 1)[0], judge=f"whisper-{model}", wer=float(w), low=float(lo), high=float(hi), all_right=right, errors=E[:, 0].tolist(), words=E[:, 1].tolist()); print(f"{name:28s} word error rate {100 * w:5.1f}%  (95% interval {100 * lo:.1f} to {100 * hi:.1f}), sentences fully right {100 * right:.0f}%")
    os.makedirs(HERE + "/results", exist_ok=True); json.dump(dict(sentences=len(K), results=res), open(HERE + "/results/exam.json", "w"), indent=1)
    if "mouth_medium.en" in res:                                       # every sentence with what was heard, for reading
        h = json.load(open(f"{out}/heard_mouth_medium.en.json")); e = res["mouth_medium.en"]["errors"]; open(HERE + "/results/exam_answers.md", "w").write("Every sentence of the exam, and what Whisper medium.en wrote down.\n\n| wrong words | sentence | heard |\n|---|---|---|\n" + "".join(f"| {e[i]} | {ref[k]} | {h[k]} |\n" for i, k in enumerate(K)))


if __name__ == "__main__":
    dict(say=say_all, judge=judge, report=report)[sys.argv[1]](*sys.argv[2:])
