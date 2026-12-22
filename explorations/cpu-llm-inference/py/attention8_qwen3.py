"""What does it cost Qwen3-0.6B that the engine rounds queries, keys and values to 8 bits (one scale per token and head), and can it be avoided?
Remedy tested here: q.k = (q c).(k / c), with a factor c per dimension that makes queries and keys equally large. c is the same for the two dimensions
that the rotation mixes, so it can be multiplied into the weights of q_norm and divided out of those of k_norm. The engine then needs no change, only
other numbers in target_gptq.gguf (attn_q_norm, attn_k_norm). NOT applied to that file yet.
c is computed from the first half of each text of rounding_qwen3.py, the KL to the original from the second half.
usage: attention8_qwen3.py      (environment as for gptq_qwen3.py; 4 minutes)"""
import torch, torch.nn.functional as F, qwen3_torch as Q
from paths import QWEN3
from rounding_qwen3 import BATCH, FIRST, POS, four_bit, round8, texts

mode, stat, factor = "float", None, {}  # mode: float | one (scale per head) | even (c applied) | 32 (one scale per 32 dimensions of q and k)

def attn(w, l, x, cs, see=None):  # Q.attn with rounded q, k, v
    p = f"model.layers.{l}."; B, n, _ = x.shape; h = Q.rms(x, w[p + "input_layernorm.weight"])
    q, k, v = (Q.lin(h, w[p + f"self_attn.{m}_proj.weight"]).view(B, n, -1, Q.D).transpose(1, 2) for m in "qkv")
    q, k = Q.rotate(Q.rms(q, w[p + "self_attn.q_norm.weight"]), cs), Q.rotate(Q.rms(k, w[p + "self_attn.k_norm.weight"]), cs)
    if stat is not None: stat[l] = [a + x[:, :, :FIRST].square().mean((0, 1, 2)) for a, x in zip(stat.get(l, (0, 0)), (q, k))]
    if mode == "even": q, k = q * factor[l], k / factor[l]
    if mode != "float": seg = 32 if mode == "32" else Q.D; q, k, v = round8(q, seg), round8(k, seg), round8(v, Q.D)
    k, v = (y.repeat_interleave(Q.HQ // Q.HKV, 1) for y in (k, v)); a = F.scaled_dot_product_attention(q, k, v, is_causal=True)
    return x + Q.lin(a.transpose(1, 2).reshape(B, n, Q.HQ * Q.D), w[p + "self_attn.o_proj.weight"])

@torch.no_grad()
def main():
    global mode, stat
    Q.attn = attn; plain = Q.lin; ids = texts(); w = Q.load(QWEN3 + "model.safetensors"); E = w["model.embed_tokens.weight"]; q4 = four_bit(w)
    w8 = {k: round8(x, 512) if k.removesuffix(".weight").endswith(tuple(Q.MATS)) else x for k, x in w.items()}  # one scale per output and 512 inputs, like the 4-bit weights
    def run(weights, seg, how):  # seg: inputs of the matrices at 8 bits with one scale per seg values, 0: float
        global mode
        mode = how; Q.lin = (lambda x, W: plain(round8(x, seg), W)) if seg else plain
        h = torch.cat([Q.hidden(weights, ids[i : i + BATCH]) for i in range(0, len(ids), BATCH)]); Q.lin = plain; return h[:, POS].reshape(-1, Q.H)
    stat = {}; ref = run(w, 0, "float"); found, stat = stat, None
    for l, (q, k) in found.items(): c = (k.view(2, -1).sum(0) / q.view(2, -1).sum(0)) ** 0.25; factor[l] = torch.cat([c, c])
    print("largest / smallest factor c in each layer:", " ".join(f"{float(c.max() / c.min()):.0f}" for c in factor.values()), flush=True)
    for name, *how in (("original weights; q, k, v at 8 bits, one scale per head", w, 0, "one"), ("  q and k evened out by c", w, 0, "even"), ("  one scale per 32 dimensions of q and k", w, 0, "32"),
                       ("4-bit weights, 8-bit activations; attention in float", q4, 512, "float"), ("  q, k, v at 8 bits, as in the engine", q4, 512, "one"), ("  q and k evened out by c", q4, 512, "even"),
                       ("8-bit weights, 8-bit activations; q, k, v at 8 bits", w8, 512, "one"), ("  q and k evened out by c", w8, 512, "even")):
        k, same = Q.kl(ref, run(*how), E); print(f"{name:60s} KL {k:.4f}, same top token {100 * same:.1f}%", flush=True)
if __name__ == "__main__": main()
