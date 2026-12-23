"""Measures and draws sound files, because nobody can listen on this machine.

Usage: sound_report.py [--png sheet.png] [--fmax 16000] [--seconds 10] [--third] [--json out.json] file.wav ...

For every file: length, loudness (ITU-R BS.1770-4, gated), loudest 0.4 s, true peak (four times oversampled), DC offset, centre of the
spectrum, share of clicks.  --png draws waveform, spectrogram and third-octave spectrum, one row for each file.  --third prints the
third-octave bands.  The functions are also imported by other scripts.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

FS = 48000
BANDS = 1000 * 2.0 ** (np.arange(-16, 14) / 3)                     # third octaves, 25 Hz .. 20 kHz


def read(path):
    """-> [samples, channels] as float, at 48 kHz."""
    fs, x = wavfile.read(path)
    x = x[:, None] if x.ndim == 1 else x
    if x.dtype.kind == "i":
        x = x / float(np.iinfo(x.dtype).max + 1)
    x = x.astype(np.float64)
    if fs != FS:
        g = np.gcd(fs, FS)
        x = signal.resample_poly(x, FS // g, fs // g, axis=0)
    return x


def k_weight(x):
    """The two filters of BS.1770 (coefficients of the standard for 48 kHz)."""
    x = signal.lfilter([1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, 0.73248077421585], x, axis=0)
    return signal.lfilter([1, -2, 1], [1, -1.99004745483398, 0.99007225036621], x, axis=0)


def blocks(x, length=0.4, step=0.1):
    """Loudness of overlapping blocks in LUFS."""
    p = (k_weight(x) ** 2).sum(1)
    c = np.concatenate([[0], np.cumsum(p)])
    n, s = int(length * FS), int(step * FS)
    if len(p) < n:
        return np.array([-0.691 + 10 * np.log10(max(p.mean(), 1e-12))]) if len(p) else np.array([-120.0])
    i = np.arange(0, len(p) - n + 1, s)
    return -0.691 + 10 * np.log10(np.maximum((c[i + n] - c[i]) / n, 1e-12))


def lufs(x):
    """Integrated loudness with the two gates."""
    b = blocks(x)
    b = b[b > -70]
    if not len(b):
        return -120.0
    mean = lambda v: 10 * np.log10(np.mean(10 ** (v / 10)))
    return float(mean(b[b > mean(b) - 10]))


def true_peak(x):
    up = signal.resample_poly(x, 4, 1, axis=0) if len(x) else np.zeros((1, 1))
    return float(20 * np.log10(max(np.abs(up).max(), 1e-9)))


def clicks(x):
    """Times (s) where the signal jumps far more than its surroundings explain.

    The fourth difference turns a step into a spike while smooth sound stays small; it is compared with its own level in the
    20 ms before (so the start of a hit counts once, and noise does not count).
    """
    out = []
    for c in range(x.shape[1]):
        d = np.abs(np.diff(x[:, c], 4))
        if len(d) < 2000:
            continue
        n = int(0.02 * FS)
        level = np.sqrt(signal.lfilter(np.ones(n) / n, 1, d ** 2))
        before = np.concatenate([np.full(24, level[0]), level[:-24]])
        t = np.flatnonzero((d > 12 * before + 0.02))
        if len(t):
            t = t[np.concatenate([[True], np.diff(t) > n])]
            out += list(t / FS)
    return sorted(out)


def third_octaves(x):
    """Mean level in each band, dB relative to full scale."""
    m = x.mean(1)
    n = min(16384, len(m))
    f, p = signal.welch(m, FS, nperseg=n, noverlap=n // 2, scaling="density")
    df = f[1]
    out = []
    for c in BANDS:
        lo, hi = c * 2 ** (-1 / 6), c * 2 ** (1 / 6)
        w = np.clip((np.minimum(f + df / 2, hi) - np.maximum(f - df / 2, lo)) / df, 0, 1)
        out.append(10 * np.log10(max((p * w).sum() * df, 1e-14)))
    return np.array(out)


def centroid(x):
    f, p = signal.welch(x.mean(1), FS, nperseg=min(8192, len(x)))
    return float((f * p).sum() / max(p.sum(), 1e-20))


def measure(x):
    b = blocks(x)
    return {"seconds": round(len(x) / FS, 2), "lufs": round(lufs(x), 1), "loudest": round(float(b.max()), 1), "peak": round(true_peak(x), 1),
            "dc": round(float(np.abs(x.mean(0)).max()), 5), "centroid": round(centroid(x)), "clicks": len(clicks(x))}


def draw(rows, png, fmax=16000, seconds=None, fmin=50, floor=-90):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(len(rows), 3, figsize=(17, 2.5 * len(rows)), squeeze=False, gridspec_kw={"width_ratios": [1.1, 2.4, 0.8]})
    for (name, x), (a, b, c) in zip(rows, ax):
        if seconds:
            x = x[: int(seconds * FS)]
        t = np.arange(len(x)) / FS
        step = max(1, len(x) // 4000)
        n = len(x) // step
        seg = x[: n * step, 0].reshape(n, step)
        a.fill_between(t[: n * step : step], seg.min(1), seg.max(1), lw=0, color="#25506e")
        a.set_ylabel(name, fontsize=8)
        a.set_ylim(-1, 1) if np.abs(x).max() > 0.5 else None
        w = 2048 if len(x) > 8192 else 512
        f, ts, s = signal.spectrogram(x.mean(1), FS, nperseg=w, noverlap=w - max(64, len(x) // 1500 // 8 * 8 or 64), window="hann", mode="magnitude")
        s = 20 * np.log10(np.maximum(s * 2, 1e-7))
        b.pcolormesh(ts, np.maximum(f, 1), s, vmin=floor, vmax=floor + 75, cmap="magma", shading="auto", rasterized=True)
        b.set_yscale("log"); b.set_ylim(fmin, fmax)
        b.set_yticks([v for v in (50, 100, 200, 500, 1000, 2000, 5000, 10000, 16000) if fmin <= v <= fmax])
        b.get_yaxis().set_major_formatter(matplotlib.ticker.ScalarFormatter())
        c.semilogx(BANDS, third_octaves(x), color="#a33"); c.set_xlim(25, 20000); c.set_ylim(-100, -10); c.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(png, dpi=70); plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+"); ap.add_argument("--png"); ap.add_argument("--json"); ap.add_argument("--third", action="store_true")
    ap.add_argument("--fmax", type=float, default=16000); ap.add_argument("--fmin", type=float, default=50); ap.add_argument("--seconds", type=float); ap.add_argument("--floor", type=float, default=-90)
    a = ap.parse_args()
    rows, table = [(Path(f).stem, read(f)) for f in a.files], {}
    print(f"{'':34s} {'s':>6} {'LUFS':>6} {'max':>6} {'peak':>6} {'DC':>8} {'centre':>7} {'clicks':>6}")
    for name, x in rows:
        m = table[name] = measure(x)
        print(f"{name[:34]:34s} {m['seconds']:6.2f} {m['lufs']:6.1f} {m['loudest']:6.1f} {m['peak']:6.1f} {m['dc']:8.5f} {m['centroid']:7d} {m['clicks']:6d}")
        if a.third:
            print("   ", " ".join(f"{int(round(b))}:{v:.0f}" for b, v in zip(BANDS, third_octaves(x))))
    if a.png:
        draw(rows, a.png, a.fmax, a.seconds, a.fmin, a.floor)
    if a.json:
        Path(a.json).write_text(json.dumps(table, indent=1))
