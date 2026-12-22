"""Write Qwen3-0.6B and its DSpark drafter as the GGUF files that `ember-qwen3` reads: matrices in Q4_0, embedding and norms in float.
usage: convert_qwen3.py target model.safetensors OUT.gguf   |   convert_qwen3.py draft model.safetensors OUT.gguf
Q4_0 here means: blocks of 32 weights, w = d * q with q in [-8, 7]. For each block the scale d is the one, of several tried, with the
smallest squared error (llama.cpp's plain rule only tries one)."""
import ctypes, pathlib, sys, numpy as np, torch, gguf
from safetensors import safe_open

ROOT = pathlib.Path(__file__).resolve().parent.parent; LIB = ctypes.CDLL(str(ROOT / "build/quantize.so")); LIB.quantize_q4_0.restype = ctypes.c_double  # make build/quantize.so

def q4_0(w):
    """[N, K] floats -> Q4_0 bytes [N, K / 32 * 18], relative squared error"""
    x = np.ascontiguousarray(w.float().numpy()); N, K = x.shape; assert K % 32 == 0; out = np.empty((N, K // 32 * 18), np.uint8)
    e = LIB.quantize_q4_0(x.ctypes.data_as(ctypes.c_void_p), ctypes.c_int64(x.size // 32), out.ctypes.data_as(ctypes.c_void_p)); return out, e / float((x * x).sum())

LAYER = {"input_layernorm": "attn_norm", "post_attention_layernorm": "ffn_norm", "self_attn.q_proj": "attn_q", "self_attn.k_proj": "attn_k", "self_attn.v_proj": "attn_v", "self_attn.o_proj": "attn_output",
         "self_attn.q_norm": "attn_q_norm", "self_attn.k_norm": "attn_k_norm", "mlp.gate_proj": "ffn_gate", "mlp.up_proj": "ffn_up", "mlp.down_proj": "ffn_down"}
OTHER = {"model.embed_tokens.weight": "token_embd.weight", "model.norm.weight": "output_norm.weight", "norm.weight": "output_norm.weight", "fc.weight": "fc.weight", "hidden_norm.weight": "enc.output_norm.weight",
         "markov_head.markov_w1.weight": "markov_w1.weight", "markov_head.markov_w2.weight": "markov_w2.weight"}
SKIP = {"lm_head.weight", "confidence_head.proj.weight", "confidence_head.proj.bias"}  # the head is tied to the embedding (checked below)

def new_name(n):
    if n in OTHER: return OTHER[n]
    p = n.removeprefix("model.").split("."); assert p[0] == "layers", n
    return f"blk.{p[1]}.{LAYER['.'.join(p[2:-1])]}.weight"

if __name__ == "__main__":
    kind, src, out = sys.argv[1:]; f = safe_open(src, "pt"); names = list(f.keys()); w = gguf.GGUFWriter(out, "ember-" + kind); err = []
    if kind == "target": assert torch.equal(f.get_tensor("lm_head.weight"), f.get_tensor("model.embed_tokens.weight")), "head and embedding differ"
    for n in sorted(names):
        if n in SKIP: continue
        t = f.get_tensor(n); m = new_name(n)
        if t.ndim == 1: w.add_tensor(m, t.float().numpy())
        elif m.startswith(("token_embd", "markov")): w.add_tensor(m, t.float().numpy().astype(np.float16))
        else: b, e = q4_0(t); err.append(e); w.add_tensor(m, b, raw_dtype=gguf.GGMLQuantizationType.Q4_0)
    w.write_header_to_file(); w.write_kv_data_to_file(); w.write_tensors_to_file(); w.close(); print(out, f"{len(err)} matrices, mean relative squared error {np.mean(err):.5f}")
