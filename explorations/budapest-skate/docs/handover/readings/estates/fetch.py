"""Loads the small pictures of the estates (shares the queue of the other reading, one picture a second for both) and draws sheets of eight, one estate after the other."""
import json, pathlib, sys, time
sys.path.insert(0,'/home/user/claude-sandbox/explorations/budapest-skate/pipeline/facades_ref'); import commons as C
from PIL import Image, ImageDraw, ImageFont
B=pathlib.Path('/tmp/claude-0/s/116568036333/scratchpad/v6/estates'); C.CACHE=B.parent/'read'/'pics'; W,TOP=480,34
L=json.load(open(B/'list.json')); font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',13); (B/'sheets').mkdir(exist_ok=True)
for o in L:
    for s in range(0,len(o['photos']),8):
        out=B/'sheets'/f"{o['estate']:02d}_{s//8}.jpg"
        if out.exists(): continue
        im=Image.new('RGB',(4*W,2*(W+TOP)),'white'); d=ImageDraw.Draw(im)
        for c,(y,t,e,n,lic,au) in enumerate(o['photos'][s:s+8]):
            x0,y0=c%4*W,c//4*(W+TOP); d.text((x0+3,y0+1),f"estate {o['estate']} photo {s+c}  {y}\n{t[:58]}",fill='black',font=font)
            try: p=C.fetch(t,500)
            except Exception as err: p=None; print('failed',t,str(err)[:80],flush=True)
            if p: q=Image.open(p).convert('RGB'); q.thumbnail((W-4,W-2)); im.paste(q,(x0+2,y0+TOP))
        im.save(str(out)+'.tmp','JPEG',quality=88); pathlib.Path(str(out)+'.tmp').rename(out); print(time.strftime('%H:%M:%S'),out.name,flush=True)
