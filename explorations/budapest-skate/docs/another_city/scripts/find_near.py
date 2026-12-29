"""Shops, addresses, doors and buildings round a point.   cd <game>/pipeline; <venv>/bin/python ../docs/another_city/scripts/find_near.py <east> <north> <metres>"""
import sys, numpy as np
sys.path.insert(0,'.')
import packlib as P
e0, n0, r = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
o, walls = P.load("objects.pkl"), P.load("walls.pkl"); bs = P.load("buildings.pkl"); codes = o['meta']['codes']
for k in ('shop','address','door'):
    a = o[k]; d = np.hypot(a['e']-e0, a['n']-n0)
    for i in np.argsort(d)[:60]:
        if d[i] > r: break
        x = a[i]; kind = codes.get(k,{}).get('kind',{}) if k!='address' else {}
        print(k, f"{d[i]:5.1f} m  e {x['e']:.1f} n {x['n']:.1f} dir {x['dir']:.0f}", x['building'], 'edge', x['edge'], f"along {x['along']:.1f}", (x['street'], x['number']) if k=='address' else (kind[x['kind']], x['name'], 'floor', x['floor'], 'plate', x['plate'], f"w {x['width']:.1f}") if k=='shop' else kind[x['kind']])
import shapely
print(type(bs), list(bs[0].keys())[:40] if isinstance(bs, list) else list(bs.keys())[:10])
