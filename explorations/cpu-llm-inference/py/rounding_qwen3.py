"""How much do 4-bit weights, 8-bit activations and mere rounding change Qwen3-0.6B's predictions? KL to the original on the second half of
24 texts of 384 tokens (questions of GSM8K and IFEval with the 8-bit model's answers). Also writes the original's probabilities in
llama-perplexity's format, so that the engine itself can be compared at the same positions:  ember-qwen3 -m target_gptq.gguf -t T kl REF.logits
usage: rounding_qwen3.py REF.logits      (environment as for gptq_qwen3.py)"""
import json, struct, sys, torch, qwen3_torch as Q
from tokenizers import Tokenizer
from chat import Chat, EOS
from paths import DATA, QWEN3, REPO
NC, PER_KIND, BATCH = 384, 12, 8; FIRST = NC // 2; POS = slice(FIRST, NC - 1)

def texts():
    c, q, ids = Chat(), Tokenizer.from_file(QWEN3 + "tokenizer.json"), []
    for kind in ("gsm8k", "ifeval"):
        tasks = {t["id"]: t for t in map(json.loads, open(f"{DATA}eval/{kind}.jsonl"))}; got = []
        for r in map(json.loads, open(f"{REPO}results/small_models/sm_q06q8_{kind}.jsonl")):
            u = c.decode(tasks[r["id"]]["ids"], False).split("<|im_start|>user\n")[1].split("<|im_end|>")[0]; a = c.decode([i for i in r["out"] if i != EOS], False).split("</think>", 1)[1]
            s = q.encode(f"<|im_start|>user\n{u}<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n{a}", add_special_tokens=False).ids
            if len(s) >= NC and len(got) < PER_KIND: got.append(s[:NC])
        assert len(got) == PER_KIND, kind; ids += got
    return torch.tensor(ids)

def four_bit(w):  # w with the matrices cut to 4 bits by gptq_qwen3.py
    q = dict(w); q.update({k + ".weight": (c.float() - 8) * s.repeat_interleave(512, 1) for k, (c, s) in torch.load(QWEN3 + "gptq.pt").items()}); return q

def round8(x, seg):  # to 8 bits, one scale per seg values
    y = x.reshape(*x.shape[:-1], -1, seg); s = y.abs().amax(-1, True).clamp_min(1e-20) / 127; return ((y / s).round() * s).reshape(x.shape)

def write_reference(path, ids, h, E):  # llama-perplexity --save-all-logits: per position 16-bit steps between the largest logit and 16 below it
    V = E.shape[0]
    with open(path, "wb") as f:
        f.write(b"_logits_" + struct.pack("<iii", NC, V, len(ids))); f.write(ids.numpy().astype("<i4").tobytes())
        for b in range(len(ids)):
            y = (h[b, POS] @ E.T).double(); top = y.max(-1, True).values; low = torch.maximum(y.min(-1, True).values, top - 16); z = y.logsumexp(-1, True); step = (top - low) / 65535
            r = torch.where(y > low, ((y - low) / step).round(), 0.0).clamp(0, 65535).numpy().astype("<u2"); head = torch.cat([step, low - z], 1).float().numpy().astype("<f4")
            for i in range(len(r)): f.write(head[i].tobytes()); f.write(r[i].tobytes()); f.write(b"\0\0" * (V % 2))

@torch.no_grad()
def main():
    ids = texts(); w = Q.load(QWEN3 + "model.safetensors"); E = w["model.embed_tokens.weight"]; plain = Q.lin; q4 = four_bit(w)
    def run(weights, seg=0, jitter=0.0):  # seg: activations at 8 bits with one scale per seg inputs, 0: float. jitter: relative noise on the embeddings
        def lin(x, W):
            return plain(round8(x, seg) if seg else x, W)
        if jitter: weights = dict(weights); weights["model.embed_tokens.weight"] = E * (1 + jitter * torch.randn(E.shape, generator=torch.Generator().manual_seed(1)))
        Q.lin = lin; h = torch.cat([Q.hidden(weights, ids[i : i + BATCH]) for i in range(0, len(ids), BATCH)]); Q.lin = plain; return h
    def show(name, a, b): print(f"{name:64s} KL %.4f, same top token {'%.1f%%'}" % (lambda k, s: (k, 100 * s))(*Q.kl(a[:, POS].reshape(-1, Q.H), b[:, POS].reshape(-1, Q.H), E)), flush=True)
    ref = run(w); write_reference(sys.argv[1], ids, ref, E); print(f"{len(ids)} texts, {len(ids) * (NC - 1 - FIRST)} positions")
    show("4-bit weights, activations in float", ref, x := run(q4)); show("the same against itself with embeddings changed by 1e-6", x, run(q4, jitter=1e-6))
    show("original weights, 8-bit activations, one scale per 512 inputs", ref, run(w, 512)); show("original weights, 8-bit activations, one scale per 64 inputs", ref, run(w, 64))
    show("4-bit weights, 8-bit activations, one scale per 512 inputs", ref, x := run(q4, 512)); show("the same against itself with embeddings changed by 1e-6", x, run(q4, 512, 1e-6))
if __name__ == "__main__": main()
