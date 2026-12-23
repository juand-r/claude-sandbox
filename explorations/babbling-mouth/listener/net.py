"""The listener: a small convolutional phone recogniser. It hears about a quarter of a second around each instant."""
import torch
import torch.nn as nn
from ears import NMEL, PHONES


def normalise(m):
    """Loudness does not matter to the listener: shift each clip so that its loud frames sit at a fixed level.
    m: [batch, NMEL, frames] log-mel"""
    e = torch.logsumexp(m, 1)                                   # frame loudness
    k = max(1, int(e.shape[1] * 0.1))
    ref = e.topk(k, 1).values.mean(1)
    m = m - ref[:, None, None]
    return torch.clamp(m, min=-14.0) / 3.0 + 2.6                # quiet floor, roughly unit range


class Block(nn.Module):
    def __init__(self, c, d):
        super().__init__()
        self.b1, self.c1 = nn.BatchNorm1d(c), nn.Conv1d(c, c, 3, padding=d, dilation=d)
        self.b2, self.c2 = nn.BatchNorm1d(c), nn.Conv1d(c, c, 1)

    def forward(self, x):
        return x + self.c2(torch.relu(self.b2(self.c1(torch.relu(self.b1(x))))))


class Listener(nn.Module):
    def __init__(self, c=320, dil=(1, 2, 1, 2, 1, 3, 1, 1)):
        super().__init__()
        self.inp = nn.Conv1d(NMEL, c, 5, padding=2)
        self.body = nn.Sequential(*[Block(c, d) for d in dil])
        self.norm = nn.BatchNorm1d(c)
        self.drop = nn.Dropout(0.1)
        self.out = nn.Conv1d(c, len(PHONES), 1)

    def forward(self, m):                                        # normalised log-mel -> phone scores
        return self.out(self.drop(torch.relu(self.norm(self.body(self.inp(m))))))
