"""compare.py <old release> <new release> <out.txt>: files that are new, changed or gone, by their contents."""
import sys, os, hashlib
old, new, out = sys.argv[1:4]
def files(root):
    r = {}
    for d, _, fs in os.walk(root):
        for f in fs: p = os.path.join(d, f); r[os.path.relpath(p, root)] = p
    return r
def digest(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
a, b = files(old), files(new)
added = sorted(set(b) - set(a)); gone = sorted(set(a) - set(b)); changed = sorted(f for f in set(a) & set(b) if os.path.getsize(a[f]) != os.path.getsize(b[f]) or digest(a[f]) != digest(b[f]))
with open(out, 'w') as h:
    for word, l in (('new', added), ('changed', changed), ('gone', gone)):
        for f in l: h.write(f'{word}\t{f}\t{os.path.getsize((b if word != "gone" else a)[f])}\n')
print(f'{len(a)} files before, {len(b)} now: {len(added)} new, {len(changed)} changed, {len(gone)} gone, {len(set(a) & set(b)) - len(changed)} the same; {sum(os.path.getsize(b[f]) for f in added + changed) / 1e6:.2f} MB to send')
print('data that differ:', [f for f in added + changed + gone if f.startswith('data/')])
