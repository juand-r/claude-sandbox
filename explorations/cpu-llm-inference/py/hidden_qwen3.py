"""Final hidden states of the quantized Qwen3-0.6B (GPTQ weights) on sampled text of every source, for fitting the output-layer sketch.
usage: hidden_qwen3.py model.safetensors gptq.pt samples.pt requests answers OUT.pt   (samples.pt from token_counts.py; OUT: {source: [n, H]})"""
import sys, torch, qwen3_torch as Q
@torch.no_grad()
def main():
    w = Q.load(sys.argv[1]); q = dict(w); out = {}
    for k, (c, d) in torch.load(sys.argv[2]).items(): q[k + ".weight"] = (c.float() - 8) * d.repeat_interleave(512, 1)
    src = torch.load(sys.argv[3]); src.pop("no_robots", None)   # the model's own answers come from no_robots and GSM8K prompts
    def run(ids, m): return torch.cat([Q.hidden(q, ids[i : i + 20])[m[i : i + 20]].half() for i in range(0, len(ids), 20)])
    out["own"] = run(*Q.sequences(sys.argv[4], sys.argv[5], 448)); print("own", len(out["own"]), flush=True)
    for k, v in src.items():
        v = sorted(v, key=len); n = max(map(len, v)); ids = torch.tensor([x + [0] * (n - len(x)) for x in v]); out[k] = run(ids, torch.arange(n)[None] < torch.tensor([len(x) for x in v])[:, None]); print(k, len(out[k]), flush=True)
    torch.save(out, sys.argv[6])
main()
