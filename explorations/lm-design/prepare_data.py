"""Prepare WikiText-103 (raw) for the ball-loss pilot.

Trains one byte-level BPE tokenizer on the first TOKENIZER_CHARS characters of the training split,
then writes uint16 token files:
  data/train.bin  first MAX_TRAIN_TOKENS tokens of the training split (budgets are prefixes of this)
  data/val.bin    full validation split (early stopping, scale fitting)
  data/test.bin   full test split (reported numbers)

Usage: python prepare_data.py
"""
import os

import numpy as np
from datasets import load_dataset
from tokenizers import ByteLevelBPETokenizer

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
VOCAB_SIZE = 8192
TOKENIZER_CHARS = 100_000_000  # about a fifth of the training split
MAX_TRAIN_TOKENS = 40_000_000
EOS = "<|eos|>"  # separates documents/lines


def lines(split):
    """Non-empty lines of a split, in order."""
    for t in split["text"]:
        if t.strip():
            yield t


def train_tokenizer(train):
    def chunks():
        n = 0
        for t in lines(train):
            yield t
            n += len(t)
            if n >= TOKENIZER_CHARS:
                return

    tok = ByteLevelBPETokenizer()
    tok.train_from_iterator(chunks(), vocab_size=VOCAB_SIZE, min_frequency=2, special_tokens=[EOS])
    assert tok.get_vocab_size() == VOCAB_SIZE, tok.get_vocab_size()
    tok.save(os.path.join(DATA, "tokenizer.json"))
    return tok


def encode_split(tok, split, max_tokens=None, batch=10_000):
    eos = tok.token_to_id(EOS)
    out, n, buf = [], 0, []
    for t in lines(split):
        buf.append(t)
        if len(buf) == batch:
            for enc in tok.encode_batch(buf):
                out.append(np.array(enc.ids + [eos], dtype=np.uint16))
                n += len(enc.ids) + 1
            buf = []
            if max_tokens is not None and n >= max_tokens:
                break
    for enc in tok.encode_batch(buf):
        out.append(np.array(enc.ids + [eos], dtype=np.uint16))
    arr = np.concatenate(out)
    return arr if max_tokens is None else arr[:max_tokens]


def main():
    os.makedirs(DATA, exist_ok=True)
    ds = load_dataset("Salesforce/wikitext", "wikitext-103-raw-v1", cache_dir=os.path.join(DATA, "hf"))
    tok = train_tokenizer(ds["train"])
    for name, split, cap in [("train", "train", MAX_TRAIN_TOKENS), ("val", "validation", None),
                             ("test", "test", None)]:
        arr = encode_split(tok, ds[split], cap)
        assert arr.max() < VOCAB_SIZE
        arr.tofile(os.path.join(DATA, f"{name}.bin"))
        print(f"{name}: {len(arr):,} tokens")


if __name__ == "__main__":
    main()
