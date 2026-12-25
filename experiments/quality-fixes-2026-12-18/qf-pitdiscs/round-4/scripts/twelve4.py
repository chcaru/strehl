"""The twelve faults of lane qf-scarabfaults in the kept window: the sharp plane (picked by eye from pick-1 and pick-2 before any form was looked at), today's merge, the form, its two-read twin. Native, and doubled.
Numbers: texture as the bench's `texture(plane=...)` counts it (spread of detail and likeness, green), over 48 px, moved up to 1 px."""
import sys, numpy as np, cv2, replay as r, blocks as b, twelve_pick as t
from bench.detail import picture
K={(4276,4444):(134,'tile'),(3950,3940):(142,'flat'),(4137,4517):(140,'combed glint'),(4484,5320):(124,'flat'),(4371,4937):(131,'flat'),(3990,4785):(144,'colour'),(4190,5240):(138,'flat'),(4290,4640):(134,'flat'),(3960,4561):(142,'squared glint'),(3889,5698):(142,'ringed glint'),(4866,4974):(91,'ghost'),(4500,4720):(126,'black px, joining')}
w=r.window(); X,Y=w.where(0,0); T=np.array([2,1,1.6]); A={n:np.load(r.G/f'out/{n}.npy',mmap_mode='r') for n in ('my-rule','v-old3','v-Q3r4')}; whole=w.whole; out=[]
def tex(a,q):
    f=b.fine(np.ascontiguousarray(a[...,1])).copy()[8:-8,8:-8]; g=b.fine(np.ascontiguousarray(q[...,1])); best=(-9,0)
    for i in (-1,0,1):
        for j in (-1,0,1):
            z=g[8+i:g.shape[0]-8+i,8+j:g.shape[1]-8+j]; c=np.corrcoef(f.ravel(),z.ravel())[0,1]
            if c>best[0]: best=(c,f.std()/z.std())
    return '%.2f/%.2f'%(best[1],best[0])
for p,(k,kind) in K.items():
    q=t.cut(w.planes[k],*p,32,X,Y); a=[t.cut(A[n],*p,32,X,Y) for n in A]; m=t.cut(whole,*p,32,X,Y)
    top=float(np.clip(5*np.median((a[0]*T)[...,1]),150,6000)); i=[picture(np.asarray(v)*T,0,top) for v in (q,*a)]; g=lambda h,v: np.full((h,v,3),90,np.uint8)
    print('%d,%d plane %d %-18s strength/alike today %s reviewed Q3 %s round 4 %s | today against the whole render, 99 %% %.2f DN'%(*p,k,kind,*[tex(v,q) for v in a],np.quantile(np.abs(a[0]-m)[24:] if p[1]<3980 else np.abs(a[0]-m),.99)))
    nat=np.concatenate([np.concatenate([v,g(64,4)],1) for v in i],1); big=np.concatenate([np.concatenate([v.repeat(4,0).repeat(4,1),g(256,6)],1) for v in i],1); col=g(256,nat.shape[1]+100); col[96:160,100:]=nat; col=col.copy(); cv2.putText(col,'%d,%d'%p,(4,120),0,.42,(255,255,255),1); cv2.putText(col,kind,(4,140),0,.36,(255,255,255),1); cv2.putText(col,'plane %d'%k,(4,158),0,.36,(255,255,255),1); out+=[np.concatenate([col,big],1),g(8,col.shape[1]+big.shape[1])]
for s in range(3): cv2.imwrite(f'../crops3/twelve4-{s+1}.png',np.concatenate(out[8*s:8*s+8],0)[...,::-1])
