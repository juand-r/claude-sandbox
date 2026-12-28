"""The photographs that show blocks of the housing estates, newest first, at most 24 for each estate and spread over it.   choose.py -> list.json"""
import json, re, collections, numpy as np
B='/tmp/claude-0/s/116568036333/scratchpad/v6/'
src=open(B+'read/prepare.py').read(); exec('import re\n'+src[src.index('DETAIL ='):src.index('F = pickle.load')])
BAD=re.compile(r"plaque|emlék|statue|szobor|wooden|virág|flower|blume|bird|madár|\bcat\b|macska|dog|kutya|portrait|producer|webm|censorship|plenar|parlament|order|egypt|run 20|halloween|busz|\bbus|villamos|tatra|ganz|combino|ikarus|caf\b|siemens|trolley|troli|metro|metró|hév|station|állomás|pályaudvar|bahnhof|locomot|mozdony|train|vonat|map|térkép|museum|múzeum|church|templom|kirche|synagog|zsinagóga|interior|exhibition|kiállít|brunnen|grundwasser|well\b|fountain|szökőkút|signal|schild|sign\b|street sign|tábla|névtábla|gravestone|cemetery|temető|friedhof|graffiti|mural|wandgemälde|falfest|plan\b|logo|flag|book|jegyzet|notesz|kitüntet|medal|coin|stamp|bélyeg|award|díj|concert|festival|fesztivál|meeting|demonstr|election|választás|people|men\b|women|kids|child|team|csapat|football|foci|tennis|fitness|spielplatz|playground|játszó|bench|bank,|lamp|lámpa|utility|transformer|trafó|pylon|távvezeték|oszlop|boulder|rock|stone|kő\b|tree|fa\b|baum|bush|bokor|leaf|autumn|snow|sunset|naplemente|sky|cloud|moon|rainbow|aircraft|airplane|plane|\bship|hajó|boat|bridge|híd|ruin|római|roman|excavat|ásatás|kaszárnya|barrack|villa\b|kúria|mansion|kastély|castle|park\b|garden|kert",re.I)
W=lambda t: len(t)
out=[]; n=0
for g in json.load(open(B+'orto/estates.json')):
    seen=set(); c=[]
    for y,t,e,nn,w,h,lic,author in g['photos']:
        if t in seen: continue
        seen.add(t)
        if DETAIL.search(t) or BAD.search(t) or min(w or 0,h or 0)<700 or not t.lower().endswith(('.jpg','.jpeg')): continue
        c.append((y,t,e,nn,lic,author))
    pick=[]                                                       # newest first, but not three from one place
    for q in c:
        if sum(np.hypot(q[2]-p[2],q[3]-p[3])<40 for p in pick)>=2: continue
        pick.append(q)
        if len(pick)>=24: break
    n+=len(pick)
    if pick: out.append(dict(estate=len(out),quarter=g['quarter'],at=g['at'],pieces=g['pieces'],photos=pick))
    print(g['quarter'],g['pieces'],'pieces;',len(c),'usable of',len(seen),'; taken',len(pick),collections.Counter(p[0] for p in pick).most_common(4))
json.dump(out,open(B+'estates/list.json','w'),ensure_ascii=False); print(len(out),'estates',n,'photographs')
