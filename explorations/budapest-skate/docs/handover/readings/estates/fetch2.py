"""Loads the pictures of list.json (Commons: small thumbnails in the shared queue of about one a second; KartaView: the large thumbnail of its own network, one every 1.2 seconds) and draws sheets of six, one estate after the other.   fetch2.py commons | kartaview | sheets"""
import json, pathlib, sys, time
import requests
sys.path.insert(0,'/home/user/claude-sandbox/explorations/budapest-skate/pipeline'); import common
sys.path.insert(0,'/home/user/claude-sandbox/explorations/budapest-skate/pipeline/facades_ref'); import commons as C
from PIL import Image, ImageDraw, ImageFont
B=pathlib.Path('/tmp/claude-0/s/116568036333/scratchpad/v6/estates'); C.CACHE=B.parent/'read'/'pics'; KV=B/'kvpics'; KV.mkdir(exist_ok=True)
L=json.load(open(B/'list.json')); W,TOP=640,34
def path(p): return KV/(p['title'].split()[1]+'.jpg')
def kartaview():
    s=requests.Session(); s.headers['User-Agent']=common.USER_AGENT; bad=0
    for o in L:
        for p in o['photos']:
            if p['source']!='kartaview' or path(p).exists(): continue
            time.sleep(1.2); r=s.get(p['url'],timeout=60)
            if r.status_code!=200 or not r.headers.get('content-type','').startswith('image/'):
                bad+=1; print('failed',p['title'],r.status_code,r.headers.get('content-type'),r.text[:80] if 'text' in r.headers.get('content-type','') else '',flush=True)
                if bad>4: raise SystemExit('stopped: too many refusals')
                continue
            path(p).write_bytes(r.content)
        print(time.strftime('%H:%M:%S'),'kartaview',o['estate'],o['quarter'],flush=True)
def commons():
    for o in L:
        for p in o['photos']:
            if p['source']=='commons':
                try: C.fetch(p['title'],960)
                except Exception as e: print('failed',p['title'],str(e)[:90],flush=True)
        print(time.strftime('%H:%M:%S'),'commons',o['estate'],o['quarter'],flush=True)
def sheets():
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',14); (B/'sheets2').mkdir(exist_ok=True); missing=0
    for o in L:
        for s in range(0,len(o['photos']),6):
            im=Image.new('RGB',(3*W,2*(480+TOP)),'white'); d=ImageDraw.Draw(im)
            for c,p in enumerate(o['photos'][s:s+6]):
                x0,y0=c%3*W,c//3*(480+TOP); h=f"  looks {p['heading']} deg" if 'heading' in p else ''
                d.text((x0+3,y0+1),f"estate {o['estate']} {o['quarter']}  photo {s+c}  {p['year']}  at {p['at'][0]},{p['at'][1]}{h}\n{p['title'][:72]}",fill='black',font=font)
                f=path(p) if p['source']=='kartaview' else C.fetch(p['title'],960)
                if not pathlib.Path(f).exists(): missing+=1; continue
                q=Image.open(f).convert('RGB'); q.thumbnail((W-4,478)); im.paste(q,(x0+2,y0+TOP))
            im.save(B/'sheets2'/f"{o['estate']:02d}_{s//6}.jpg",'JPEG',quality=88)
    print('sheets',len(list((B/'sheets2').glob('*.jpg'))),'missing',missing)
globals()[sys.argv[1]]()
