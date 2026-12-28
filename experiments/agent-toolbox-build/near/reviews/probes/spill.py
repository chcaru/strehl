from base import *
from bench import through, develop, stack
R=40; w=window(KEPT/SCARAB[2],at=(3885,1952),size=300)
with card('spill'): a=fold(w,inside=(3885,1952,R),filled_by=w.build)
f=finish(w,light=a,filled_by=w.build); t=through('green-scarab-a2',on=stack(os.environ['NEAR_MASTER'])); m=t.lay((w,f,a.near))
d=np.abs(m.codes.astype(np.int32)-t.codes).max(-1)/257.; i,j=np.indices(d.shape,sparse=True); r=np.hypot(i+t.corner[1]-1952,j+t.corner[0]-3885)
for lo,hi in ((0,42),(42,50),(50,60),(60,80),(80,1e9)):
    s=d[(r>=lo)&(r<hi)]; print(lo,hi,'differ',int((s>0).sum()),'over 1 step of 255:',int((s>1).sum()),'most',round(float(s.max()),2),flush=True)
try: print(develop(f,out=S/'tmp'/'x-dev.png')); print([(q.name,q.read_text()[:700]) for q in (S/'tmp').glob('x-dev*json')])
except Exception as e: print('develop',type(e).__name__,str(e)[:300])
