"""Check src/lm.py against the training code's exported reference: for every prompt, the state after
the prompt and the 300-character greedy continuation must be reproduced exactly.
Usage: .venv/bin/python tests/lm_check.py data/runs/best_N128_F64"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
from lm import LM

if __name__ == '__main__':
    m = LM(sys.argv[1] if len(sys.argv) > 1 else 'data/runs/best_N128_F64')
    T = m.theta + (m.W == -1).sum(1)
    print('N = %d, F = %d, R = %d; hardware thresholds T in [%d, %d]' % (m.N, m.F, m.R, T.min(), T.max()))
    ok = 1 <= T.min() and T.max() <= m.F
    for prompt, x, cont in m.prompts:
        same_state = np.array_equal(m.state_after(prompt), x)
        same_text = m.generate(x, len(cont)) == cont
        ok &= same_state and same_text
        print('%-38r state %s, continuation (%d chars) %s' % (prompt, same_state, len(cont), same_text))
    print('ALL OK' if ok else 'MISMATCH')
    sys.exit(0 if ok else 1)
