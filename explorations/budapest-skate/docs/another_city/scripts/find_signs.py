"""All packed signs whose text matches: place, direction, width, form.   cd <game>/pipeline; <venv>/bin/python ../docs/another_city/scripts/find_signs.py "memories"   (after pack_names.py)"""
import sys, re, glob, numpy as np
sys.path.insert(0,'.')
import pack_names as N, packlib as P, names_rules as R
FORMS = "PANEL LIGHTBOX LETTERS WOOD AWNING VALANCE BLADE CROSS PLATE STREET NUMBER STOP".split()
w = {i: t for t, i in N.words().items()}; pat = re.compile(sys.argv[1], re.I)
for f in sorted(glob.glob(str(P.PACK / 'names' / 'r_*.npz'))):
    rx, rn = [int(v) for v in f.split('/')[-1][2:-4].split('_')]
    a = np.load(f)['nm'].astype(np.int64) & 65535
    for r in a:
        t = w[int(r[8])] if len(r) == 14 else ''
        if pat.search(t):
            x = (r[0] ^ 32768) - 32768; z = (r[1] ^ 32768) - 32768
            e = (rx + .5) * 1024 + x * P.XY_UNIT; n = (rn + .5) * 1024 - z * P.XY_UNIT
            print(f"e {e:.1f} n {n:.1f} (x {e:.1f} z {-n:.1f}) y {r[2]/100:.1f} dir {r[3]/65536*360:.0f} {FORMS[int(r[7]) & 15]} w {r[5]/100:.1f} h {r[6]/100:.1f} '{t}' sub '{w[int(r[9])]}'")
