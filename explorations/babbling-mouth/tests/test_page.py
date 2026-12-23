"""The page contains JavaScript ports of the Python code. Check that both give the same answers.
Run: python tests/test_page.py [number of sentences]"""
import json, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [ROOT + "/" + d for d in ("speak", "learn", "engine", "listener")]
import text as tx
from letters import Guess

TRICKY = ["Mr. Smith paid $1,250.50 on the 3rd of May, 1999; 1905, 2,000,000 & 3.14!", "It's five o'clock -- \u201creally?\u201d she said\u2026 'tis true.", "The 21st, 22nd, 100th and 1000th. 50% of $1 = 50 cents?",
          "Zyxgorb's flibbertigibbets (quite) blorfed; the owl's eyes, the ox's yoke.", "123456789012345 1100 2005 007", "Dr. Who vs. St. Nick etc. ... okay", "beauteous kubernetes sandcastle's moonbeam", ""]


def node(js, data):
    files = " + ".join(f"fs.readFileSync('{ROOT}/page/{f}','utf8')" for f in ("engine.js", "text.js"))
    r = subprocess.run(["node", "-e", f"const fs=require('fs');const D=JSON.parse(fs.readFileSync(0,'utf8'));(0,eval)({files});\n{js}"], input=json.dumps(data), capture_output=True, text=True)
    if r.returncode: raise RuntimeError(r.stderr[-2000:])
    return json.loads(r.stdout)


def test_text(n=1500):
    lines = [l.rstrip("\n").split("|")[1] for l in open("/home/user/work/data/LJSpeech-1.1/metadata.csv", encoding="utf8")][:n] + TRICKY
    lex = tx.Lexicon(guess=Guess()); want = [[w for w in tx.transcribe(s, lex) if w["phones"]] for s in lines]
    got = node(f"const mk=(0,eval)('(a,b)=>new Lexicon(a,new Letters(b))'),tr=(0,eval)('transcribe');const lex=mk(JSON.parse(fs.readFileSync('{ROOT}/speak/lexicon.json')),JSON.parse(fs.readFileSync('{ROOT}/speak/letters.json')));console.log(JSON.stringify(D.map(s=>tr(s,lex))))", lines)
    bad = [(s, a, b) for s, a, b in zip(lines, want, got) if json.dumps(a, sort_keys=True) != json.dumps(b, sort_keys=True)]
    print("  %d sentences, %d words, %d differ" % (len(lines), sum(map(len, want)), len(bad)))
    for s, a, b in bad[:3]: print("   ", s, "\n    py", [(w["word"], w["phones"]) for w in a], "\n    js", [(w["word"], w["phones"]) for w in b])
    assert not bad


if __name__ == "__main__":
    bad = 0
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            print(n)
            try: f(); print("  pass")
            except AssertionError: bad += 1; print("  FAIL")
    sys.exit(bad)
