import sys;sys.path.insert(0,'code')
import numpy as np,cv2
from surf import *; from scipy.ndimage import uniform_filter
E=np.load('store/dfly-E.npy')[0]; E=uniform_filter(E,(1,3,2)); h,w=E.shape[1:]
pk=peaks(E)
q=np.load('out/second.npz');S1,S2,Z,ys,xs=[q[k] for k in('S1','S2','Z','ys','xs')]
def poly(pts):
    m=np.zeros((h,w),np.uint8); cv2.fillPoly(m,[(np.array(pts)/8).round().astype(np.int32)],1); return m>0
Lonly=poly([(0,0),(280,0),(280,200),(300,480),(420,860),(440,1086),(0,1086)])
Uonly=poly([(480,0),(620,0),(620,800),(560,800),(480,800)]); Lall=poly([(0,0),(445,0),(455,1086),(0,1086)]); Uall=poly([(288,0),(620,0),(620,1086),(460,1086),(440,860),(345,600),(325,520),(290,200)])
zu,wu=fit(pk,Uonly,Uall,stiff=1.)
over=Uall&Lall; pl=[[list(c) if not over[i,j] else [] for j,c in enumerate(r)] for i,r in enumerate(pk)]; n=0
for iy,y in enumerate(ys):
    for ix,x in enumerate(xs):
        i,j=(y+32)//16,(x+32)//16
        if i>=h or j>=w or not over[i-1:i+1,j-1:j+1].any(): continue
        u=zu[i,j]; a=np.where(abs(Z-u)<=5)[0]; a=a[S1[iy,ix][a].argmax()]; g=S2[iy,ix,a]-S1[iy,ix].max(); g=(g-g[:4].mean())/S1[iy,ix].max()
        g=np.convolve(np.pad(g,1,mode='edge'),[.25,.5,.25],'valid'); lim=Z<Z[a]-8
        p,_=find_peaks(np.where(lim,g,-1),prominence=.004)
        p=[t for t in p if Z[t]<Z[a]-9 and Z[t]>62]
        if not p: continue
        t=max(p,key=lambda t:g[t]); n+=1
        for ii in(i-1,i):
            for jj in(j-1,j): 
                if over[ii,jj]: pl[ii][jj].append((Z[t]+.5*(g[t-1]-g[t+1])/(g[t-1]-2*g[t]+g[t+1]),min(1,g[t]/.05)))
print('tiles with a second surface',n)
zl,wl=fit(pl,Lonly,Lall,reach=14,stiff=.6,rounds=16)
np.savez('out/depths.npz',zu=zu,zl=zl,wu=wu,wl=wl,over=over,Lall=Lall,Uall=Uall)
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig,ax=plt.subplots(1,8,figsize=(28,9))
for a,v in zip(ax,(zl,zu,np.where(Lall&Uall,zu-zl,np.nan))): m=a.imshow(v,cmap='nipy_spectral');plt.colorbar(m,ax=a);a.grid(alpha=.3)
for a,i in zip(ax[3:],(12,30,46,62,82)):
    a.plot(zu[i],'k-');a.plot(np.where(Lall[i],zl[i],np.nan),'r-')
    for d in(-1,0,1):
        for j in range(w):
            for z,v in pk[i+d][j]: a.plot(j,z,'k.',ms=2+4*v)
            for z,v in pl[i+d][j]: a.plot(j,z,'r.',ms=2+4*v)
    a.grid();a.set_ylim(55,120);a.set_title(i)
plt.tight_layout();plt.savefig('tmp/depths.png',dpi=62)
