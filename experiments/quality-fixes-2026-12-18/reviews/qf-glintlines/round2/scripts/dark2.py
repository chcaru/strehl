import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(3)
"""Where guard 2 changes the made control's dark ground, which has glints and no line. Both noises."""
import json, numpy as np, tifffile
from scipy import ndimage as nd
C='G:/strehl-work/qf-review-glintlines/made/'; T=json.load(open(C+'control-1.truth.json'))
M={(s,a):tifffile.imread(C+f'flat-{s}-{a}/master.tiff').astype(float)*(65535 if tifffile.imread(C+f'flat-{s}-{a}/master.tiff').dtype.kind=='f' else 1) for s in (1,2) for a in ('today','today+guard','today+guard2','off')}
H,W=M[1,'off'].shape[:2]; y,x=np.mgrid[:H,:W]; m=(x>W/2+20)&(x<W-180)&(y>180)&(y<H/2-20)
print({t[0] for t in T}, sum(t[0]=='glint' for t in T))

# the truth: every disc as drawn, in focus (blur 0.45), on the ground; scaled by the lit ground of the picture
L=np.where((x<W/2)|(y>=H/2),900.,12.)
for t,cx,cy,r,v,*_ in T:
    if t=='glint': q=np.clip(r-np.hypot(x-cx,y-cy),0,1); L=L*(1-q)+q*v
U=nd.gaussian_filter(L,.45); k=np.median(M[1,'off'][300:600,300:600,1])/900; U*=k; R=lambda v: np.sqrt(np.maximum(v,0)/65535)
print('scale %.2f'%k)
for s in (1,2):
    for g in ('today+guard','today+guard2'):
        a,b=M[s,'today'][...,1],M[s,g][...,1]; ch=m&(np.abs(M[s,g]-M[s,'today']).max(2)>2); L_,n=nd.label(nd.binary_dilation(ch,iterations=3)); W_=[0,0,0]
        for i in range(1,n+1):
            q=ch&(L_==i); ea,eb=np.abs(R(a)-R(U))[q].mean(),np.abs(R(b)-R(U))[q].mean(); w=0 if eb<ea-.002 else 1 if eb>ea+.002 else 2; W_[w]+=1
            if w==1: yy,xx=np.argwhere(q)[np.abs(R(a)-R(b))[q].argmax()]; print('    worse at %d,%d: error %.3f -> %.3f of the root of white, %d px; there today %.4f, with %.4f, truth %.4f of white'%(xx,yy,ea,eb,q.sum(),a[yy,xx]/65535,b[yy,xx]/65535,U[yy,xx]/65535))
        print('noise',s,g,'places',n,': nearer the truth, farther, alike',W_)
