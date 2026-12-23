"""clamp.py: share of the fold's values that sit exactly on the least or the greatest captured value: the choice of planes does not explain those."""
import numpy as np
from jobs import D
for st,r in (('jav',1),('jav',0),('dfly',0),('ggs',0),('gs',0),('weevil',0)):
    d,n,rs=D[st]; w,h=rs[r]; t=np.fromfile(f'{d}/finish3-r{r}.f32',np.float32).reshape(12,h,w)[[1,2]]
    lo=np.full(t.shape,np.inf,np.float32); hi=-lo
    for j in range(n):
        a=np.fromfile(f'{d}/p2-f{j:03d}-r{r}.f32',np.float32,count=3*w*h).reshape(3,h,w)[1:]; np.minimum(lo,a,out=lo); np.maximum(hi,a,out=hi)
    L=t.mean(0); on=((t==lo)|(t==hi)).any(0); s=' '.join('%s %.1f %%'%(k,100*on[m].mean()) for k,m in (('all',L>-1),('light under 60 DN',L<60),('60 to 600',(L>=60)&(L<600)),('over 600',L>=600)) if m.any())
    print(st,r,'greens on the clamp:',s, '| at 555,523: value %.2f least %.2f'%(t[0,523,555],lo[0,523,555]) if (st,r)==('jav',1) else '',flush=True)
