"""python whole.py : the whole green scarab, tile by tile, with the lens measured in ONE window of it. Input: the finished master of today (already restored by the engine), so the lens is applied once more on top."""
import sys, numpy as np, cv2, tifffile, torch, time, scipy.fft as sf
from otf import *
cv2.setNumThreads(3); L=torch.load('../m/gpu-scarab-g.pt',weights_only=False); q=L['R']['all'][0]
m=tifffile.memmap('G:/strehl-work/qf-c27/masters/green-scarab/unset/master.tiff',mode='r'); H,W=m.shape[:2]; O=np.lib.format.open_memmap('../m/scarab-whole-own.npy','w+',np.float32,(H,W,3)); ov=48; t0=time.time(); T_=.6; IT=25; DN=np.median(np.asarray(m[3584:5384:7,3584:5588:7]))/np.median(np.load('../m/scarab-whole.npy')[::7,::7]); print('one DN',DN)
g=lambda a,s:cv2.GaussianBlur(a,(0,0),s); hs=1584; ws=1584; N=1680; K={}
fy=np.fft.fftfreq(N)[:,None]; fx=np.fft.rfftfreq(N)[None]; T=np.exp(-2*np.pi**2*T_**2*(fy**2+fx**2)).astype(np.float32)
for c in 'rgb': K[c]=otf(q,c,N,N,L['fc0'],L['c0'])[0].astype(np.complex64)
for y in range(0,H,hs):
    for x in range(0,W,ws):
        ys,xs=[np.clip(np.arange(a-ov,a-ov+N),0,n-1) for a,n in ((y,H),(x,W))]; P=np.asarray(m[ys[0]:ys[-1]+1,xs[0]:xs[-1]+1]).astype(np.float32); P=P[np.ix_(ys-ys[0],xs-xs[0])]; out=np.empty_like(P)
        for i,c in enumerate('rgb'):
            v=P[...,i]; A=np.maximum(v,0)+DN; X=A.copy(); R=lambda a,k:sf.irfft2(sf.rfft2(a,workers=3)*k,(N,N),workers=3)
            for _ in range(IT): X=X*np.maximum(R(A/np.maximum(R(X,K[c]),.3*DN),np.conj(K[c])),1e-3)
            r=R(X,T)-DN; d=r-np.maximum(v,0); nv=1.5*.366*np.maximum(g(np.maximum(v,0),2),DN)*DN/6; e=g(d*d,1.5); out[...,i]=v+d*np.clip((e-nv)/np.maximum(e,1e-20),0,1)
        h_,w_=min(hs,H-y),min(ws,W-x); O[y:y+h_,x:x+w_]=out[ov:ov+h_,ov:ov+w_]
    print(y,round(time.time()-t0),flush=True)
