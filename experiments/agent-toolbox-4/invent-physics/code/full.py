"""python full.py : half size arrays of the parts: S mirror light, B matte light, P the harsh light with the dust taken off, d where matte was taken off, o where nothing was left and the place was filled."""
from lib import *
import sys; sys.path.insert(0,'C:/strehl-scratch/impl/wt/agent-develop-cyphogastra/experiments/agent-develop-2026-12-24/cyphogastra/code')
from hand import TRUNK
h,w=9504,6336; T=np.zeros((h,w),np.uint8); cv2.fillPoly(T,[np.array(TRUNK,np.int32)],1); T=cv2.GaussianBlur(cv2.erode(T,np.ones((21,21),np.uint8)).astype(np.float32),(0,0),4)
al=np.load('G:/strehl-work/agent-develop-cyphogastra/m/floor/alpha.npy',mmap_mode='r'); ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
names=dict(S=3,B=3,P=3,H=3,d=1,o=1); O={n:np.lib.format.open_memmap(M+'f'+n+'.npy','w+',np.float32,(h,w,c) if c>1 else (h,w)) for n,c in names.items()}
Q=64; tot=np.zeros(3)
for y in range(0,h,1056):
    a,b=max(y-Q,0),min(y+1056+Q,h); H,B=lights(a,b,0,w); A=(al[a:b]/255.).astype(np.float32); H=np.maximum(H,0); B=np.maximum(B,0); F=share(H,B,1.); S=np.maximum(H-B,0); t=T[a:b]
    l=np.log2(np.maximum(cv2.GaussianBlur(B.sum(-1),(0,0),1),2e-4)); z=cv2.resize(cv2.medianBlur(cv2.resize(l,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA).astype(np.float32),5),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA)
    z=cv2.medianBlur(z,5); z=cv2.GaussianBlur(cv2.resize(z,(w,b-a)),(0,0),6); F=F*ss(l-z,.5,1.1)                     # a crumb is matte AND lighter in the crossed light than the skin round it: a pit is not
    big=cv2.GaussianBlur(cv2.dilate(F*(F>.62),np.ones((5,5),np.uint8)),(0,0),1.)                       # the rim of a crumb goes with the crumb
    d=ss(np.maximum(F,big),.38,.62)*t; base=S+B*(1-d)[...,None]
    fill=np.zeros_like(S); W=np.zeros_like(F)
    for s,p in ((3.,1.),(8.,.02)):                                                             # nearest good skin first
        k=(1-ss(np.maximum(F,big),.3,.5)*np.minimum(t*3,1)); fill+=p*cv2.GaussianBlur(base*k[...,None],(0,0),s); W+=p*cv2.GaussianBlur(k,(0,0),s)
    fill/=np.maximum(W,1e-6)[...,None]; f=cv2.GaussianBlur(base,(0,0),3); P=base+d[...,None]*np.maximum(fill-base,0); o=(d*np.maximum(fill-base,0).sum(-1)>.25*np.maximum(P.sum(-1),1e-4)).astype(np.float32)
    i=slice(y-a,y-a+min(1056,h-y)); tot+=[(d[i]*A[i]).sum(),(o[i]*A[i]).sum(),A[i].sum()]
    for n,v in dict(S=S,B=B,P=P,H=H).items(): O[n][y:y+1056]=(v*A[...,None])[i]
    O['d'][y:y+1056]=d[i]; O['o'][y:y+1056]=o[i]
print('matte light taken off on %.2f %% of the animal; filled from near by %.2f %%'%(100*tot[0]/tot[2],100*tot[1]/tot[2]))
