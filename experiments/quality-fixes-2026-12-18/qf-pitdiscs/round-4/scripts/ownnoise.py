"""The merge's own luma variance at the plane of least and of most luma, a value a sample, and over what 1.8 + 0.4 v gives there.   WIN NP python ownnoise.py -> out/own-noise.npz"""
import numpy as np, replay as r
w=r.window(); n=len(w.frames); lo=hi=None
for q in range(n):
    d=np.asarray(w._read(q)); l=.5*(d[1]+d[2])
    if lo is None: lo,hi=np.full(l.shape,np.inf,'f4'),np.full(l.shape,-np.inf,'f4'); vlo,vhi=np.zeros(l.shape,'f4'),np.zeros(l.shape,'f4')
    a=l<lo; vlo[a]=d[-1][a]; lo[a]=l[a]; a=l>hi; vhi[a]=d[-1][a]; hi[a]=l[a]
f=lambda x: 1.8+.4*np.maximum(x,0); rlo,rhi=2*vlo/f(lo),2*vhi/f(hi); np.savez(r.G/'out/own-noise.npz',vlo=vlo,vhi=vhi,rlo=rlo,rhi=rhi); q=(0,.01,.5,.99,.999,1); print(r.W,'own over by hand: least light',np.round(np.quantile(rlo,q),2),'most light',np.round(np.quantile(rhi,q),2))
