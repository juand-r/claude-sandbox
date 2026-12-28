"""Candidates for the housing estates, before anybody has looked: (a) photographs whose title names a panel block of ours by street and number, (b) photographs taken in an estate whose title speaks of houses, streets or views.   choose2.py -> cand.json"""
import collections, json, pickle, re, sys
import numpy as np, shapely
from shapely import STRtree
sys.path.insert(0,'/home/user/claude-sandbox/explorations/budapest-skate/pipeline'); import common
B='/tmp/claude-0/s/116568036333/scratchpad/v6/'
src=open(B+'read/prepare.py').read(); exec('import re\n'+src[src.index('DETAIL ='):src.index('F = pickle.load')])
P=pickle.load(open(B+'orto/polys.pkl','rb')); g=np.array(P['geom'],object); ids=P['id']; style=np.array(P['style']); pan=np.flatnonzero((style=='panel')&(shapely.area(g)>120)); panel={ids[i] for i in pan}; row={ids[i]:i for i in pan}
blobs=list(shapely.get_parts(shapely.union_all(shapely.buffer(g[pan],45)))); T=STRtree(blobs); cen=shapely.centroid(g[pan]); n=collections.Counter(int(k) for k in T.query(cen,predicate='within')[1])
import buildings_shape; Q=[(q['name'],q['geom']) for q in buildings_shape.quarters()]
quarter=lambda p: ([a for a,h in Q if h.contains(p)] or ['?'])[-1]
c=pickle.load(open(B+'read/cand.pkl','rb'))['cand']; out=collections.defaultdict(dict)
hs=[h for h in c if h in panel and c[h]]; print(len(hs),'panel blocks named by street and number, with',sum(len(c[h]) for h in hs),'photographs')
for h in hs:
    p=g[row[h]].centroid; b=int(T.query(p,predicate='within')[0])
    for t,(y,how) in c[h].items():
        if not DETAIL.search(t): out[b][t]=(y,round(p.x),round(p.y),h)
E=json.load(open(B+'orto/estates.json')); GOOD=re.compile(r"\d+.*\b(N|S|O|W|NO|NW|SO|SW|E|NE|SE)\b|platten|lakótelep|housing|siedlung|hochhaus|emelet|torony|turm|lakóház|building|épület|block|panel|\bvon\b|view|panor|látkép|légi|aerial|street|straße|strasse|utca|\bút\b|körút|tér\b|platz|ház\b|haus\b|house|sétány|promenade|sor\b",re.I)
src2=open(B+'estates/choose.py').read(); exec(src2[src2.index('BAD='):src2.index('W=lambda')])
for e in E:
    b=e['group']
    for y,t,x,nn,w,h,lic,au in e['photos']:
        if t not in out[b] and GOOD.search(t) and not DETAIL.search(t) and not BAD.search(t) and min(w or 0,h or 0)>=700 and t.lower().endswith(('.jpg','.jpeg')): out[b][t]=(y,x,nn,None)
L=[]
for b,v in sorted(out.items(),key=lambda kv:-n[kv[0]]):
    p=blobs[b].centroid; L.append(dict(group=b,pieces=n[b],quarter=quarter(p),at=[round(p.x),round(p.y)],photos=[[y,t,x,nn,h] for t,(y,x,nn,h) in sorted(v.items(),key=lambda kv:-kv[1][0])]))
print(len(L),'groups',sum(len(o['photos']) for o in L),'photographs'); print([(o['quarter'],o['pieces'],len(o['photos']),sum(q[4] is not None for q in o['photos'])) for o in L if o['pieces']>=8]); print('small groups:',sum(o['pieces']<8 for o in L),sum(len(o['photos']) for o in L if o['pieces']<8))
json.dump(L,open(B+'estates/cand.json','w'),ensure_ascii=False)
