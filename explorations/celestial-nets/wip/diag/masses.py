"""Trained masses of the writer runs (pilots and the stopped main run)."""
import json, sys, torch
D = "/tmp/claude-0/s/090941981747/scratchpad/dev/results/"
for n in sys.argv[1:]:
    c = json.load(open(f"{D}{n}/config.json"))
    sd = torch.load(f"{D}{n}/ckpt.pt", weights_only=False)
    step = sd["step"]
    sd = sd["modules"]["machine"]
    M, H, K = sd["log_M"].exp(), sd["log_Hm"].exp(), sd["log_kappa"].exp()
    # expected mass of a window: 16 slots, each the mean over characters of its 8 body masses
    window = M.sum(-1).mean(-1).sum() if M.dim() == 3 else float("nan")
    print(n, {k: c.get(k) for k in ("eps", "dt", "sim_steps")}, "step", step, "| slot mass max %.3g median %.3g |" % (M.max(), M.median()),
          "hidden max %.3g | window+hidden mass %.3g | kappa %.3g" % (H.max(), window + H.sum(), K))
