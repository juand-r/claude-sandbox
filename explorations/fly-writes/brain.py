"""Leaky rate model of the fly brain driven by letters presented as odours."""
import ctypes, os, re
import numpy as np, pandas as pd, scipy.sparse as sp
HERE = os.path.dirname(os.path.abspath(__file__))
_l = ctypes.CDLL(os.path.join(HERE, "step.so"))
P = lambda a: a.ctypes.data_as(ctypes.c_void_p)
ALPHABET = "abcdefghijklmnopqrstuvwxyz ."

def text_ids(path, book=("The First Book of Moses: Called Genesis", "The Third Book of Moses")):
    t = open(path, encoding="utf-8-sig").read()
    a = [m.start() for m in re.finditer(book[0], t)][1]
    b = [m.start() for m in re.finditer(book[1], t)][1]
    t = re.sub(r"\d+:\d+", " ", t[a + len(book[0]):b]).lower()
    t = re.sub(r"[.:;?!]", " . ", t)
    t = re.sub(r"\s+", " ", re.sub(r"[^a-z. ]", " ", t)).replace(" .", ".")
    return np.array([ALPHABET.index(c) for c in t.strip()], dtype=np.int64)

def load(min_syn=5):
    W = sp.load_npz(HERE + "/data/W.npz"); W.data[np.abs(W.data) < min_syn] = 0; W.eliminate_zeros()
    return W, pd.read_pickle(HERE + "/data/neurons.pkl")

class Brain:
    def __init__(self, W, inputs, gain=1.5, leak=0.5, drive=1.0, frac=0.2, seed=0):
        W = W.tocsr().astype(np.float32)
        tot = np.asarray(np.abs(W).sum(1)).ravel()            # each neuron's input is an average over its synapses
        W = (sp.diags(gain / np.maximum(tot, 1)) @ W).tocsr().astype(np.float32); W.sort_indices()
        self.W, self.n = W, W.shape[0]
        self.ptr, self.col = W.indptr.astype(np.int32), W.indices.astype(np.int32)
        self.leak = np.float32(leak)
        r = np.random.default_rng(seed)
        self.inputs = np.asarray(inputs)
        self.odour = (drive * (r.random((len(self.inputs), len(ALPHABET))) < frac)).astype(np.float32)
    def reset(self, B): self.x = np.zeros((self.n, B), np.float32); self.y = np.empty_like(self.x)
    def step(self, ids):
        _l.spmm(ctypes.c_long(self.n), P(self.ptr), P(self.col), P(self.W.data), P(self.x), P(self.y), ctypes.c_long(self.x.shape[1]))
        self.y[self.inputs] += self.odour[:, ids]
        np.maximum(self.y, 0, out=self.y); np.tanh(self.y, out=self.y)   # rates between 0 and 1
        self.x *= 1 - self.leak; self.y *= self.leak; self.x += self.y
