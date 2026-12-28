"""Houses that were read last week from a photograph of before 2016 or of an unknown year, with a photograph since 2016 that belongs to them.  -> list.json (same form as ../read/list.json)"""
import json, pickle, re, sys
B='/tmp/claude-0/s/116568036333/scratchpad/v6/'; src=open(B+'read/choose.py').read(); exec(src[:src.index("out = []; parts = 0")])
R='/home/user/budapest-raw/ref/facades/'; by={e['title']:e.get('date') for e in F.values()}; rows={}
for n in ('colours_list.json','colours_raw.json','land.json'):
    for r in json.load(open(R+n)): rows[r['osm']]=r['photo']
lines={l.split('|')[0]:l.rstrip('\n') for l in open('/home/user/claude-sandbox/explorations/budapest-skate/pipeline/facades_ref/seen_colours.txt',encoding='utf8') if l[:1] in 'wr'}
def y(t):
    m=re.findall(r'(?<!\d)(19\d\d|20[0-2]\d)(?!\d)',t)
    if m: return int(m[-1])
    d=by.get(t); return int(d[:4]) if d else None
inlist={o['id'] for o in json.load(open(B+'read/list.json'))}
cams=[(t,)+T.transform(*c) for t,c in cam.items()]; cx=np.array([c[1:] for c in cams]); out=[]; left=[]
for s in lines:
    yy=y(rows[s]) if s in rows else None
    if (yy and yy>=2016) or s in inlist: continue
    if s not in houses: left.append((s,yy,'not in the houses')); continue
    ts,ok=best(s) if s in cand else ([],False)
    ph=[[t,q] for _,t,q in ts]
    if not ph or not ok:
        if yy is None and not ph: left.append((s,yy,'no newer one')); continue
        # nearest pictures with a place, since 2016, no details
        p=houses[s]['geom'].centroid; d=np.hypot(*(cx-(p.x,p.y)).T)
        for i in np.argsort(d)[:60]:
            t=cams[i][0]; q=y(t) or 0
            if q>=2016 and d[i]<60 and not DETAIL.search(t) and [t,q] not in ph and len(ph)<4: ph.append([t,q])
    if not ph: left.append((s,yy,'no newer one')); continue
    p=houses[s]['geom'].centroid; a=houses[s]['addresses']; out.append(dict(id=s,photos=ph,front=ok,xy=[round(p.x,1),round(p.y,1)],address=' '.join(a[0]) if a else '?',levels=houses[s]['tags'].get('building:levels'),name=houses[s]['tags'].get('name'),old_photo=rows.get(s),old_year=yy))
print(len(out),'houses,',sum(len(o['photos']) for o in out),'pictures; from before 2016:',[(o['address'],o['photos'],o['front']) for o in out if o['old_year']]); print('left:',len(left),[l for l in left if l[1]])
json.dump(out,open('list.json','w'),ensure_ascii=False); json.dump(left,open('left.json','w'))
