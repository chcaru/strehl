import sys,json,numpy as np
sys.path.insert(0,'.')
import paper,pathlib
f=sys.argv[1]
fr=paper.frames(f)
print(f,len(fr))
for i in [0,4] + ([24,28] if len(fr)>28 else []):
    c,p=fr[i]
    img,black,pat,desc=paper.decode(p)
    g=[]
    for y in (0,1):
        for x in (0,1):
            v=img[y::2,x::2].astype(np.float32)-black[pat[y,x]]
            g.append(v)
    m=np.stack([v[:3168,:4776] for v in g])
    cl=np.clip(m,-60,60)
    t=cl[:,:3000,:4500].reshape(4,6,500,9,500).mean((2,4))
    t4=t.mean(0)
    print('%.4g s'%((c>>16)/(c&0xffff)),'mean over black by site',np.round(cl.mean((1,2)),3),'patch min/max %.3f %.3f'%(t4.min(),t4.max()),'sd %.3f'%float(cl.std()),'sites >60 DN',int((m>60).sum()))
