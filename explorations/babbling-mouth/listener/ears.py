"""What the listener hears: log-mel features, shared by human recordings and the simulated voice."""
import numpy as np
import torch

SR, HOP, WIN, NFFT, NMEL = 16000, 160, 400, 512, 80
PHONES = ["SIL", "AA", "AE", "AH", "AO", "AW", "AX", "AY", "B", "CH", "D", "DH", "EH", "ER", "EY", "F", "G", "HH",
          "IH", "IY", "JH", "K", "L", "M", "N", "NG", "OW", "OY", "P", "R", "S", "SH", "T", "TH", "UH", "UW", "V",
          "W", "Y", "Z", "ZH"]
PID = {p: i for i, p in enumerate(PHONES)}


def phone_id(label):
    """ARPAbet label with stress digit -> class. Unstressed AH is the reduced vowel AX. -1 = ignore."""
    s = label.strip().upper()
    if s in ("", "SIL", "SP"):
        return 0
    if s == "SPN":
        return -1
    if s == "AH0":
        return PID["AX"]
    return PID.get(s.rstrip("012"), -1)


def _mel_matrix(sr=SR, nfft=NFFT, nmel=NMEL, fmin=60.0, fmax=7600.0):
    mel = lambda f: 2595 * np.log10(1 + f / 700)
    inv = lambda m: 700 * (10 ** (m / 2595) - 1)
    pts = inv(np.linspace(mel(fmin), mel(fmax), nmel + 2))
    f = np.fft.rfftfreq(nfft, 1 / sr)
    M = np.maximum(0, np.minimum((f[None] - pts[:-2, None]) / (pts[1:-1] - pts[:-2])[:, None],
                                 (pts[2:, None] - f[None]) / (pts[2:] - pts[1:-1])[:, None]))
    return (M / M.sum(1, keepdims=True)).astype(np.float32)


MEL = torch.from_numpy(_mel_matrix())
WINDOW = torch.hann_window(WIN, periodic=False)


def logmel(x):
    """x: [batch, samples] at 16 kHz -> [batch, NMEL, frames], natural log of mel power, 100 frames a second."""
    x = torch.as_tensor(x, dtype=torch.float32)
    x = torch.cat([x[:, :1], x[:, 1:] - 0.95 * x[:, :-1]], 1)          # pre-emphasis
    X = torch.stft(x, NFFT, HOP, WIN, WINDOW, center=True, pad_mode="constant", return_complex=True)
    P = X.real ** 2 + X.imag ** 2
    return torch.log(torch.matmul(MEL, P) + 1e-8)


def _lp(up, down, half=16):
    n = np.arange(-half * up, half * up + 1)
    fc = 0.5 / max(up, down) * 0.96
    h = 2 * fc * np.sinc(2 * fc * n) * np.kaiser(len(n), 8.0)
    return torch.from_numpy((h / h.sum() * up).astype(np.float32))


_H = _lp(2, 3)


def to16k(y):
    """[batch, samples] at 24 kHz -> 16 kHz (polyphase low-pass)."""
    y = torch.as_tensor(y, dtype=torch.float32)
    up = torch.zeros(y.shape[0], y.shape[1] * 2)
    up[:, ::2] = y
    return torch.nn.functional.conv1d(up[:, None], _H[None, None], stride=3, padding=len(_H) // 2)[:, 0]
