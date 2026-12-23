"""Collect everything the page needs into page/data and page/voice.wasm.js. usage: data.py SETTINGS.json
SETTINGS lists the learning stages (plans files), bodies, sentences and texts."""
import base64, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)


def words(out):
    """The dictionary, one character per phoneme: 2 MB instead of 3.8."""
    D = json.load(open(f"{ROOT}/speak/lexicon.json")); sym = sorted({p for v in D.values() for p in v.split()}); code = {s: chr(33 + i) for i, s in enumerate(sym)}; assert len(sym) < 94
    txt = " ".join(sym) + "\n" + "\n".join(w + " " + "".join(code[p] for p in v.split()) for w, v in sorted(D.items())); open(out, "w").write(txt); return len(txt)


def main():
    S = json.load(open(sys.argv[1])); os.makedirs(f"{HERE}/data", exist_ok=True); plans = {}
    for s in S["stages"]:
        d = json.load(open(s["plans"])); key = os.path.basename(os.path.dirname(s["plans"])) + "/" + os.path.basename(s["plans"])[:-5]
        plans[key] = {k: d[k] for k in "TWD"}; s["plans"] = key
    S["plans"] = plans; S["wordsBytes"] = words(f"{HERE}/data/words.txt"); json.dump(S, open(f"{HERE}/data/voice.json", "w"), separators=(",", ":"))
    for f in ("rhythm.json", "letters.json"): open(f"{HERE}/data/{f}", "w").write(open(f"{ROOT}/speak/{f}").read())
    open(f"{HERE}/voice.wasm.js", "w").write("// engine/voice.cpp compiled by engine/build.sh wasm, as text\nconst VOICE_WASM='" + base64.b64encode(open(f"{ROOT}/engine/voice.wasm", "rb").read()).decode() + "';\n")
    print({f: os.path.getsize(f"{HERE}/data/{f}") // 1024 for f in os.listdir(f"{HERE}/data")}, "KB")


if __name__ == "__main__":
    main()
