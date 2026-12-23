"""Checks of the physics against known answers. Run: python tests/test_engine.py (about a minute)"""
import os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE + "/../engine", HERE + "/../learn", HERE + "/../listener"]
import voice as v


def pitch_of(y, lo=60, hi=450):
    """Pitch by autocorrelation with parabolic refinement -> (Hz, how periodic)."""
    if not np.any(y): return np.nan, 0.0
    y = y - y.mean(); n = len(y); r = np.fft.irfft(np.abs(np.fft.rfft(y, 2 * n)) ** 2)[:n]; a, b = v.FS // hi, v.FS // lo
    k = a + int(np.argmax(r[a:b])); d = 0.5 * (r[k - 1] - r[k + 1]) / (r[k - 1] - 2 * r[k] + r[k + 1])
    return v.FS / (k + d), r[k] / r[0]


def test_uniform_tube():
    """A hard tube closed at one end resonates at c/4L, 3c/4L, ... with the length corrected for the open end."""
    L, area = 17.5, 3.0; dx = np.full(v.NV, L / v.NV); f = v.formants(np.full(v.NV, area), dx, walls=False, k=4)
    a = np.sqrt(area / np.pi); want = 35200 / (4 * (L + 8 / (3 * np.pi) * a)) * np.array([1, 3, 5, 7])
    print("  resonances", np.round(f), "theory", np.round(want)); assert np.all(np.abs(f / want - 1) < 0.02)


def test_two_tubes():
    """Two coupled tubes, 'aa'-like (thin back, wide front): resonances satisfy the exact condition of the pair of tubes."""
    A = np.r_[np.full(20, 1.0), np.full(20, 7.0)]; dx = np.full(40, 17.5 / 40); got = v.formants(A, dx, walls=False, k=4)
    c, l1, l2 = 35200, 8.75, 8.75 + 8 / (3 * np.pi) * np.sqrt(7 / np.pi); f = np.arange(100, 4500, 0.5); k = 2 * np.pi * f / c
    g = np.cos(k * l1) * np.cos(k * l2) * 7.0 - np.sin(k * l1) * np.sin(k * l2) * 1.0
    # flow is zero at the closed end, pressure zero at the open end: tan(k l1) tan(k l2) = A2 / A1
    root = f[:-1][np.sign(g[:-1]) != np.sign(g[1:])][:4]
    print("  resonances", np.round(got), "theory", np.round(root)); assert np.all(np.abs(got / root - 1) < 0.03)


def test_pitch_follows_request():
    F0 = np.array([80, 100, 125, 160, 200, 250, 300, 350.]); c = np.concatenate([v.neutral(300, f0=f)[None] for f in F0]); y = v.synth(c)
    got = np.array([pitch_of(q[18000:])[0] for q in y]); print("  asked", F0, "got", np.round(got, 1)); assert np.all(np.abs(got / F0 - 1) < 0.01)


def test_folds_and_lips():
    """No voice with the folds pressed shut or pulled wide open; shut lips silence nearly everything."""
    c = np.concatenate([v.neutral(240, **k)[None] for k in (dict(), dict(GLO=0.), dict(GLO=1.), dict(LAP=0.), dict(LAP=0., VEL=.8), dict(PLU=0.))]); y = v.synth(c)[:, 14400:]
    db = 20 * np.log10(np.sqrt((y ** 2).mean(1)) + 1e-9); db -= db[0]; per = [pitch_of(q)[1] for q in y]
    print("  level re vowel, dB: pressed %.0f, open %.0f, lips shut %.0f, humming %.0f, no breath %.0f; periodicity vowel %.2f breath %.2f" % (*db[1:], per[0], per[2]))
    assert db[1] < -50 and db[2] < -10 and db[3] < -20 and -25 < db[4] < 3 and db[5] < -50 and per[0] > 0.85 and per[2] < 0.5


def test_survives_flailing():
    """Wild random movement of every control must never blow up."""
    r = np.random.default_rng(5); F = 400; C = []
    for i in range(96):
        k = r.integers(4, 25); x = r.uniform(0, 1, (F // k + 2, v.NCTL)); t = np.arange(F) / k; j = t.astype(int); f = (t - j)[:, None]; q = x[j] * (1 - f) + x[j + 1] * f
        q[:, v.IDX["F0"]] = 70 + 300 * q[:, v.IDX["F0"]]; q[:, v.IDX["PLU"]] *= 20; C.append(q)
    y = v.synth_many(np.array(C, np.float32)); top = np.abs(y).max(1); print("  loudest sample of 96 wild voices %.2f, median %.3f" % (top.max(), np.median(top))); assert np.isfinite(y).all() and top.max() < 3


def test_browser_build_is_the_same():
    """The WebAssembly build must produce the same samples as the native one."""
    r = np.random.default_rng(1); c = v.neutral(200); c[:, :11] += 0.3 * np.sin(np.arange(200)[:, None] / 9 + r.uniform(0, 6, 11)); c[:, 8] = 0; c = c.astype(np.float32); y = v.synth(c, seeds=[3])
    c.tofile("/tmp/ctl.f32")
    js = """const fs=require('fs');eval(fs.readFileSync('%s/../page/engine.js','utf8')+';globalThis.Voice=Voice');
const b=fs.readFileSync('/tmp/ctl.f32');const c=new Float32Array(b.buffer.slice(b.byteOffset,b.byteOffset+b.length));
const v=new Voice(new WebAssembly.Module(fs.readFileSync('%s/../engine/voice.wasm')));let o;for(const s of v.speak(c,3))o=s.out;fs.writeFileSync('/tmp/out.f32',Buffer.from(o.buffer));""" % (HERE, HERE)
    subprocess.run(["node", "-e", js], check=True); w = np.fromfile("/tmp/out.f32", np.float32); e = np.sqrt(((w - y) ** 2).mean() / (y ** 2).mean()); cc = np.corrcoef(w, y)[0, 1]
    print("  relative difference %.4f, correlation %.6f" % (e, cc)); assert cc > 0.99


if __name__ == "__main__":
    bad = 0
    for n, f in list(globals().items()):
        if n.startswith("test_") and (len(sys.argv) < 2 or sys.argv[1] in n):
            print(n)
            try: f(); print("  pass")
            except AssertionError: bad += 1; print("  FAIL")
    sys.exit(bad)
