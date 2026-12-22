"""Quantize Qwen3-0.6B to 4-bit N4 (one scale per output and 512 inputs) with GPTQ on the model's own answers, layer by layer.
Environment that makes it twice as fast (no fresh pages for every large tensor): MALLOC_MMAP_MAX_=0 MALLOC_TRIM_THRESHOLD_=100000000000
usage: gptq_qwen3.py model.safetensors requests answers OUT.pt [calibration sequences, default 192]
The last 40 sequences are held out and used to report the divergence from the original model."""
import sys, time, torch, qwen3_torch as Q
SEGK = 512; DAMP = 0.01

def scales(W, h):
    """per row and segment: the scale d (sign included) minimizing sum h (w - d q)^2, q = clamp(round(w / d), -8, 7)"""
    N, K = W.shape; X = W.reshape(N, K // SEGK, SEGK); hh = h.reshape(1, K // SEGK, SEGK); hi, lo = X.max(-1, True).values, X.min(-1, True).values; top = torch.where(hi > -lo, hi, lo)
    best = torch.full_like(top, float("inf")); D = top / -8
    for f in torch.linspace(0.35, 1.0, 27):
        d = top / -8 * f; d = torch.where(d == 0, 1e-9, d); e = (hh * (X - d * (X / d).round().clamp(-8, 7)) ** 2).sum(-1, True); m = e < best; best = torch.where(m, e, best); D = torch.where(m, d, D)
    return D[..., 0]

def gptq(W, Hs, block=128):
    """codes [N, K] (0 .. 15) and scales [N, K / 512]; columns in order of decreasing importance"""
    N, K = W.shape; h = Hs.diagonal().clone(); dead = h == 0; Hs = Hs.clone(); Hs[dead, dead] = 1; h[dead] = 0
    D = scales(W, h + h.mean() * 0.01); S = D.repeat_interleave(SEGK, 1); order = torch.argsort(h, descending=True); W = W[:, order].clone(); S = S[:, order]; A = Hs[order][:, order]; A.diagonal().add_(DAMP * h.mean())
    U = torch.linalg.cholesky(torch.cholesky_inverse(torch.linalg.cholesky(A)), upper=True); C = torch.empty_like(W)
    for a in range(0, K, block):
        b = min(a + block, K); E = torch.empty(N, b - a); w = W[:, a:b]
        for i in range(b - a):
            c = (w[:, i] / S[:, a + i]).round().clamp(-8, 7); C[:, a + i] = c; e = (w[:, i] - c * S[:, a + i]) / U[a + i, a + i]; E[:, i] = e
            if i + 1 < b - a: w[:, i + 1 :] -= e[:, None] * U[a + i, a + i + 1 : b][None]
        if b < K: W[:, b:] -= E @ U[a:b, b:]
    out = torch.empty_like(C); out[:, order] = C; return (out + 8).to(torch.uint8), D

@torch.no_grad()
def main():
    src, req, ans, dst = sys.argv[1:5]; n_cal = int(sys.argv[5]) if len(sys.argv) > 5 else 192; w = Q.load(src); ids, mask = Q.sequences(req, ans, 448); t0 = time.time(); held, hm = ids[-40:], mask[-40:]; ids, mask = ids[:-40][:n_cal], mask[:-40][:n_cal]
    print(f"{int(mask.sum())} calibration tokens, {int(hm.sum())} held out", flush=True); cs = Q.rope(448); E = w["model.embed_tokens.weight"]; x, y, z = E[ids], E[held], E[held].clone(); res = {}; q = dict(w)
    for l in range(Q.NL):
        p = f"model.layers.{l}."; H = {}
        def see(name, a):
            a = a[m][:: 2 if name == "down_in" else 1]; g = a.T @ a; H[name] = H.get(name, 0) + g
        for half, groups in ((lambda w, x, see=None: Q.attn(w, l, x, cs, see), (("attn_in", ["self_attn.q_proj", "self_attn.k_proj", "self_attn.v_proj"]), ("o_in", ["self_attn.o_proj"]))),
                             (lambda w, x, see=None: Q.ffn(w, l, x, see), (("ffn_in", ["mlp.gate_proj", "mlp.up_proj"]), ("down_in", ["mlp.down_proj"])))):
            H = {}; cut = range(0, len(x), 24)
            for i in cut: m = mask[i : i + 24]; half(q, x[i : i + 24], see)
            for inputs, mats in groups:
                for k in mats: c, d = gptq(w[p + k + ".weight"], H[inputs] / H[inputs].diagonal().mean()); res[p + k] = (c, d); q[p + k + ".weight"] = (c.float() - 8) * d.repeat_interleave(SEGK, 1)
            x = torch.cat([half(q, x[i : i + 24]) for i in cut])
        y, z = Q.layer(w, l, y, cs), Q.layer(q, l, z, cs)
        print(f"layer {l:2d}: residual error on held-out text {float((y - z)[hm].pow(2).sum() / y[hm].pow(2).sum()):.5f}   {time.time() - t0:.0f} s", flush=True)
    r, s = (Q.rms(v[hm], w["model.norm.weight"]) for v in (y, z)); print("held out: KL %.4f nats, same top token %.4f" % Q.kl(r, s, E)); torch.save(res, dst)

if __name__ == "__main__": main()
