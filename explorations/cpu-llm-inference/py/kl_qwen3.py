"""Divergence of quantized Qwen3-0.6B weights from the original on held-out answers (weights only; activations stay in float).
usage: kl_qwen3.py model.safetensors requests answers FILE.gguf ...   (the last 40 answers are used, as in gptq_qwen3.py)"""
import sys, numpy as np, torch, qwen3_torch as Q
from gguf import GGUFReader, quants, GGMLQuantizationType as T
from convert_qwen3 import new_name
@torch.no_grad()
def main():
    w = Q.load(sys.argv[1]); ids, mask = Q.sequences(sys.argv[2], sys.argv[3], 448); ids, mask = ids[-40:], mask[-40:]; E = w["model.embed_tokens.weight"]; ref = Q.hidden(w, ids)[mask]
    for f in sys.argv[4:]:
        g = {t.name: t for t in GGUFReader(f).tensors}; q = dict(w); bits = 0
        for n, x in w.items():
            if x.ndim < 2 or "layers" not in n: continue
            t = g[new_name(n)]
            if t.tensor_type == T.I8: b = torch.from_numpy(t.data.view(np.uint8).copy()); c = torch.stack([b & 15, b >> 4], -1).reshape(x.shape).float() - 8; q[n] = c * torch.from_numpy(g[t.name + ".scale"].data.copy()).repeat_interleave(512, 1)
            else: q[n] = torch.from_numpy(quants.dequantize(t.data, t.tensor_type).astype(np.float32)).reshape(x.shape)
            bits += t.n_bytes * 8
        print(f"{f.split('/')[-1]:24s} KL %.4f nats, same top token %.4f" % Q.kl(ref, Q.hidden(q, ids)[mask], E), flush=True)
main()
