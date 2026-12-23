"""Average spectrum of the simulated voice beside that of low-voiced human readers (LibriSpeech dev-clean), in third-octave bands.
usage: spectrum.py DIR_OF_WAVS [DIR ...]     prints decibels relative to the whole, the spread between readers, and the differences"""
import glob, io, sys
import numpy as np, soundfile as sf, pyarrow.parquet as pq
from scipy.signal import resample_poly, welch

EDGES = 100 * 2 ** (np.arange(0, 19) / 3); MID = np.sqrt(EDGES[1:] * EDGES[:-1])


def bands(x, fs):
    if fs != 16000: x = resample_poly(x, 2, 3)
    f, p = welch(x, 16000, nperseg=1024); b = np.array([p[(f >= a) & (f < c)].mean() * (c - a) for a, c in zip(EDGES[:-1], EDGES[1:])]); return 10 * np.log10(b / b.sum())


def pitch(x):
    """Median pitch of the louder frames, by autocorrelation"""
    k = x[:len(x) // 640 * 640].reshape(-1, 640); e = (k ** 2).sum(1); out = []
    for i in np.argsort(-e)[:len(e) // 3]:
        w = x[i * 640:i * 640 + 1280]; r = np.correlate(w, w, "full")[len(w) - 1:]; j = 45 + r[45:230].argmax(); out.append(16000 / j)
    return np.median(out)


t = pq.read_table("/home/user/work/data/libri/dev-clean-0000.parquet", columns=["audio", "speaker_id"]); who = np.array(t["speaker_id"].to_pylist()); H = []
for s in np.unique(who):
    x = np.concatenate([sf.read(io.BytesIO(t["audio"][int(i)].as_py()["bytes"]))[0] for i in np.where(who == s)[0][:4]])[:16000 * 40]; f = pitch(x)
    if f < 150: H.append(bands(x, 16000))
H = np.array(H); print(len(H), "readers with a median pitch below 150 Hz"); print("band Hz   ", " ".join(f"{m:5.0f}" for m in MID)); print("readers   ", " ".join(f"{x:5.1f}" for x in H.mean(0))); print("spread    ", " ".join(f"{x:5.1f}" for x in H.std(0)))
for d in sys.argv[1:]:
    b = np.mean([bands(*sf.read(f)) for f in sorted(glob.glob(d + "/*.wav"))[:40]], 0); print(f"{d[-10:]:10}", " ".join(f"{x:5.1f}" for x in b)); print("difference", " ".join(f"{x:5.1f}" for x in b - H.mean(0)))
