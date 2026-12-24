"""Blind sheets: 44 px of the finished picture at x4, default and ring shuffled over the sheets, the key kept in a file.
    python blind.py <subject> <squares json of the author's counter>      -> pic/blind-<subject>-<k>.png, pic/key-<subject>.json
Glints: 20 of the counter's squares in the default, 40 drawn from all others whose finished peak is over 60 of 255."""
import json, sys
import numpy as np, tifffile
from PIL import Image, ImageDraw
name,sq=sys.argv[1:3]
S=json.load(open('subjects.json'))[name]; z=np.load('G:/strehl-work/qf-review-glintring/sites-%s.npz'%name)
A={a:tifffile.memmap(S['dev']%a) for a in ('default','ring')}
rng=np.random.default_rng(77)
h=json.load(open(sq))['default']['list']; h=[(a[0],a[1]) for a in h]
pick=[h[i] for i in rng.permutation(len(h))[:20]]
rest=[(int(x),int(y)) for x,y,d in zip(z['x'],z['y'],z['drawn']) if d and all(abs(x-a)>8 or abs(y-b)>8 for a,b in h) and (np.array(A['default'][y-3:y+4,x-3:x+4]).max()>>8)>60 and 60<x<9440 and 60<y<6270]
pick2=[rest[i] for i in rng.permutation(len(rest))[:40]]
cells=[(x,y,a,k) for k,l in (('hit',pick),('other',pick2)) for x,y in l for a in A]
cells=[cells[i] for i in rng.permutation(len(cells))]
json.dump(cells,open('pic/key-%s.json'%name,'w'))
n=22
for q in range(0,len(cells),40):
    im=Image.new('RGB',(8*180,5*180),(90,90,90))
    for i,(x,y,a,_) in enumerate(cells[q:q+40]):
        c=(np.array(A[a][y-n:y+n,x-n:x+n,:3])>>8).astype(np.uint8)
        t=Image.fromarray(c.repeat(4,0).repeat(4,1)); ImageDraw.Draw(t).text((2,0),str(q+i),fill=(255,255,0))
        im.paste(t,((i%8)*180,(i//8)*180))
    im.save('pic/blind-%s-%d.png'%(name,q//40))
print(name,len(cells))
