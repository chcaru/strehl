"""python dust.py : does the matte share find what an agent typed as dust by hand? Against two finders that see the harsh light alone, and against the same places moved aside."""
from lib import *
import sys; sys.path.insert(0,'C:/strehl-scratch/impl/wt/agent-develop-cyphogastra/experiments/agent-develop-2026-12-24/cyphogastra/code')
from hand import TRUNK
from scipy.stats import rankdata
h,w=9504,6336; T=np.zeros((h//2,w//2),np.uint8); cv2.fillPoly(T,[np.array(TRUNK,np.int32)//2],1); T=cv2.erode(T,np.ones((25,25),np.uint8))
D=cv2.resize(cv2.imread('G:/strehl-work/agent-develop-cyphogastra/m/floor/fill2.png',-1),(w//2,h//2),interpolation=cv2.INTER_AREA)>127
H,B=lights(0,h,0,w); q=lambda a:cv2.resize(a,(w//2,h//2),interpolation=cv2.INTER_AREA); H=q(np.ascontiguousarray(H)); B=q(np.ascontiguousarray(B))
F=share(H,B,1.); L=np.log2(np.maximum(cv2.GaussianBlur(H.sum(-1),(0,0),1),3e-4)); 
med=cv2.resize(cv2.medianBlur(cv2.resize(L,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA).astype(np.float32),5),(w//2,h//2)); up=L-cv2.GaussianBlur(med,(0,0),12)
s=cv2.GaussianBlur(H,(0,0),1); grey=-(s.max(-1)-s.min(-1))/np.maximum(s.max(-1),1e-3)
Fl=cv2.GaussianBlur(cv2.resize(cv2.medianBlur(cv2.resize(F,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA).astype(np.float32),5),(w//2,h//2)),(0,0),12)
def auc(v,y): r=rankdata(v); n=y.sum(); return (r[y].sum()-n*(n+1)/2)/(n*(len(y)-n))
rng=np.random.default_rng(0); t=T>0; 
for name,DD in (('typed places',D),('the same moved 150 px',np.roll(D,75,1))):
    a=np.flatnonzero(t&DD); b=rng.choice(np.flatnonzero(t&~DD),200000,replace=False); i=np.r_[a,b]; y=np.r_[np.ones(len(a),bool),np.zeros(len(b),bool)]
    print(name,len(a),{n:round(float(auc(v.ravel()[i],y)),3) for n,v in dict(matte=F,matte_over_local=F-Fl,brighter=up,greyer=grey).items()})
for c in (.4,.5,.6,.7,.8): print('share over',c,': trunk %.2f %%, typed places %.1f %%'%(100*(F[t]>c).mean(),100*(F[t&D]>c).mean()))
# each typed place as one thing: how many hold a matte core?
n,lab,st,_=cv2.connectedComponentsWithStats((D&t).astype(np.uint8)); hit=[np.percentile(F[lab==i],90) for i in range(1,n) if st[i,4]>20]; mv=np.roll(lab,75,1); mh=[np.percentile(F[(mv==i)],90) for i in range(1,n) if st[i,4]>20]
print('places',len(hit),'with a tenth over .6:',sum(v>.6 for v in hit),'moved aside:',sum(v>.6 for v in mh))
np.save(M+'F2.npy',F.astype(np.float32)); np.save(M+'T2.npy',T)
