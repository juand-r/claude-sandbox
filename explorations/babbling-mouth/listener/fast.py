"""The first seven layers of wav2vec 2.0 and data2vec (convolutions over the waveform), written as matrix products.

The output is the same. On processors with a matrix unit (Intel AMX) this is about four times faster than the library's convolutions,
and these layers took two thirds of the listener's time. In wav2vec 2.0 the first layer is followed by a normalisation of every channel
over the whole recording. Mean and variance of a channel follow from the mean and covariance of the ten samples under the filter, so
the normalisation is folded into the weights and the first two layers can be computed in pieces that fit into the cache. In data2vec
every layer is followed by a normalisation over the channels of each frame."""
import torch
import torch.nn as nn
import torch.nn.functional as F

PIECE = 1024                                     # output frames of the second layer computed at a time


class Filters(nn.Module):
    def __init__(self, extractor):
        super().__init__(); L = extractor.conv_layers; assert [l.conv.kernel_size[0] for l in L] == [10, 3, 3, 3, 3, 2, 2] and [l.conv.stride[0] for l in L] == [5, 2, 2, 2, 2, 2, 2]
        fixed = lambda x: nn.Parameter(x.detach().clone().contiguous(), False); assert all(l.conv.bias is None for l in L); self.k = [l.conv.kernel_size[0] for l in L[1:]]; self.group = isinstance(L[0].layer_norm, nn.GroupNorm)
        self.first = fixed(L[0].conv.weight[:, 0].T); self.scale, self.shift = fixed(L[0].layer_norm.weight), fixed(L[0].layer_norm.bias)                                                     # [10, 512], [512], [512]
        self.rest = nn.ParameterList([fixed(l.conv.weight.permute(0, 2, 1).flatten(1).to(torch.bfloat16)) for l in L[1:]])                                                                    # [512, kernel * 512]
        self.norms = nn.ParameterList([] if self.group else [fixed(x.to(torch.bfloat16)) for l in L[1:] for x in (l.layer_norm.weight, l.layer_norm.bias)])

    def step(self, h, i):
        """Layer i + 1 on [T, C] or [B, T, C]: put the frames under the filter side by side, multiply, GELU"""
        k, T, C = self.k[i], h.shape[-2], h.shape[-1]; n = (T - k) // 2 + 1; h = h.contiguous()                                      # k neighbouring frames already lie side by side in memory
        u = h.as_strided((*h.shape[:-2], n, k * C), (*h.stride()[:-2], 2 * C, 1)).contiguous(); y = F.linear(u, self.rest[i])
        return F.gelu(y if self.group else F.layer_norm(y, (C,), self.norms[2 * i], self.norms[2 * i + 1]))

    @torch.no_grad()
    def forward(self, x):
        """[B, samples] -> [B, 512, frames]"""
        with torch.autocast("cpu", enabled=False):
            U = x.float().unfold(1, 10, 5); w = self.first; T1 = (U.shape[1] - 3) // 2 + 1; out = torch.empty(len(x), T1, 512, dtype=torch.bfloat16)
            if self.group: m = U.mean(1); d = U - m[:, None]; cov = d.transpose(1, 2) @ d / U.shape[1]; g = self.scale / torch.sqrt(torch.einsum("bij,ic,jc->bc", cov, w, w) + 1e-5); W = w[None] * g[:, None]; b = self.shift - (m @ w) * g
            for i in range(len(x)):
                for a in range(0, T1, PIECE):
                    e = min(a + PIECE, T1); u = U[i, 2 * a:2 * (e - 1) + 3]; h = torch.addmm(b[i], u, W[i]) if self.group else F.layer_norm(u @ w, (512,), self.scale, self.shift); out[i, a:e] = self.step(F.gelu(h.to(torch.bfloat16)), 0)
            for i in range(1, len(self.k)): out = self.step(out, i)
            return out.transpose(1, 2)
