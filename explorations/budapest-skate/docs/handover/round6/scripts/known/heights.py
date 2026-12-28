"""heights.py <id> ...: all measured or modelled heights of a building of the map"""
import sys, pickle, numpy as np; sys.path.insert(0,'.')
import buildings_osm
C=buildings_osm.CACHE
g=pickle.load(open(C/"geom.pkl","rb")); a=np.load(C/"sources.npz"); l=np.load(C/"laser.npz")
for i,x in enumerate(g):
    if x["id"].split("/")[0] in sys.argv[1:]:
        print(x["id"], round(x["poly"].area) if "poly" in x else "", {k: round(float(a[k][i]),1) for k in ("ua_mean","ua_p50","ua_max","glo_mean","glo_max","wsf","eub_h","eub_f","bfp_h","gba_h")}, "laser", {k: round(float(l[k][i]),1) for k in ("h10","h50","h90","n","good")})
