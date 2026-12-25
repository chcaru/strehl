"""Line 1 read again: every clump of foreign light (evaluate.foreign), held against the 17 planes round the plane with the most fine detail IN THAT CLUMP (light bent by a square root, so that a blurred glint does not win), not round a 48 px cell's strongest pair.
WIN python clumps.py <name>=<file> ...   confirmed: px still over 1.2 times the brightest of those 17 and 3 DN."""
import sys, numpy as np, replay as r, blocks as b, evaluate as e
from scipy import ndimage as nd
z=e.get(); w=r.window(); X,Y=w.where(0,0); G=lambda q,s=1.5: b.Gs(np.ascontiguousarray(q).astype(np.float32),s); lim=np.maximum(1.2*z['top'],z['top']+3); skin=z['skin']; P={'today':np.load(r.G/'out/my-rule.npy')[...,1]}
for x in sys.argv[1:]: n,f=x.split('='); P[n]=np.load(r.G/f)[...,1]
g={n:G(v) for n,v in P.items()}; F={n:(v>lim)&skin for n,v in g.items()}; U=nd.binary_dilation(np.logical_or.reduce(list(F.values())),iterations=3); lab,n=nd.label(U); 
# large joined areas are cut into 48 px cells, so that each has its own sharp plane
i,j=np.indices(lab.shape); key=lab.astype(np.int64)*10**6+(i//48)*1000+j//48; key[lab==0]=0; u,cl=np.unique(key,return_inverse=True); cl=cl.reshape(lab.shape); N=len(u); px=cl>0 if u[0]==0 else np.ones_like(U); ids=cl[px]; size=np.bincount(ids,minlength=N); D=np.zeros((len(w.planes),N),np.float32)
def light(q): return np.ascontiguousarray(w.planes[q][...,1]).astype(np.float32)
for q in range(len(w.planes)): s=2/np.sqrt(.4)*np.sqrt(np.maximum(light(q),0)+4.5); f=(G(s,1)-G(s,2))[px]**2; D[q]=np.bincount(ids,f,N)/np.maximum(size,1)
best=D.argmax(0); mine=best[ids]; top=np.zeros(len(ids),np.float32); own=top.copy()
for q in range(len(w.planes)):
    near=np.abs(mine-q)<=8
    if near.any(): v=G(light(q))[px]; top[near]=np.maximum(top[near],v[near]); k=mine==q; own[k]=v[k]
L=np.maximum(1.2*top,top+3); S=skin.sum(); print(r.W,'cells of clumps',N-1)
c0=(g['today'][px]>L)&F['today'][px]
for n,v in g.items():
    f=F[n][px]; c=f&(v[px]>L); t='  %-8s foreign %.3f %%, confirmed %.3f %%'%(n,100*f.sum()/S,100*c.sum()/S)
    if n!='today': new=f&~F['today'][px]; nc=new&c; t+=' | new px %d, of them confirmed %d (%.2f); there over the sharp plane at the median: today %.2f, now %.2f; the not confirmed: today %.2f, now %.2f | px confirmed today and gone now %d'%(new.sum(),nc.sum(),nc.sum()/max(new.sum(),1),np.median((g['today'][px]/np.maximum(own,1))[nc]) if nc.any() else 0,np.median((v[px]/np.maximum(own,1))[nc]) if nc.any() else 0,np.median((g['today'][px]/np.maximum(own,1))[new&~c]),np.median((v[px]/np.maximum(own,1))[new&~c]),(c0&~c).sum())
    print(t,flush=True)
