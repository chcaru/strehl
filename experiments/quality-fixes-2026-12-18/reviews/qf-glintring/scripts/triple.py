"""python triple.py <subject> OUT.png x,y;x,y;...  [size]   finished pictures, no change of light: default | ring | the glint's own plane, at x4 and at native size beside."""
import json,sys,numpy as np,tifffile
from PIL import Image,ImageDraw
n,out,at=sys.argv[1:4]; k=int(sys.argv[4]) if len(sys.argv)>4 else 48
s=json.load(open('subjects.json'))[n]; P='G:/strehl-work/qf-review-glintring/paste/%s-plane.tif'%n
M=[tifffile.memmap(p) for p in (s['dev']%'default',s['dev']%'ring',P)]
at=[tuple(int(v) for v in q.split(',')) for q in at.split(';')]; h=4*k+4
im=Image.new('RGB',(3*h+3*(k+4)+8,len(at)*h),(110,110,110))
for r,(x,y) in enumerate(at):
    for c,m in enumerate(M):
        t=Image.fromarray((np.array(m[y-k//2:y+k//2,x-k//2:x+k//2,:3])>>8).astype(np.uint8)); im.paste(t.resize((4*k,4*k),0),(c*h,r*h)); im.paste(t,(3*h+8+c*(k+4),r*h))
im.save(out)
