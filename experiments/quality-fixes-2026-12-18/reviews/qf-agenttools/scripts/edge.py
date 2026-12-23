"""edge.py: how far a replayed crop is from the render, by distance from the crop's edge. A failing input first: the render's rows moved by 1 px."""
import numpy as np, os
from jobs import D,S
def T(st,r):
    d,n,rs=D[st]; w,h=rs[r]; return np.fromfile(f'{d}/finish3-r{r}.f32',np.float32).reshape(12,h,w)
bins=[(0,32),(32,64),(64,128),(128,192),(192,256),(256,320),(320,448),(448,9999)]
def prof(tag,st,r,crop=None,a=None):
    t=T(st,r); H,W=t.shape[1:]; c=crop or (0,0,W,H)
    if a is None:
        f=S/'out'/f'{tag}-none.f32'
        if not f.exists(): print(tag,'missing'); return
        a=np.fromfile(f,np.float32).reshape(12,c[3],c[2])
    b=t[:,c[1]:c[1]+c[3],c[0]:c[0]+c[2]]; e=np.abs(a-b).max(0); rel=(e/np.maximum(b.mean(0),8))
    yy,xx=np.mgrid[:c[3],:c[2]]; d=np.minimum(np.minimum(yy,c[3]-1-yy),np.minimum(xx,c[2]-1-xx)); o=[]
    for lo,hi in bins:
        m=(d>=lo)&(d<hi)
        if m.any(): o.append('%d:%.2f/%.1f/%.1f%%'%(lo,np.percentile(e[m],99),e[m].max(),100*np.percentile(rel[m],99)))
    print('%-16s %5d same %.3f | '%(tag,c[2],(e==0).mean())+'  '.join(o),flush=True)
if __name__=='__main__':
    print('from px : 99 % error DN / greatest DN / 99 % of error over light')
    t=T('dfly',0); prof('moved 1 px','dfly',0,a=np.roll(t,1,2))
    prof('A-d1408','dfly',0); prof('A-d1408own','dfly',0)
    c=(128,128,1024,1024); prof('A-d1024','dfly',0,c); prof('A-d1024own','dfly',0,c)
    for o in (2,16,64): prof(f'A-d1024off{o}','dfly',0,(128+o,128+o,1024,1024))
    c=(256,256,768,768); prof('A-d768x','dfly',0,c); prof('A-d768','dfly',0,c)
    c=(384,384,512,512); prof('A-d512x','dfly',0,c); prof('A-d512','dfly',0,c)
    for s,r in (('jav',0),('jav',1),('weevil',0),('weevil',1),('ggs',0),('gs',0),('close',0)): prof(f'A-{s}{r}',s,r)
    for s,r in (('weevil',0),('ggs',0)): prof(f'A-{s}{r}short',s,r)
