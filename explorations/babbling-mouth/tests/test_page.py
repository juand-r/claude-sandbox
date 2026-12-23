"""The page contains JavaScript ports of the Python code. Check that both give the same answers.
Run: python tests/test_page.py [number of sentences]"""
import glob, json, os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [ROOT + "/" + d for d in ("speak", "learn", "engine", "listener", "page")]
import text as tx
from letters import Guess

TRICKY = ["Mr. Smith paid $1,250.50 on the 3rd of May, 1999; 1905, 2,000,000 & 3.14!", "It's five o'clock -- \u201creally?\u201d she said\u2026 'tis true.", "The 21st, 22nd, 100th and 1000th. 50% of $1 = 50 cents?",
          "Zyxgorb's flibbertigibbets (quite) blorfed; the owl's eyes, the ox's yoke.", "123456789012345 1100 2005 007", "Dr. Who vs. St. Nick etc. ... okay", "beauteous kubernetes sandcastle's moonbeam", ""]


def node(js, data):
    """Run the page's own files followed by js, with data as D; js prints JSON."""
    src = "const fs=require('fs');const D=JSON.parse(fs.readFileSync(0,'utf8'));\n" + "\n".join(open(f"{ROOT}/page/{f}").read() for f in ("engine.js", "text.js", "speech.js"))
    src += f"\nconst json=p=>JSON.parse(fs.readFileSync('{ROOT}/'+p,'utf8')), dict=json('speak/lexicon.json'), lex=new Lexicon({{get:w=>Object.hasOwn(dict,w)?dict[w]:undefined}},new Letters(json('speak/letters.json')));\n" + js
    with tempfile.NamedTemporaryFile("w", suffix=".js") as f:
        f.write(src); f.flush(); r = subprocess.run(["node", "--max-old-space-size=4000", f.name], input=json.dumps(data), capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[-2000:])
    return json.loads(r.stdout)


def test_text(n=1500):
    lines = [l.rstrip("\n").split("|")[1] for l in open("/home/user/work/data/LJSpeech-1.1/metadata.csv", encoding="utf8")][:n] + TRICKY
    lex = tx.Lexicon(guess=Guess()); want = [[w for w in tx.transcribe(s, lex) if w["phones"]] for s in lines]
    got = node("console.log(JSON.stringify(D.map(s=>transcribe(s,lex))))", lines)
    bad = [(s, a, b) for s, a, b in zip(lines, want, got) if json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True)]
    print("  %d sentences, %d words, %d differ" % (len(lines), sum(map(len, want)), len(bad)))
    for s, a, b in bad[:3]: print("   ", s, "\n    py", [(w["word"], w["phones"]) for w in a], "\n    js", [(w["word"], w["phones"]) for w in b])
    assert not bad


def test_movements(n=12):
    """Timing, pitch and every control value must agree between Python and the page."""
    import data, motor as m, say, prosody
    plans = sys.argv[1] if len(sys.argv) > 1 else sorted(glob.glob("/home/user/work/p_*/plans_*.json"))[-1]; rhythm = f"{ROOT}/speak/rhythm.json"
    if json.load(open(rhythm))["info"].get("placeholder"):                    # before the real network exists: random weights exercise the same code
        r = np.random.default_rng(0); L = [(128, prosody.NF, 5), (128, 128, 5), (128, 128, 5), (4, 128, 1)]; rhythm = "/tmp/random_rhythm.json"
        json.dump(dict(info=dict(mean_logdur=-2.4), layers=[dict(shape=a, w=(r.normal(size=np.prod(a)) * .3 / np.sqrt(a[1] * a[2])).tolist(), b=(r.normal(size=a[0]) * .05 - (2.4 if a[0] == 4 else 0) * (np.arange(a[0]) == 0)).tolist()) for a in L]), open(rhythm, "w"))
    texts = TRICKY[:6] + [l.rstrip("\n").split("|")[1] for l in open("/home/user/work/data/LJSpeech-1.1/metadata.csv", encoding="utf8")][100:100 + n]
    sp = say.Speaker(plans, rhythm); want = []
    for t in texts:
        ph, bo, f0, words, where = sp.score(t, 118.0, 1.1); want.append((ph, bo, m.controls(sp.pl, ph, bo, f0, 8.0)[0], where))
    p = sp.pl; pl = dict(T=p.T.tolist(), W=p.W.tolist(), D=p.D.tolist(), F=p.F.tolist(), C=p.C and {k: data.small(x) if k == "own" else x.tolist() for k, x in p.C.items()})           # packed as on the page
    got = node("""const rh=new Rhythm(D.rhythm);console.log(JSON.stringify(D.texts.map(t=>{const s=planSpeech(t,lex,rh,{pitch:118,speed:1.1});const c=controlsFor(D.pl,s,8);return {phones:s.phones,bounds:s.bounds,where:s.where,c:Array.from(c).map(x=>Math.round(x*1e6)/1e6)};})));""", dict(texts=texts, pl=pl, rhythm=data.small_rhythm(rhythm)))
    worst = 0
    for t, (ph, bo, c, where), g in zip(texts, want, got):
        assert list(ph) == g["phones"] and list(where) == g["where"], t
        assert np.abs(bo - g["bounds"]).max() < 1e-4, (t, np.abs(bo - g["bounds"]).max())
        q = np.array(g["c"]).reshape(c.shape); e = np.abs(q - c).max(0) / np.maximum(1, np.abs(c).max(0)); worst = max(worst, e.max())
    print("  %d texts, largest relative difference of any control value %.1e" % (len(texts), worst)); assert worst < 2e-3


if __name__ == "__main__":
    bad = 0
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            print(n)
            try: f(); print("  pass")
            except AssertionError: bad += 1; print("  FAIL")
    sys.exit(bad)
