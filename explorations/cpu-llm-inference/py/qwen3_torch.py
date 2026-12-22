"""Qwen3 in plain PyTorch, one layer at a time, for calibration and reference logits. Weights: dict name -> float32 matrix."""
import json, torch, torch.nn.functional as F
from safetensors.torch import load_file
H, HQ, HKV, D, NL, EPS = 1024, 16, 8, 128, 28, 1e-6
MATS = ["self_attn.q_proj", "self_attn.k_proj", "self_attn.v_proj", "self_attn.o_proj", "mlp.gate_proj", "mlp.up_proj", "mlp.down_proj"]

def load(path): return {k: v.float() for k, v in load_file(path).items()}
def rms(x, w): return x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + EPS) * w
def lin(x, W): return F.linear(x.bfloat16(), W.bfloat16()).float()   # AMX
def rope(n, base=1e6):
    a = torch.outer(torch.arange(n).double(), base ** (-2.0 * torch.arange(D // 2).double() / D)).float(); return a.cos(), a.sin()
def rotate(x, cs):  # x [.., n, D]
    c, s = cs; a, b = x[..., : D // 2], x[..., D // 2 :]; return torch.cat([a * c - b * s, a * s + b * c], -1)

def attn(w, l, x, cs, see=None):
    """x [B, n, H] -> x after the attention half of layer l. see(name, inputs of that matrix) is called before each multiplication."""
    p = f"model.layers.{l}."; see = see or (lambda *a: None); B, n, _ = x.shape
    h = rms(x, w[p + "input_layernorm.weight"]); see("attn_in", h)
    q, k, v = (lin(h, w[p + f"self_attn.{m}_proj.weight"]).view(B, n, -1, D).transpose(1, 2) for m in "qkv")
    q, k = rotate(rms(q, w[p + "self_attn.q_norm.weight"]), cs), rotate(rms(k, w[p + "self_attn.k_norm.weight"]), cs)
    a = F.scaled_dot_product_attention(q, k.repeat_interleave(HQ // HKV, 1), v.repeat_interleave(HQ // HKV, 1), is_causal=True).transpose(1, 2).reshape(B, n, HQ * D); see("o_in", a)
    return x + lin(a, w[p + "self_attn.o_proj.weight"])

def ffn(w, l, x, see=None):
    p = f"model.layers.{l}."; see = see or (lambda *a: None)
    h = rms(x, w[p + "post_attention_layernorm.weight"]); see("ffn_in", h)
    f = F.silu(lin(h, w[p + "mlp.gate_proj.weight"])) * lin(h, w[p + "mlp.up_proj.weight"]); see("down_in", f)
    return x + lin(f, w[p + "mlp.down_proj.weight"])

def layer(w, l, x, cs, see=None): return ffn(w, l, attn(w, l, x, cs, see), see)

def hidden(w, ids, layers=NL, see=None):
    """ids [B, n] -> final normed hidden states [B, n, H]"""
    x = w["model.embed_tokens.weight"][ids]; cs = rope(ids.shape[1])
    for l in range(layers): x = layer(w, l, x, cs)
    return rms(x, w["model.norm.weight"])

def sequences(req, out, n):
    """prompt + answer of every request, cut or padded to n tokens; mask [B, n] marks real tokens"""
    ids, mask = [], []
    for a, b in zip(open(req), open(out)):
        s = (list(map(int, a.split()))[1:] + json.loads(b)["out"])[:n]; ids.append(s + [0] * (n - len(s))); mask.append([1] * len(s) + [0] * (n - len(s)))
    return torch.tensor(ids), torch.tensor(mask, dtype=torch.bool)

@torch.no_grad()
def kl(ref_hidden, new_hidden, E, chunk=512):
    """mean KL(ref || new) in nats and share of equal top tokens, over rows of final hidden states"""
    k, same, m = 0.0, 0, len(ref_hidden)
    for i in range(0, m, chunk):
        a, b = lin(ref_hidden[i : i + chunk], E), lin(new_hidden[i : i + chunk], E); la, lb = a.log_softmax(-1), b.log_softmax(-1); k += float((la.exp() * (la - lb)).sum()); same += int((a.argmax(-1) == b.argmax(-1)).sum())
    return k / m, same / m
