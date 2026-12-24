"""python rest.py NAME : one window restored three ways from the same merge: nothing; round ideal lens (what the engine assumes) ; the lens measured from the animal"""
import sys, numpy as np, cv2, tifffile, json, torch
from otf import *
import scipy.fft as sf
cv2.setNumThreads(4); n=sys.argv[1]; MASTER=dict(scarab='G:/strehl-work/qf-c27/masters/green-scarab/unset/master.tiff',beetle='G:/strehl-work/tb3-window/out/base-beetle/master.tiff')[n]
import os; L=torch.load(f'../m/gpu-{n}-g.pt' if os.path.exists(f'../m/gpu-{n}-g.pt') else f'../m/{n}-lens.pt',weights_only=False); q=L['R']['all'][0]; fc0,c0=L['fc0'],L['c0']; about=json.load(open(f'../m/{n}.json')); X0,Y0,w,h=about['rect']
wh=np.load(f'../m/{n}-whole.npy').astype(np.float32); mas=tifffile.memmap(MASTER,mode='r')[Y0:Y0+h,X0:X0+w].astype(np.float32)
g=lambda a,s:cv2.GaussianBlur(a,(0,0),s); 
# colour: whole (camera) -> master (linear BT.709), solved on blurred pictures, dark and middle light
a=g(wh,10)[::12,::12].reshape(-1,3); b=g(mas,10)[::12,::12].reshape(-1,3); m=b.max(1)<np.percentile(b.max(1),90); wt=1/(b[m].mean(1,keepdims=True)+1e-4); C=np.linalg.lstsq(a[m]*wt,b[m]*wt,rcond=None)[0]; print('colour fit residual',np.abs((a[m]@C-b[m])*wt).mean().round(4)); 
ITER=int(sys.argv[3]) if len(sys.argv)>3 else 25; GN=1.5; pad=32; S={'none':wh}; T_=float(sys.argv[2]) if len(sys.argv)>2 else .53
H_,W_=sf.next_fast_len(h+2*pad,True),sf.next_fast_len(w+2*pad,True); P=cv2.copyMakeBorder(wh,pad,H_-h-pad,pad,W_-w-pad,cv2.BORDER_REFLECT); fy=np.fft.fftfreq(H_)[:,None]; fx=np.fft.rfftfreq(W_)[None]; fr=np.hypot(fy,fx); T=np.exp(-2*np.pi**2*T_**2*fr**2); info={}
for name,ideal in (('round',True),('measured',False),('flipped',False)):
    out=np.empty_like(wh)
    for i,c in enumerate('rgb'):
        H,p,at=otf(q,c,H_,W_,fc0,c0,ideal=ideal); aH=np.abs(H); H=np.conj(H) if name=='flipped' else H; H=H.astype(np.complex64); T=T.astype(np.float32)
        A_=np.maximum(P[...,i],0)+1.; x=A_.copy(); R2=lambda q,K:sf.irfft2(sf.rfft2(q.astype(np.float32),workers=4)*K,(H_,W_),workers=4); one=1.
        for it in range(ITER): x=x*np.maximum(R2(A_/np.maximum(R2(x,H),.3),np.conj(H)),1e-3)            # light may only be moved, never made negative
        r=(R2(x,T)-1.)[pad:pad+h,pad:pad+w].astype(np.float32); d=r-wh[...,i]; G=T/np.maximum(aH,.02)*(fr<.45)
        nv=GN*.366*np.maximum(g(wh[...,i],2),1)/6; e=g(d*d,1.5); out[...,i]=wh[...,i]+d*np.clip((e-nv)/np.maximum(e,1e-6),0,1)      # the increment only where it stands above the noise it adds
        info[name,c]=dict(H=aH[0,[int(f*W_) for f in (.1,.2,.3,.4,.5)]].round(3).tolist(),Hy=aH[[int(f*H_) for f in (.1,.2,.3,.4,.5)],0].round(3).tolist(),gain=float(np.abs(G).max().round(2)),at=np.round(at,2).tolist()); 
    S[name]=out
for k,v in info.items(): print(k,v)
R={k:np.maximum(v,0)@C for k,v in S.items()}; R['engine']=mas; np.savez(f'../m/{n}-rest.npz',**{k:v.astype(np.float32) for k,v in R.items()}); np.savez(f'../m/{n}-restcam.npz',**S)
