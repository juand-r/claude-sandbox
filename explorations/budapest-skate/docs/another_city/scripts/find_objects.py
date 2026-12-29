"""Things of the packed tables whose name matches.   cd <game>/pipeline; <venv>/bin/python ../docs/another_city/scripts/find_objects.py "gerbeaud"   (needs BUILD/objects.pkl)"""
import pickle, sys, numpy as np
sys.path.insert(0,'.')
import packlib as P
o = P.load("objects.pkl")
print({k: (v.dtype.names if hasattr(v,'dtype') else type(v)) for k, v in o.items()})
import re
pat = re.compile(sys.argv[1], re.I)
for k, v in o.items():
    if hasattr(v, 'dtype') and v.dtype.names and 'name' in v.dtype.names:
        for r in v:
            if pat.search(str(r['name'])): print(k, dict(zip(v.dtype.names, r.tolist())))
