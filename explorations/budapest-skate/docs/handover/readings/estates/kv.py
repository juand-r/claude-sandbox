"""KartaView photographs in the housing estates (CC BY-SA 4.0, for looking only).  At most BUDGET requests an hour for all of us, each written into kv/requests.log.
kv.py ask <n>    asks for up to n more estates, answers in kv_<group>.json"""
import collections, json, os, pickle, sys, time
import numpy as np, requests, shapely
from shapely import STRtree
sys.path.insert(0,'/home/user/claude-sandbox/explorations/budapest-skate/pipeline'); import common
B='/tmp/claude-0/s/116568036333/scratchpad/v6/'; LOG=B+'kv/requests.log'; BUDGET=90; RADIUS=260
def asked():
    now=time.time(); return sum(now-float(l.split()[0])<3600 for l in open(LOG)) if os.path.exists(LOG) else 0
def ask(lat,lon,radius,page=1,who='estates'):
    if asked()>=BUDGET: raise SystemExit('the budget of this hour is used up')
    time.sleep(2.0)
    with open(LOG,'a') as f: f.write(f'{time.time():.0f} {who} {lat:.5f} {lon:.5f} {radius}\n')
    r=requests.get('https://api.kartaview.org/2.0/photo/',params=dict(lat=f'{lat:.6f}',lng=f'{lon:.6f}',radius=radius,itemsPerPage=150,page=page),headers={'User-Agent':common.USER_AGENT},timeout=60)
    print(r.status_code,len(r.content),r.headers.get('content-type')); r.raise_for_status(); return r.json()
if __name__=='__main__':
    L=json.load(open(B+'estates/cand.json')); P=pickle.load(open(B+'orto/polys.pkl','rb')); g=np.array(P['geom'],object); style=np.array(P['style']); pan=np.flatnonzero((style=='panel')&(shapely.area(g)>120)); c=shapely.centroid(g[pan]); xy=np.stack([shapely.get_x(c),shapely.get_y(c)],1)
    n=0
    for o in L:
        if o['pieces']<8: continue
        d=np.hypot(*(xy-o['at']).T); near=xy[d<1400]
        # the middle of the densest part of the estate first, then other parts
        for k in range(1 if o['pieces']<60 else 3):
            f=f"{B}estates/kv_{o['group']}_{k}.json"
            if len(near)==0: break
            cnt=(np.hypot(*(near[:,None]-near[None]).transpose(2,0,1))<RADIUS).sum(1); m=near[cnt.argmax()]; near=near[np.hypot(*(near-m).T)>1.5*RADIUS]
            if os.path.exists(f): continue
            if n>=int(sys.argv[2]): raise SystemExit
            lon,lat=common.to_lonlat(*m); a=ask(lat,lon,RADIUS); n+=1; q=(a.get('result') or {}).get('data') or []; json.dump(dict(estate=o['group'],quarter=o['quarter'],at=[float(v) for v in m],data=q),open(f,'w')); print(o['quarter'],o['pieces'],k,len(q),'photographs',collections.Counter((x.get('shotDate') or '?')[:4] for x in q).most_common(6),flush=True)
