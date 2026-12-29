from PIL import Image, ImageDraw
import glob,sys
f=sorted(sum((glob.glob(p) for p in sys.argv[3:]),[])); c=int(sys.argv[2]); w,h=1600//c,900//c; o=Image.new('RGB',(w*c,h*((len(f)+c-1)//c))); d=ImageDraw.Draw(o)
for i,p in enumerate(f): o.paste(Image.open(p).convert('RGB').resize((w,h)),(i%c*w,i//c*h)); d.text((i%c*w+5,i//c*h+3),'/'.join(p.split('/')[-2:]),fill=(255,0,0))
o.save(sys.argv[1])
