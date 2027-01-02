"""Collect everything the page needs into page/data and page/voice.wasm.js. usage: data.py SETTINGS.json
SETTINGS lists the learning stages (plans files, and where to find each in evaluate/results/curve.jsonl), bodies, sentences and texts."""
import base64, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, ROOT + "/learn")


import numpy as np
import motor


def small(x):
    """The bending table in units of 1/8000, two bytes a number, as text (page/speech.js, stringPlans, reads it back)"""
    assert np.abs(x).max() < 4; return base64.b64encode(np.round(np.asarray(x, float) * 8000).astype("<i2").tobytes()).decode()


def small_rhythm(path):
    """The rhythm network with two bytes a weight, as text (page/speech.js, Rhythm, reads it back)"""
    d = json.load(open(path)); L = []
    for l in d["layers"]: w = np.array(l["w"]); k = np.abs(w).max() / 32767; L.append(dict(shape=l["shape"], unit=float(k), w=base64.b64encode(np.round(w / k).astype("<i2").tobytes()).decode(), b=l["b"]))
    return dict(info=d["info"], layers=L)


def words(out):
    """The dictionary, one character per phoneme: 2 MB instead of 3.8."""
    D = json.load(open(f"{ROOT}/speak/lexicon.json")); sym = sorted({p for v in D.values() for p in v.split()}); code = {s: chr(33 + i) for i, s in enumerate(sym)}; assert len(sym) < 94
    txt = " ".join(sym) + "\n" + "\n".join(w + " " + "".join(code[p] for p in v.split()) for w, v in sorted(D.items())); open(out, "w").write(txt); return len(txt)


def quiz(n=150):
    """Hidden sentences for the listening test on the page: Harvard sentences that are not in the exam and have only plain words"""
    import random, re
    sys.path.insert(0, ROOT + "/evaluate"); import final
    used = set(final.recorded().values()); L = [t for k, l in enumerate(final.harvard()) if k not in used for t in l if re.fullmatch(r"[A-Za-z ]+\.", t)]; random.Random(1).shuffle(L); return L[:n]


def packed(pl):
    """Motor plans as the page expects them: always 82 rows"""
    return {k: [[round(float(x), 4) for x in np.ravel(row)] if k != "T" else [[round(float(x), 4) for x in half] for half in row] for row in getattr(pl, k)] for k in "TWD"} | {"F": [round(float(x), 5) for x in pl.F]} | ({} if pl.C is None else {"C": {k: np.round(np.asarray(x, float), 3).tolist() if k != "own" else small(x) for k, x in pl.C.items()}}); s["plans"] = key


def keep(plans, path):
    key = os.path.basename(os.path.dirname(path)) + "/" + os.path.basename(path)[:-5]; plans[key] = packed(motor.Plans.load(os.path.join(ROOT, path))); return key


def exam(T):
    """The results of the final exam (evaluate/final.py) for the page: what Whisper medium made of every voice, and the first ten sentences in which it got something wrong"""
    import re
    E = json.load(open(f"{ROOT}/evaluate/results/exam.json")); R = E["results"]; names = [("mouth", "This mouth"), ("mouth_8k", "This mouth, telephone quality"), ("human_8k", "People, telephone quality"), ("espeak", "eSpeak, a classic synthesiser"), ("espeak_8k", "eSpeak, telephone quality")]
    T["understood"] = [dict(name=n, value=(x := round(100 * (1 - R[k + "_medium.en"]["wer"]))), label=f"{x}%", **({"me": True} if k == "mouth" else {})) for k, n in names]
    rows = [[c.strip() for c in l.strip().strip("|").split("|")] for l in open(f"{ROOT}/evaluate/results/exam_answers.md") if re.match(r"\| \d", l)]; assert len(rows) == E["sentences"]; wrong = [r for r in rows if int(r[0])]; T["heard"] = [[said, heard] for _, said, heard in wrong[:10]]
    T["heardlead"] = f"{len(rows) - len(wrong)} of the {len(rows)} sentences were written down without an error. These are the first ten of the others:"


def main():
    S = json.load(open(sys.argv[1])); os.makedirs(f"{HERE}/data", exist_ok=True); plans = {}
    curve = {r["plans"]: r for r in map(json.loads, open(f"{ROOT}/evaluate/results/curve.jsonl"))}
    for s in S["stages"]:
        if "plans" not in s: continue
        s["understood"] = max(0, round(100 * (1 - curve[s["curve"]]["wer"])))                       # words of 100 that the development judge got right
        s["plans"] = keep(plans, s["plans"])
    for b in S["bodies"]:                                                                           # what this throat learned by practising on its own
        if "plans" in b: b["plans"] = keep(plans, b["plans"])
    if os.path.exists(f"{ROOT}/evaluate/results/exam.json"): exam(S["texts"])
    if os.path.exists(f"{HERE}/data/choir.json"): S["choir"] = json.load(open(f"{HERE}/data/choir.json"))             # written by sing/choir.py, copied here with its sound and tracks
    S["plans"] = plans; S["quiz"] = quiz(); S["wordsBytes"] = words(f"{HERE}/data/words.txt"); json.dump(S, open(f"{HERE}/data/voice.json", "w"), separators=(",", ":"))
    json.dump(small_rhythm(f"{ROOT}/speak/rhythm.json"), open(f"{HERE}/data/rhythm.json", "w"), separators=(",", ":")); open(f"{HERE}/data/letters.json", "w").write(open(f"{ROOT}/speak/letters.json").read())
    open(f"{HERE}/voice.wasm.js", "w").write("// engine/voice.cpp compiled by engine/build.sh wasm, as text\nconst VOICE_WASM='" + base64.b64encode(open(f"{ROOT}/engine/voice.wasm", "rb").read()).decode() + "';\n")
    print({f: os.path.getsize(f"{HERE}/data/{f}") // 1024 for f in os.listdir(f"{HERE}/data")}, "KB")


if __name__ == "__main__":
    main()
