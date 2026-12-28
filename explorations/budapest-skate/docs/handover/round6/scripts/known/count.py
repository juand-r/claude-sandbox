"""Triangles by function of a landmark script:  count.py <key> [lod]   (run inside pipeline/)"""
import importlib, sys, collections, inspect
sys.path.insert(0, '.')
from kit.kit import Kit, MIN_SIZE
key = sys.argv[1]; lod = int(sys.argv[2]) if len(sys.argv) > 2 else 0
m = importlib.import_module(f"landmarks.{key}")
k = Kit(lod)
tot = collections.Counter(); deep = collections.Counter()
real = k.mesh
def mesh(v, f, *a, **kw):
    n = len(f)
    st = inspect.stack(0)
    names = [s.function for s in st[1:] if s.function not in ('mesh', 'face', 'box', 'lathe', 'prism', 'flat', 'sweep', 'relief', 'block', 'strip', '_reveal', 'plane', '<module>', '<listcomp>', '__exit__', '__enter__')]
    names = names[:names.index('build')] if 'build' in names else names
    if names:
        tot[names[0]] += n; deep[' < '.join(names[:3])] += n
    else:
        tot['build'] += n
    return real(v, f, *a, **kw)
k.mesh = mesh
from landmarks import shared_known_city as v
m.build(k)
print(sum(tot.values()))
for a, b in tot.most_common(18): print(f"{b:7d} {a}")
print('--')
for a, b in deep.most_common(22): print(f"{b:7d} {a}")
