"""The null that matters: the scarab's own merge and depth taken as a MATTE scene (every place sends the same light to the whole
aperture), photographed through the known aperture at the 182 planes with the planes' own noise. Then the same scene
with known one-sided light on its glints. python placebo.py : writes m/plac0.npy, m/plac1.npy and the glints."""
import numpy as np, cv2, scipy.fft as F, json
from two import warp
from scipy.ndimage import maximum_filter
cv2.setNumThreads(4); X0,Y0,N=330,240,480; r=.42; A=np.load('../m/scar.npy',mmap_mode='r'); K=len(A)
q=np.asarray(A[0][...,1]); hp=q-cv2.GaussianBlur(q,(0,0),1.); lv=cv2.GaussianBlur(q,(0,0),4); k=np.zeros((9,9),np.float32); k[4,4]=1; gain=1/np.sqrt(((k-cv2.GaussianBlur(k,(0,0),1.))**2).sum())
P=[(np.median(lv[m]),(1.4826*np.median(np.abs(hp[m]-np.median(hp[m])))*gain)**2) for a,b in ((20,60),(100,200),(300,500),(600,900),(1000,1500)) for m in [(lv>a)&(lv<b)] if m.sum()>500]; P=np.array(P); print('level, variance of a half-size plane',P.round(1).tolist()); s,o=np.polyfit(P[:,0],P[:,1],1); print('variance = %.3f level + %.1f'%(s,o))
zd=np.load('../m/scar-zd.npy')[Y0:Y0+N,X0:X0+N]; zd=cv2.medianBlur(zd,5); w=np.maximum(np.load('../m/scar-whole.npy')[Y0:Y0+N,X0:X0+N,1],0).astype(np.float32); k0=130.
g=cv2.GaussianBlur(w,(0,0),1); pk=(g==maximum_filter(g,13))&(g>np.percentile(g,90)); y,x=np.nonzero(pk); rng=np.random.default_rng(3); a=rng.uniform(-.9,.9,(len(x),2)); a*=np.minimum(1,.9/np.hypot(*a.T))[:,None]
yy,xx=np.mgrid[:N,:N]; near=np.argmin([(xx-i)**2+(yy-j)**2 for i,j in zip(x,y)],0); d=np.min([(xx-i)**2+(yy-j)**2 for i,j in zip(x,y)],0); on=np.exp(-d/2/4.**2); AX,AY=(cv2.GaussianBlur((a[near,i]*on).astype(np.float32),(0,0),1) for i in (0,1))
json.dump(dict(x=x.tolist(),y=y.tolist(),ax=AX[y,x].tolist(),ay=AY[y,x].tolist(),k0=k0,x0=X0,y0=Y0),open('../m/plac.json','w'))
R=8; U=[(0.,0.)]+[((i/R)*np.cos(2*np.pi*(j+.5*(i%2))/(6*i)),(i/R)*np.sin(2*np.pi*(j+.5*(i%2))/(6*i))) for i in range(1,R+1) for j in range(6*i)]; ring=[0]+[i for i in range(1,R+1) for j in range(6*i)]; W=np.array([(min(1,i/R+.5/R)**2-max(0,i/R-.5/R)**2)/max(1,6*i) for i in ring]); W/=W.sum(); print(len(U),'points of the aperture')
wy=(2*np.pi*F.fftfreq(N)[:,None]).astype(np.float32); wx=(2*np.pi*F.rfftfreq(N)[None]).astype(np.float32); S=np.zeros((2,K,N,N//2+1),np.complex64)
for u,m in zip(U,W):
    step=np.exp(-1j*r*(u[0]*wx+u[1]*wy)).astype(np.complex64); st=np.exp(1j*r*k0*(u[0]*wx+u[1]*wy)).astype(np.complex64)
    for t in (0,1):
        f=F.rfft2(warp(w*(1+t*(AX*u[0]+AY*u[1])),zd,r,u,k0),workers=4).astype(np.complex64)*np.float32(m)*st
        for k in range(K): S[t,k]+=f; f*=step
for t in (0,1):
    Q=np.stack([F.irfft2(p,(N,N),workers=4) for p in S[t]]); Q=np.maximum(Q,0); Q+=rng.normal(size=Q.shape)*np.sqrt(np.maximum(s*Q+o,1)); np.save(f'../m/plac{t}.npy',Q.astype(np.float32))
