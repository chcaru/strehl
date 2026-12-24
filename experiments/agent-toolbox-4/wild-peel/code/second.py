"""How well does a second surface at plane z explain a tile, beside the first? python second.py"""
import sys;sys.path.insert(0,'code')
import numpy as np,torch,cv2,time; torch.set_num_threads(4)
from blurtable import Measured
A=np.load('store/dfly-L1.npy',mmap_mode='r'); K,h,w,_=A.shape; T=64; hop=32; b=Measured()
fy=torch.fft.fftfreq(T)[:,None].expand(T,T//2+1); fx=torch.fft.rfftfreq(T)[None].expand(T,T//2+1); rho=(fy**2+fx**2).sqrt()/2   # per full px
sel=(rho>.012)&(rho<.16); R=rho[sel]; ring=(R*2*T).round().long(); nf=len(R); Z=torch.arange(46,126,1.); nz=len(Z); k=torch.arange(K).float()
ur=torch.unique(ring); rr=ur/2./T; Hr=b((k[None,:]-Z[:,None])[...,None].expand(nz,K,len(rr)),rr[None,None].expand(nz,K,len(rr)))         # z,k,ring
G=torch.einsum('akr,bkr->rab',Hr,Hr); lam=.02*G.diagonal(dim1=1,dim2=2).mean(1)                 # ridge: 2 % of one surface's own evidence
g11=G.diagonal(dim1=1,dim2=2)[:,:,None]+lam[:,None,None]; g22=g11.transpose(1,2); det=g11*g22-G**2
which=torch.searchsorted(ur,ring); win=torch.hann_window(T); W=win[:,None]*win[None]
xs=list(range(400//hop*hop,w-T+1,hop)); ys=list(range(0,h-T+1,hop)); S1=np.zeros((len(ys),len(xs),nz),np.float32); S2=np.zeros((len(ys),len(xs),nz,nz),np.float32); t0=time.time()
for iy,y in enumerate(ys):
    I=torch.as_tensor(np.asarray(A[:,y:y+T],np.float32)); 
    for ix,x in enumerate(xs):
        p=I[:,:,x:x+T].permute(0,3,1,2); p=p-p.mean((2,3),keepdim=True); F=torch.fft.rfft2(p*W)[...,sel]     # k,c,f
        pw=(F.abs()**2).sum((0,1)); pr=torch.zeros(len(ur)).index_add_(0,which,pw)/torch.bincount(which,minlength=len(ur)); F=F/(pr[which]+pr.max()*1e-5).sqrt()
        B=torch.zeros(nz,3,nf,dtype=torch.complex64)
        for r in range(len(ur)):
            m=which==r; B[:,:,m]=torch.einsum('zk,kcf->zcf',Hr[:,:,r].to(torch.complex64),F[:,:,m])
        C=torch.zeros(len(ur),nz,nz)                                                                         # <B(a),B(b)> a ring
        for r in range(len(ur)):
            q=B[:,:,which==r].reshape(nz,-1); C[r]=(q@q.conj().T).real
        d=C.diagonal(dim1=1,dim2=2); S1[iy,ix]=(d/g11[:,:,0]).sum(0)/len(ur)/1
        S2[iy,ix]=((g22*d[:,:,None]+g11*d[:,None,:]-2*G*C)/det).sum(0)/len(ur)
    if iy%10==0: print(iy,len(ys),time.time()-t0,flush=True)
np.savez('out/second.npz',S1=S1,S2=S2,Z=Z.numpy(),ys=ys,xs=xs)
