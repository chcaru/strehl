"""python real.py NAME r : do the glints of the real pair truly differ? the same question asked of planes before focus alone, of planes
behind focus alone (where the lens turns the disc round), and of the depth-free linear views."""
import sys; from eyes import *; from two import *; import cv2
from scipy.ndimage import maximum_filter
n=sys.argv[1]; r=float(sys.argv[2]); a=.6; A=np.load(f'../m/{n}.npy',mmap_mode='r'); z,c=np.load(f'../m/{n}-z.npy'); w=np.load(f'../m/{n}-whole.npy'); k0=float(np.median(z[c>.5])); zd=dense(z,c); np.save(f'../m/{n}-zd.npy',zd)
g=cv2.GaussianBlur(w[...,1],(0,0),1); h_,w_=g.shape; pk=(g==maximum_filter(g,13))&(g>np.percentile(g,90))&(c>.5); pk[:40]=pk[-40:]=0; pk[:,:40]=pk[:,-40:]=0; y,x=np.nonzero(pk); K=len(A); far=16 if r>.7 else 26; near=5 if r>.7 else 10
ok=(z[y,x]>far)&(z[y,x]<K-1-far); y,x=y[ok],x[ok]; print(n,'glints',len(x),'planes',near,far)
G=np.asarray(A[...,1]) if 0 else np.stack([np.asarray(A[k][...,1]) for k in range(K)])
us=[(-a,0),(a,0),(0,-a),(0,a)]; R={}
for m,s in (('before',(-1,-1)),('behind',(1,1))): B,_=rays(G,zd,r,us,near,far,s); R[m]=[np.log2(np.maximum(B[1],1)/np.maximum(B[0],1))[y,x],np.log2(np.maximum(B[3],1)/np.maximum(B[2],1))[y,x]]; np.save(f'../m/{n}-rays-{m}.npy',B)
rng=np.random.default_rng(0); p=rng.permutation(len(x)); C=lambda a,b:np.corrcoef(a,b)[0,1]
for i,q in enumerate(('right over left','lower over upper')): 
    f,b=R['before'][i],R['behind'][i]; print(q,'planes before focus against planes behind: r %.3f, another glint %.3f, mirrored sign would give %.3f'%(C(f,b),C(f,b[p]),-C(f,b)),'spread of the mean %.2f stops; tenths of size'%((f+b)/2).std(),np.percentile(np.abs(f+b)/2,[50,90,99]).round(2),'mean',((f+b)/2).mean().round(3))
try: V=np.load(f'../m/{n}-first.npy')[...,1]
except Exception as e: V=None
if V is not None:
    yy,xx=np.mgrid[-8:9,-8:9]; d=np.hypot(xx,yy)
    def flux(q,x,y): x,y=int(round(x)),int(round(y)); s=q[y-8:y+9,x-8:x+9]; return float((s[d<2.6]).sum()-(d<2.6).sum()*np.median(s[(d>4)&(d<8)])) if s.shape==(17,17) else np.nan
    s=r*a*(z[y,x]-k0); L=np.array([flux(V[0],x_+s_,y_) for x_,y_,s_ in zip(x,y,s)]); Q=np.array([flux(V[2],x_-s_,y_) for x_,y_,s_ in zip(x,y,s)]); M=np.array([flux(V[1],x_,y_) for x_,y_ in zip(x,y)]); ok=(L>.1*M)&(Q>.1*M)&(M>0); l=np.log2(Q[ok]/L[ok]); m=((R['before'][0]+R['behind'][0])/2)[ok]
    print('LINEAR pair (no depth used) against the light read in the discs: %d of %d glints, r %.3f, slope %.2f, another glint %.3f'%(ok.sum(),len(ok),C(l,m),np.polyfit(m,l,1)[0],C(l,rng.permutation(m))),'spread of linear %.2f stops'%l.std(),np.percentile(abs(l),[50,90]).round(2))
