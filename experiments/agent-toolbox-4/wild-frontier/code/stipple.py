"""Weighted Voronoi stippling (after Secord 2002): put n glints where the picture's light is."""
import numpy as np
from scipy.spatial import cKDTree
z=dict(np.load('points.npz'));T=np.load('T4.npy').astype('f8');D=np.load('depth4.npy');M=np.load('mask4.npy');C=np.load('C4.npy')
N=9000;mm=float(z['mm']);rng=np.random.default_rng(5)
w=np.where(M>.6,T**1.5+.012,0); ys,xs=np.nonzero(w); ww=w[ys,xs]; pix=np.c_[ys,xs].astype('f8')
q=pix[rng.choice(len(pix),N,replace=False,p=ww/ww.sum())]+rng.random((N,2))
for it in range(45):
    i=cKDTree(q).query(pix,workers=4)[1]; m=np.bincount(i,ww,N); k=m>0
    q[k]=np.c_[np.bincount(i,ww*ys,N)/np.maximum(m,1e-9),np.bincount(i,ww*xs,N)/np.maximum(m,1e-9)][k]
i=cKDTree(q).query(pix,workers=4)[1]; m=np.bincount(i,ww,N); area=np.bincount(i,minlength=N); q=q[m>0]; mean=(m/np.maximum(area,1))[m>0]
mass=m[m>0]/m[m>0].mean(); iy,ix=np.round(q).astype(int).T
lev=np.clip(.25+1.05*mean**.8,0,1); b=np.array([.3,.6,1.])[np.digitize(lev,[.45,.72])]
near,far=float(z['near']),float(z['far']); d=6+36*np.clip((near-D[iy,ix])/(near-far),0,1)
nn=cKDTree(q).query(q,k=2)[0][:,1]*mm; print(len(q),'spacing mm',np.percentile(nn,[1,10,50,90]),[(v,int((b==v).sum())) for v in (.3,.6,1.)])
z.update(X=(q[:,1]-z['cx'])*mm,Y=(z['cy']-q[:,0])*mm,d=d,b=b,rgb=C[iy,ix],T=mean); np.savez('points.npz',**z)
