"""Check that the grouped assembly (ROM loops filled in separate small simulations) gives exactly the
same pattern as the plain assembly (one simulation with every injection).
Usage: .venv/bin/python tests/assembly_check.py N F [seed]"""
import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
from compiler import Compiled
from hl import from_pattern
from machine_check import random_net

if __name__ == '__main__':
    N, F = int(sys.argv[1]), int(sys.argv[2])
    seed = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    W, theta, rng = random_net(N, seed, F)
    C = Compiled(W, theta, lambda m: rng.integers(0, 2, size=(m, N)))
    a = C.assemble(method='plain')
    b = C.assemble(method='groups')
    same = from_pattern(a) == from_pattern(b)
    print('N = %d, F = %d: plain and grouped assembly identical: %s' % (N, F, same))
    sys.exit(0 if same else 1)
