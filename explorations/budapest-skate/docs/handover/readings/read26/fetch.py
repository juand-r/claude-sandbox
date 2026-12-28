"""Pictures and sheets of the houses in list.json, eight photographs on a sheet: sheets/6_<nnn>.jpg"""
import json, pathlib, sys, time
sys.path.insert(0,'/home/user/claude-sandbox/explorations/budapest-skate/pipeline/facades_ref'); import commons as C
from PIL import Image, ImageDraw, ImageFont
B=pathlib.Path('/tmp/claude-0/s/116568036333/scratchpad/v6/read26'); C.CACHE=B.parent/'read'/'pics'; W,TOP=480,20; L=json.load(open(B/'list.json')); (B/'sheets').mkdir(exist_ok=True); font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',14)
order=sorted(range(len(L)),key=lambda i:(not L[i]['old_year'],L[i]['address'])); plan=[]; sh=[]
for i in order:
    if len(sh)+len(L[i]['photos'])>8: plan.append(sh); sh=[]
    sh+=[(i,j) for j in range(len(L[i]['photos']))]
plan.append(sh); json.dump(plan,open(B/'plan.json','w')); print(len(plan),'sheets',flush=True)
for s,sh in enumerate(plan):
    out=B/'sheets'/f'6_{s:03d}.jpg'
    if out.exists(): continue
    im=Image.new('RGB',(4*W,2*(W+TOP)),'white'); d=ImageDraw.Draw(im)
    for c,(i,j) in enumerate(sh):
        o=L[i]; t,y=o['photos'][j]; x0,y0=c%4*W,c//4*(W+TOP); ab='abcd'[j] if len(o['photos'])>1 else ''
        d.text((x0+3,y0+2),f"{i}{ab}  {o['address'][:30]}  {y}  map: {o['levels'] or '-'} fl.{'' if o['front'] else ' NEAR'}",fill='black',font=font)
        try: p=C.fetch(t,500)
        except Exception as e: p=None; print('failed',t,str(e)[:80],flush=True)
        if p: q=Image.open(p).convert('RGB'); q.thumbnail((W-4,W-2)); im.paste(q,(x0+2,y0+TOP))
        else: d.text((x0+40,y0+200),'no picture',fill='red',font=font)
    im.save(str(out)+'.tmp','JPEG',quality=88); pathlib.Path(str(out)+'.tmp').rename(out); print(time.strftime('%H:%M:%S'),out.name,flush=True)
