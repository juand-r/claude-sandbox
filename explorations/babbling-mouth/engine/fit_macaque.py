"""Where the three size factors of the macaque in page/settings.json come from.

Three size factors of the human-shaped throat and one posture are fitted to one published shape: one video frame of one male long-tailed macaque with its mouth open
(Fitch, de Boer, Mathur and Ghazanfar 2016, Science Advances 2, e1600723, figure 1C, CC BY-NC 4.0), which I digitised from the figure. The file is not in the
repository. Its columns: section, distance from the folds in cm, length in cm, area in cm2. The short throat is favoured by the fit but not pinned down by it.
Tongue, lips, range of movement and voice of a macaque are not in the paper; here they are human-shaped or invented.
usage: fit_macaque.py AREAS.csv"""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cma
import numpy as np
import voice as v
rows=[r for r in csv.reader(open(sys.argv[1])) if r and r[0].strip().isdigit()]
x=np.array([float(r[1]) for r in rows]); A=np.array([float(r[3]) for r in rows]); L=x[-1]+.3387; print('measured length %.2f cm'%L)
X=np.linspace(.1,.98,40)
tgt=np.interp(X*L,x+.169,A)
def shape(p):
    an=dict(pharynx=float(p[0]),oral=float(p[1]),depth=float(p[2])); art=np.zeros(11); art[:8]=np.clip(p[3:11],0,1); art[9]=np.clip(p[11],0,1); G=v.geometry(art,v.adult().copy(**an)); return G[0],G[1]
def cost(p):
    a,d=shape(p); c=np.cumsum(d)-d/2; T=d.sum(); y=np.interp(X*T,c,a); return np.abs(np.log((y+.05)/(tgt+.05))).mean()+3*abs(T-L)/L+10*np.maximum(0,np.abs(np.array(p[3:])-.5)-.5).sum()
best=(9,)
for seed in range(2):
    es=cma.CMAEvolutionStrategy([.45,.85,.7]+[.5]*9,.2,dict(popsize=14,verbose=-9,seed=seed+1,bounds=[[.25,.4,.3]+[0]*9,[1.2,1.2,1.3]+[1]*9]))
    for g in range(90):
        P=es.ask(); f=[cost(p) for p in P]; es.tell(P,f)
    if es.result.fbest<best[0]: best=(es.result.fbest,es.result.xbest)
p=best[1]; a,d=shape(p); print('fit error %.3f'%best[0],'pharynx %.2f oral %.2f depth %.2f'%tuple(p[:3]),'length %.2f'%d.sum(),'posture',np.round(p[3:],2)); c=np.cumsum(d)-d/2
print('measured',np.round(tgt[::4],2)); print('engine  ',np.round(np.interp(X*d.sum(),c,a)[::4],2))
rest=np.array([.25,.5,.5,.6,.42,.5,.35,.26,.3,.5,0]); an=v.adult().copy(pharynx=float(p[0]),oral=float(p[1]),depth=float(p[2])); print('length at rest posture %.2f cm; human adult %.2f'%(v.geometry(rest,an)[1].sum(),v.geometry(rest)[1].sum())); print('resonances open mouth',np.round(v.formants(a[None],d[None],k=3)))
