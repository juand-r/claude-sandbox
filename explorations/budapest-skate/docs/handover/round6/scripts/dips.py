# places where the bank itself is lower than the water it holds: corners of the ground (not the water) on the outline of the Danube, lakes and ponds.  dips.py <pack folder> [part parts]
import sys, pathlib; sys.path.insert(0,"/home/user/claude-sandbox/explorations/budapest-skate/pipeline")
import numpy as np, packlib as P
from scipy.spatial import cKDTree
from sklearn.cluster import DBSCAN
t=P.Terrain(); name={v:k for k,v in P.GROUND_CODE.items()}; W=P.GROUND_CODE["water"]; out=[]
for f in sorted((pathlib.Path(sys.argv[1])/"ground").glob("r_*.npz")):
    rx,rn=map(int,f.stem[2:].split("_")); z=np.load(f); v=z["gv"].astype(int)
    if not len(v): continue
    c=v[:,4]&0xffff; cls,kind=c&255,c>>8; X=np.column_stack([v[:,0]*P.XY_UNIT+(rx+.5)*P.REGION,-((rn+.5)*P.REGION-v[:,1]*P.XY_UNIT)]); y=(v[:,2]&0xffff)*P.Y_UNIT
    w=np.flatnonzero((cls==W)&(kind==0)); g=np.flatnonzero((cls!=W)&((kind&7)==0))
    if not len(w) or not len(g): continue
    d,i=cKDTree(X[w]).query(X[g],distance_upper_bound=0.9); k=np.flatnonzero(np.isfinite(d)); low=y[w[i[k]]]-y[g[k]]; s=k[low>0.2]
    for q,l in zip(s,low[low>0.2]): out.append((*X[g[q]],y[g[q]],l,cls[g[q]]))
A=np.array(out); print(len(A),"corners"); lab=DBSCAN(15,min_samples=1).fit_predict(A[:,:2]); r=[]
for l in range(lab.max()+1):
    a=A[lab==l]; m=a[np.argmax(a[:,3])]; r.append((np.ptp(a[:,0])+np.ptp(a[:,1]),len(a),m,sorted({name[int(c)] for c in a[:,4]}),float(t.river(m[0],-m[1]))))
for l,n,m,c,d in sorted(r,key=lambda r:-r[0])[:70]: print("%5.0f m long, %3d corners, %.2f m too low at %.0f,%.0f  %s %s"%(l,n,m[3],m[0],m[1],"DANUBE" if d<12 else "",c))
