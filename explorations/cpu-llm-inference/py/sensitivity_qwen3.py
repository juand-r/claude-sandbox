"""Which parts of Qwen3-0.6B lose most at 4 bits? KL to the original on held-out answers with some matrices at 8 bits instead (weights only)."""
import sys,torch,time; sys.path.insert(0,"/home/user/claude-sandbox/explorations/cpu-llm-inference/py")
import qwen3_torch as Q
w=Q.load("/home/user/models/qwen3/model.safetensors"); g={k+".weight":(c.float()-8)*d.repeat_interleave(512,1) for k,(c,d) in torch.load("/home/user/models/qwen3/gptq.pt").items()}
ids,mask=Q.sequences("/home/user/data/qcal_req.txt","/home/user/data/qcal_out.txt",448); ids,mask=ids[-40:][::2],mask[-40:][::2]; E=w["model.embed_tokens.weight"]
def int8(x): d=x.abs().amax(1,True)/127; return (x/d).round()*d
P={"all 4-bit":lambda l,k:False,"all 8-bit":lambda l,k:True,"layer 27":lambda l,k:l==27,"layers 26-27":lambda l,k:l>=26,"layers 24-27":lambda l,k:l>=24,"layers 0-1":lambda l,k:l<2,"layers 0-3":lambda l,k:l<4,"layers 0-3, 27":lambda l,k:l<4 or l==27,"attention":lambda l,k:"attn" in k,"down_proj":lambda l,k:"down" in k,"gate and up":lambda l,k:"gate" in k or "up_proj" in k,"v and o":lambda l,k:"v_proj" in k or "o_proj" in k}
with torch.no_grad():
    ref=Q.hidden(w,ids)[mask]; t=time.time()
    for n,f in P.items():
        q=dict(w); big=0
        for k,x in g.items(): e=f(int(k.split(".")[2]),k); q[k]=int8(w[k]) if e else x; big+=x.numel()*e
        print(f"8 bits for {n:16s} +{big/2e6:5.1f} MB: KL %.4f, same top token %.4f"%Q.kl(ref,Q.hidden(q,ids)[mask],E),f"{time.time()-t:.0f}s",flush=True)
