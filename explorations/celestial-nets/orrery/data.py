"""Dataset download and caching.

Each loader downloads the raw files once into data/ and caches a compact .npz.
Images are returned as uint8 numpy arrays; callers convert to float.
"""
import gzip
import pickle
import tarfile
import urllib.request
from pathlib import Path

import numpy as np

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

MNIST_URLS = {
    "mnist": "https://ossci-datasets.s3.amazonaws.com/mnist/",
    "fashion": "http://fashion-mnist.s3-website.eu-central-1.amazonaws.com/",
}
MNIST_FILES = {
    "x_train": "train-images-idx3-ubyte.gz",
    "y_train": "train-labels-idx1-ubyte.gz",
    "x_test": "t10k-images-idx3-ubyte.gz",
    "y_test": "t10k-labels-idx1-ubyte.gz",
}
CIFAR_URL = "https://cave.cs.toronto.edu/kriz/cifar-10-python.tar.gz"
SHAKESPEARE_URL = "https://raw.githubusercontent.com/karpathy/char-rnn/master/data/tinyshakespeare/input.txt"


def _download(url: str, dest: Path) -> Path:
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        print(f"downloading {url}")
        urllib.request.urlretrieve(url, dest)
    return dest


def _read_idx(path: Path) -> np.ndarray:
    """Read an IDX file (the MNIST format): magic, dims, then raw uint8 data."""
    with gzip.open(path, "rb") as f:
        raw = f.read()
    ndim = raw[3]
    dims = [int.from_bytes(raw[4 + 4 * i: 8 + 4 * i], "big") for i in range(ndim)]
    return np.frombuffer(raw, dtype=np.uint8, offset=4 + 4 * ndim).reshape(dims)


def load_mnist(name: str = "mnist"):
    """Return (x_train, y_train, x_test, y_test); images uint8 of shape (n, 28, 28)."""
    cache = DATA_DIR / f"{name}.npz"
    if not cache.exists():
        arrays = {}
        for key, fname in MNIST_FILES.items():
            path = _download(MNIST_URLS[name] + fname, DATA_DIR / name / fname)
            arrays[key] = _read_idx(path)
        np.savez_compressed(cache, **arrays)
    d = np.load(cache)
    return d["x_train"], d["y_train"], d["x_test"], d["y_test"]


def load_cifar10():
    """Return (x_train, y_train, x_test, y_test); images uint8 of shape (n, 32, 32, 3)."""
    cache = DATA_DIR / "cifar10.npz"
    if not cache.exists():
        tar_path = _download(CIFAR_URL, DATA_DIR / "cifar-10-python.tar.gz")
        xs, ys = {}, {}
        with tarfile.open(tar_path) as tar:
            for member in tar.getmembers():
                base = Path(member.name).name
                if base.startswith("data_batch") or base == "test_batch":
                    batch = pickle.load(tar.extractfile(member), encoding="bytes")
                    split = "test" if base == "test_batch" else "train"
                    xs.setdefault(split, []).append(batch[b"data"])
                    ys.setdefault(split, []).append(np.array(batch[b"labels"]))
        def to_img(chunks):
            return np.concatenate(chunks).reshape(-1, 3, 32, 32).transpose(0, 2, 3, 1)
        np.savez_compressed(
            cache,
            x_train=to_img(xs["train"]), y_train=np.concatenate(ys["train"]).astype(np.uint8),
            x_test=to_img(xs["test"]), y_test=np.concatenate(ys["test"]).astype(np.uint8),
        )
    d = np.load(cache)
    return d["x_train"], d["y_train"], d["x_test"], d["y_test"]


def load_shakespeare() -> str:
    path = _download(SHAKESPEARE_URL, DATA_DIR / "tinyshakespeare.txt")
    return path.read_text()


if __name__ == "__main__":
    for name in ("mnist", "fashion"):
        xtr, ytr, xte, yte = load_mnist(name)
        print(name, xtr.shape, ytr.shape, xte.shape, yte.shape, xtr.dtype)
    xtr, ytr, xte, yte = load_cifar10()
    print("cifar10", xtr.shape, ytr.shape, xte.shape, yte.shape)
    text = load_shakespeare()
    print("shakespeare chars", len(text), "vocab", len(set(text)))
