"""loads everything once; run(module) -> style, period, use by id"""
import sys,json,collections,importlib
sys.path.insert(0,'/home/user/claude-sandbox/.claude/worktrees/wf_4a14570f-664-4/explorations/budapest-skate/pipeline')
import numpy as np, facade_rules as R, buildings_geom as G, buildings_shape as SH, buildings_guess as GU, buildings_sources as SR, buildings_style as BS, lab
pieces,shape,sources,guess=G.load(),SH.load(),SR.load(),GU.load()
names=np.array([q['name'] for q in SH.quarters()]+[''])[shape['quarter']]
ids=[p['parent'] for p in pieces]
first={}
for k,i in enumerate(ids):
    if i not in first or shape['area'][k]>shape['area'][first[i]]: first[i]=k
seen={i:(s['style'],s['cls'] if 'cls' in s else None) for i,s in R.seen_houses().items()}
test=lab.labels('lab0.txt'); dev=lab.labels('lab1.txt')
def at(i):
    k=first.get(i)
    if k is None:
        m=[first[j] for j in i.split('/') if j in first]
        if not m: return None
        k=max(m,key=lambda k:shape['area'][k])
    return k
