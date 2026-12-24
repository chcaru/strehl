"""No truth exists for the real crossing, so: hide nine planes, peel from the rest, foretell the hidden ones."""
import sys;sys.path.insert(0,'code')
from peel2 import *; from blurtable import Measured; from view import tone,save; import json
y0,x0,H,W=2432,1408,512,384; d=np.load('out/depths.npz'); b=Measured()
full=lambda a:cv2.resize(a.astype(np.float32),(a.shape[1]*32,a.shape[0]*32),interpolation=cv2.INTER_CUBIC)[y0:y0+H,x0:x0+W]
zu,zl=full(d['zu']),full(d['zl']); zl=np.minimum(zl,zu-6); one=np.ones((H,W),np.float32); hid=list(range(88,97)); ks=np.array([k for k in range(151) if k not in hid])
A=[np.load('store/dfly-L%d.npy'%l,mmap_mode='r') for l in range(5)]; S=[np.asarray(A[l][ks][:,y0>>l:(y0+H)>>l,x0>>l:(x0+W)>>l],np.float32) for l in range(1,5)]
def run(mu,ml): 
    p=[solve(S[l-1],ks,small(zu,l),small(zl,l),small(mu,l),small(ml,l),b,l,eps=EPS[l]) for l in range(1,5)]; return join([q[0] for q in p]),join([q[1] for q in p])
U,L=run(one,one); O,_=run(one,0*one); Q,_=run(one,0*one) if 0 else (None,None); LO=run(0*one,one)[1]
h,w=H//2,W//2; z1,z2=small(zu,1),small(zl,1); fy=np.fft.fftfreq(h)[:,None];fx=np.fft.rfftfreq(w)[None]; rho=torch.as_tensor(np.hypot(fy,fx)/2).float()
def seen(P,z,k):                                                     # P as plane k would show it; depth varies: blend of whole-number blurs
    D=k-z; lo=int(np.floor(D.min())); hi=int(np.ceil(D.max())); F=np.fft.rfft2(P,axes=(0,1)); out=0
    for q in range(lo,hi+1): wt=np.clip(1-np.abs(D-q),0,1)[...,None]; out=out+wt*np.fft.irfft2(F*b(torch.tensor(float(q)),rho).numpy()[...,None],s=(h,w),axes=(0,1))
    return out
g=lambda x,s:cv2.GaussianBlur(x.astype(np.float32),(0,0),s); m=(slice(24,-24),slice(24,-24)); R={}
for k in (88,92,96):
    T=np.asarray(A[1][k,y0//2:(y0+H)//2,x0//2:(x0+W)//2],np.float32); r=[]
    for nm,p in (('two surfaces',seen(U,z1,k)+seen(L,z2,k)),('one, upper',seen(O,z1,k)),('one, lower',seen(LO,z2,k)),('nearest shown plane',np.asarray(A[1][87 if k<92 else 97,y0//2:(y0+H)//2,x0//2:(x0+W)//2],np.float32))):
        t,q=[(g(np.log2(np.maximum(v,1)+20),.7)-g(np.log2(np.maximum(v,1)+20),8))[m][...,1] for v in (T,p)]; e=1-((t-q)**2).mean()/(t**2).mean(); r.append((nm,round(float(e),3)))
        if k==92: R[nm]=p
    print(k,r,flush=True); R[str(k)]=r
json.dump({k:v for k,v in R.items() if k.isdigit()},open('out/heldout.json','w'))
T=np.asarray(A[1][92,y0//2:(y0+H)//2,x0//2:(x0+W)//2],np.float32); wb=np.array([2.1,1,1.6]); save('tmp/held.png',np.hstack([tone(v*wb) for v in (T,R['two surfaces'],R['one, upper'],R['one, lower'])]))
