"""Final list for the readers of the estates: photographs of Commons that show whole blocks, and KartaView pictures that look at a block.  -> list.json   (each: year, title or number, east, north, licence, maker, address of the picture)"""
import collections, glob, json, pickle, re, sys
import numpy as np, shapely
from shapely import STRtree
sys.path.insert(0,'/home/user/claude-sandbox/explorations/budapest-skate/pipeline'); import common
B='/tmp/claude-0/s/116568036333/scratchpad/v6/'; MOST=20
P=pickle.load(open(B+'orto/polys.pkl','rb')); g=np.array(P['geom'],object); style=np.array(P['style']); area=shapely.area(g); T=STRtree(g)
C=re.compile(r"\d+.*[, ](N|S|O|W|NO|NW|SO|SW|E|NE|SE|Mitte|Westflügel|Ostflügel)[, ]|plattenbau|lakótelep|wohnsiedlung|hochhaus|emeletes|toronyház|housing estate|tower|aussicht|views? |látkép|\bvon .*(straße|strasse|brücke)|légi",re.I); NO=re.compile(r"halt|linie|busz|\bbus|suzuki|opel|ford|posta|spar|magis|januar|kukori|pom pom|wunder|lukr|renov|felúj|brücke, 20|demo|plébán|kirche|templom|kerékpár|elhagy",re.I)
def blocks_seen(x,y,heading):
    """Pieces of panel blocks in front of the camera: (distance, direction off the axis)"""
    out=[]
    for i in T.query(shapely.Point(x,y),predicate='dwithin',distance=110):
        if style[i]!='panel' or area[i]<120: continue
        q=shapely.shortest_line(shapely.Point(x,y),g[i]).coords[1]; d=np.hypot(q[0]-x,q[1]-y)
        if d<9: continue
        a=np.degrees(np.arctan2(q[0]-x,q[1]-y)); off=abs((a-heading+180)%360-180) if heading is not None else 25
        c=g[i].centroid; a2=np.degrees(np.arctan2(c.x-x,c.y-y)); off=min(off,abs((a2-heading+180)%360-180)) if heading is not None else 25
        if off<38: out.append((d,off,int(i)))
    return out
pan=np.flatnonzero((style=='panel')&(area>120)); blobs=list(shapely.get_parts(shapely.union_all(shapely.buffer(g[pan],45)))); TB=STRtree(blobs)
pool=collections.defaultdict(list); ids=set()
for f in sorted(glob.glob(f"{B}estates/kv_*_?.json")):
    for d in json.load(open(f))['data']:
        y=int((d.get('shotDate') or d.get('dateAdded') or '0')[:4])
        if d['id'] in ids or y<2015 or d['projection']!='PLANE' or not d.get('imageLthUrl'): continue
        ids.add(d['id']); x,n=common.to_local(float(d['lng']),float(d['lat'])); hd=float(d['heading']) or None; s=blocks_seen(x,n,hd)
        if s: near,_,i=min(s); pool[int(TB.query(g[i].centroid,predicate='within')[0])].append((-(y>=2020),abs(near-40)/40-0.15*len(s)-0.05*(y-2015)+(0.4 if hd is None else 0),y,d,x,n))
print(len(ids),'pictures of KartaView,',sum(map(len,pool.values())),'look at a block, in',len(pool),'groups')
old={o['group']:o for o in json.load(open(B+'estates/cand.json'))}; out=[]
for gr,o in sorted(old.items(),key=lambda kv:-kv[1]['pieces']):
    if o['pieces']<8: continue
    pick=[]
    for y,t,x,n,h in o['photos']:
        if NO.search(t) or not (h or C.search(t)): continue
        if sum(np.hypot(x-p['at'][0],n-p['at'][1])<30 for p in pick)>=2: continue
        pick.append(dict(year=y,title=t,at=[x,n],source='commons',house=h))
        if len(pick)>=MOST*0.6: break
    kv=pool.get(gr,[])
    kv.sort(key=lambda q:q[:2])
    for _,_,y,d,x,n in kv:
        if len(pick)>=MOST: break
        if any(np.hypot(x-p['at'][0],n-p['at'][1])<35 for p in pick): continue
        pick.append(dict(year=y,title='KartaView '+d['id'],at=[round(x),round(n)],heading=round(float(d['heading'])),source='kartaview',url=d['imageLthUrl']))
    print(o['quarter'],o['pieces'],'commons',sum(p['source']=='commons' for p in pick),'kartaview',sum(p['source']=='kartaview' for p in pick),'of',len(kv))
    if pick: out.append(dict(estate=len(out),group=gr,quarter=o['quarter'],at=o['at'],pieces=o['pieces'],photos=pick))
json.dump(out,open(B+'estates/list.json','w'),ensure_ascii=False); print(len(out),'estates',sum(len(o['photos']) for o in out),'photographs')
