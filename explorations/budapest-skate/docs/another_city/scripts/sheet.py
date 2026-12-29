"""Several pictures on one sheet with their names.   PY sheet.py <folder> <out.png> <columns> <name without .png> ...   (needs Pillow; all pictures must have the size of the first)"""
import sys
from PIL import Image, ImageDraw
d,out,cols,*n=sys.argv[1:]; cols=int(cols); a=[Image.open(f'{d}/{x}.png').convert('RGB') for x in n]; w,h=a[0].size; o=Image.new('RGB',(w*cols,h*((len(a)+cols-1)//cols))); g=ImageDraw.Draw(o)
for i,x in enumerate(a): o.paste(x,(w*(i%cols),h*(i//cols))); g.text((w*(i%cols)+6,h*(i//cols)+4),n[i],fill=(255,0,0))
o.save(out)
