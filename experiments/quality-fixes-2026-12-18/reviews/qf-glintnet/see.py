"""How weak a mesh does each measure see, and does the eye? One px on, one off, planted in the finished-cure fold (whole) on three real dark places of window b, at 1, 2, 4, 8 % of the local light."""
import sys; sys.argv[0]='x'
from arms import *
import held, cv2
sys.path.insert(0,r'C:\strehl-scratch\impl\wt\qf-review-glintnet\experiments\quality-fixes-2026-12-18\qf-hunt2\verify'); sys.path.insert(0,r'C:\strehl-scratch\impl\wt\qf-review-glintnet\experiments\quality-fixes-2026-12-18\qf-hunt2\scripts')
import net
M=np.array(net.mat.MATRIX['scarab'],'f4').T
w=held.opened('b'); X,Y=w.where(0,0); a=np.load(R/'folds/b-whole-card-mine.npy'); r=held.ranges('b'); P=[(4377,4888),(4273,5318),(4070,5139),(3600,4135),(4441,4602),(4180,4700)]
P=[p for p in P if 45<p[0]-X<a.shape[1]-45 and 45<p[1]-Y<a.shape[0]-45]; print(P)
yy,xx=np.mgrid[:a.shape[0],:a.shape[1]]; m=np.zeros(a.shape[:2],bool)
for x,y in P: m[int(y-Y)-32:int(y-Y)+32,int(x-X)-32:int(x-X)+32]=True
g=cv2.GaussianBlur(a,(0,0),4); rows=[]
def codes(v): return np.where(v<.0031308,12.92*np.maximum(v,0),1.055*np.maximum(v,1e-9)**(1/2.4)-.055)*255
for amp in (0,1,2,4,8):
    b=a+np.where(m,((-1.)**(xx+yy))*amp/100,0).astype('f4')[...,None]*g; e=held.mesh(b,r); q=m[:e.shape[0]*2,:e.shape[1]*2][::2,::2]; s,o,l=net.score(net.codes(b/14848@M,2.),2); s=np.asarray(s)
    k=s.shape[0]/a.shape[0]; ms=cv2.resize(m.astype('u1'),s.shape[::-1],interpolation=cv2.INTER_NEAREST)>0
    print('%d %%: mine finds over a quarter of a percent in %.1f %% of the planted quads; the hunt marks %.1f %% of the planted places'%(amp,100*(e[q]>.25).mean(),100*(s[ms]>0).mean()),flush=True)
    rows.append(np.hstack([cv2.resize(np.clip(codes(b[int(y-Y)-40:int(y-Y)+40,int(x-X)-40:int(x-X)+40]/14848@M*2**2),0,255).astype('u1'),None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST) for x,y in P[:4]]))
cv2.imwrite('see.png',np.vstack(rows)[...,::-1])
