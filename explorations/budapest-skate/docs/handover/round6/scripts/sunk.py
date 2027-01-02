# ground beside the Danube that lies lower than its water: pits at the bank.  sunk.py <pack folder>
import sys, pathlib; sys.path.insert(0,"/home/user/claude-sandbox/explorations/budapest-skate/pipeline")
import numpy as np, packlib as P, shapely
from sklearn.cluster import DBSCAN
t=P.Terrain(); name={v:k for k,v in P.GROUND_CODE.items()}; W=P.GROUND_CODE["water"]; pts=[]
for f in sorted((pathlib.Path(sys.argv[1])/"ground").glob("r_*.npz")):
    rx,rn=map(int,f.stem[2:].split("_")); z=np.load(f); v=z["gv"].astype(int)
    if not len(v): continue
    c=(v[:,4]&0xffff); cls,kind=c&255,c>>8; ok=(cls!=W)&((kind&3)==0)&((kind&4)==0)
    gi,T=z["gi"].astype(int),z["tiles"]
    for a,n,i,m in T:
        tri=gi[i:i+m].reshape(-1,3)+a; tri=tri[ok[tri].all(1)]
        if not len(tri): continue
        e=(v[tri,0]*P.XY_UNIT+(rx+.5)*P.REGION).mean(1); nn=((rn+.5)*P.REGION-v[tri,1]*P.XY_UNIT).mean(1); y=(v[tri,2]&0xffff).mean(1)*P.Y_UNIT
        w=t.water_level(e,nn); near=t._sample(t._to_water,e,nn)*t.STEP; s=np.flatnonzero(np.isfinite(w)&(near<6)&(y<w-0.25))
        if not len(s): continue
        p=np.stack([v[tri[s],0],v[tri[s],1]],-1)*P.XY_UNIT; u,x=p[:,1]-p[:,0],p[:,2]-p[:,0]; ar=abs(u[:,0]*x[:,1]-u[:,1]*x[:,0])/2
        for k,q in enumerate(s): pts.append((e[q],nn[q],y[q],w[q],ar[k],cls[tri[q,0]],t.river(e[q],nn[q])))
A=np.array(pts); print(len(A),"triangles, %.0f m2"%A[:,4].sum())
lab=DBSCAN(12,min_samples=1).fit_predict(A[:,:2])
rows=[]
for l in range(lab.max()+1):
    a=A[lab==l]; i=np.argmin(a[:,2]-a[:,3]); rows.append((a[:,4].sum(),a[i,0],-a[i,1],a[i,2]-a[i,3],a[i,3],{name[int(c)]:round(float(a[a[:,5]==c,4].sum())) for c in np.unique(a[:,5])},a[:,6].min()))
for r in sorted(rows,key=lambda r:-r[0])[:60]: print(("DANUBE " if r[6]<12 else "")+"%.0f m2 at %.0f,%.0f  deepest %.2f m under the water (%.2f)  %s"%r[:6])
