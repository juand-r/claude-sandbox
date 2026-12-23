"""How natural does it sound? A guess by UTMOS22 (Saeki et al. 2022), a network trained to predict what listeners would answer on a scale from 1 (bad) to 5
(excellent). It was made for neural speech synthesis, so its numbers are a hint for choosing settings and are not evidence about people.

usage: natural.py wavs FILE.wav ...           one score per file
       natural.py plans PLANS.json N [timing= speed= pitch= range= level= anat=tremor:1.5,noise:0.8]     the first N development sentences spoken with these
                                                                                          plans; anat changes fields of the anatomy"""
import json, os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + "/../learn", HERE + "/../speak", HERE + "/../engine", HERE + "/../listener"]
import numpy as np
from scipy.signal import resample_poly
MODEL = "/home/user/work/models/utmos/utmos22_strong.onnx"
_s = None


def score(x, fs):
    """x: one recording -> predicted opinion, 1 to 5"""
    global _s
    if _s is None:
        import onnxruntime as ort
        q = ort.SessionOptions(); q.intra_op_num_threads = int(os.environ["OMP_NUM_THREADS"]); _s = ort.InferenceSession(MODEL, q, providers=["CPUExecutionProvider"])
    g = np.gcd(int(fs), 16000); x = resample_poly(np.asarray(x, np.float64), 16000 // g, int(fs) // g).astype(np.float32); return float(_s.run(None, {"wave": (x / (np.abs(x).max() + 1e-9) * .5)[None]})[0][0])


if __name__ == "__main__":
    import soundfile as sf
    if sys.argv[1] == "wavs":
        S = [score(*sf.read(f)) for f in sys.argv[2:]]; print(" ".join("%.2f" % s for s in S), "mean %.2f" % np.mean(S))
    else:
        import devscore as d, motor as m
        from motor import v
        o = dict(a.split("=") for a in sys.argv[4:]); body = v.adult().copy(**{k: float(x) for k, x in (q.split(":") for q in o["anat"].split(","))}) if "anat" in o else None; U = json.load(open("/home/user/work/devset.json"))[:int(sys.argv[3])]
        if o.get("timing") == "human": ys = d.speak(m.Plans.load(sys.argv[2]), U, body)
        else:
            from say import Speaker
            sp = Speaker(sys.argv[2]); ys = d.speak_controls([sp.controls(u["text"], **{k.replace("range", "range_"): float(x) for k, x in o.items() if k in ("speed", "pitch", "range", "level")}) for u in U], body)
        S = [score(y, v.FS) for y in ys]; print(" ".join("%.2f" % s for s in S), "mean %.2f" % np.mean(S), o)
