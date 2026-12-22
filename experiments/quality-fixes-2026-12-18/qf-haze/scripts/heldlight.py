"""Held dark blocks whose light an arm moves by over 5 %: how far the default and the arm stand from the sharp plane, and the blocks an arm makes worse."""
import sys; sys.path.insert(0,'.')
import numpy as np, blocks as B, fold as F
N='C:/strehl-scratch/impl/qf-haze/arms/'
def g(p,r):
    x,y,w,h=F.RECTS[r]; m=np.memmap(p,np.float32,'r',shape=(12,h,w)); return sum(np.array(m[i]) for i in F.SLOTS['g'])/4
bm=lambda v:v[:v.shape[0]//16*16,:v.shape[1]//16*16].reshape(v.shape[0]//16,16,-1,16).mean((1,3))
for r in (0,1):
    R=B.Rect(r); s,d=[bm(g(N+'r%d-%s.f32'%(r,n),r)) for n in ('sharp','default')]
    for a in ('u-k16-07','s-k24','pt3'):
        v=bm(g(N+'r%d-%s.f32'%(r,a),r)); w=R.held
        bad=np.where(w,np.abs(v-s)-np.abs(d-s),-9)
        big=w&(np.abs(v-d)/s>.05)
        print('r%d %s held %d; light moved over 5 %%: %d blocks, nearer captured %.2f; median error of light, those: default %.1f %%, arm %.1f %%'%(r,a,w.sum(),big.sum(),(bad[big]<0).mean(),100*np.median(np.abs(d-s)[big]/s[big]),100*np.median(np.abs(v-s)[big]/s[big])))
        for j in np.argsort(-bad,axis=None)[:4]:
            i=np.unravel_index(j,bad.shape); print('    worse at %d,%d: sharp %.1f default %.1f arm %.1f'%(R.bx[i],R.by[i],s[i],d[i],v[i]))
