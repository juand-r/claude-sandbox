"""Check web/parts/flight.js against orrery/flight.py: random systems, final state and echo.

  python web/verify_flight.py        # needs node
"""
import json
import subprocess
import sys
from pathlib import Path

import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from orrery.flight import fly

OPT = {"eps": 0.5, "dt": 0.1, "n_steps": 25}
RUN = """
const cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));
console.log(JSON.stringify(cases.map(c => {
  const opt = { eps: c.eps, dt: c.dt, steps: c.steps };
  const out = Gravity.fly(c.system, { ...opt, slopes: true });
  const e = Gravity.echo(c.system, out, c.gq, c.gv, opt);
  return { q: [...out.q], v: [...out.v], dq: [...e.dq], dv: [...e.dv], dm: [...e.dm], dsrc: [...e.dsrc] };
})));
"""


def main():
    torch.set_default_dtype(torch.float64)
    torch.set_num_threads(1)
    g = torch.Generator().manual_seed(0)
    cases, expected = [], []
    for n, big, n_src in [(6, 6, 0), (7, 3, 0), (7, 3, 4), (5, 0, 9), (8, 8, 5)]:
        q0, v0 = 1.5 * torch.randn(1, n, 3, generator=g), 0.3 * torch.randn(1, n, 3, generator=g)
        m = 0.02 + torch.rand(1, n, generator=g)
        src, msrc = torch.randn(1, n_src, 3, generator=g), torch.rand(1, n_src, generator=g)
        leaves = [t.requires_grad_() for t in (q0, v0, m, msrc)]
        q, v = fly(q0, v0, m, *((src, msrc) if n_src else (None, None)), **OPT, n_massive=big, grad="autograd")
        gq, gv = torch.randn_like(q), torch.randn_like(v)
        grads = torch.autograd.grad((q * gq).sum() + (v * gv).sum(), leaves, allow_unused=True)
        flat = lambda t: t.detach().flatten().tolist()
        cases.append({"system": {"n": n, "big": big, "np": n_src, "q": flat(q0), "v": flat(v0), "m": flat(m),
                                 "src": flat(src), "msrc": flat(msrc)},
                      "gq": flat(gq), "gv": flat(gv), "eps": OPT["eps"], "dt": OPT["dt"], "steps": OPT["n_steps"]})
        expected.append([q, v, *(torch.zeros_like(l) if x is None else x for x, l in zip(grads, leaves))])
    script = (HERE / "parts" / "flight.js").read_text() + RUN
    out = json.loads(subprocess.run(["node", "-e", script], input=json.dumps(cases), text=True, capture_output=True,
                                    check=True).stdout)
    for c, got, want in zip(cases, out, expected):
        s = c["system"]
        for name, w in zip(("q", "v", "dq", "dv", "dm", "dsrc"), want):
            if w.numel() == 0:
                continue
            error = (torch.tensor(got[name]) - w.flatten()).abs().max().item()
            limit = 1e-11 if name in "qv" else 3e-5
            assert error < limit, (name, error)
            print(f"n={s['n']} big={s['big']} sources={s['np']}  {name:5s} max error {error:.1e}")
    print("flight.js agrees with orrery/flight.py")


if __name__ == "__main__":
    main()
