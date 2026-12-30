"""Has ANY plane of the stack the merge's broad light at (ii) and at the haze? Reads the lead's kept window and the author's two folds. No fold."""
import sys; sys.dont_write_bytecode=True
sys.path.insert(0,r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os
S='G:/strehl-work/tb-review-near2'
os.environ.update(BENCH_STORE=S,BENCH_HOME=S,BENCH_LANE='tb-review')
sys.path.insert(0,'C:/strehl-scratch/impl/wt/qf-strayplanes/scripts')
import numpy as np, cv2, json
from bench import window
Q='G:/strehl-work/qf-mends2'
w=window(Q+'/store-clean/14889b9a5701f28257c2f7ca').wide
(x,y,a,b),(W,H)=w._rect,w._size; R=256
l,t,r,o=R*bool(x),R*bool(y),R*(x+a<W),R*(y+b<H); w._place=[x+l,y+t,a-l-r,b-t-o]
assert tuple(w.where(0,0))==(3328,2816) and w.shape==(2080,2080)
KEPT=sys.argv[1]
first=np.load(KEPT+'/rim-depth.npy'); g=lambda v:cv2.GaussianBlur(np.ascontiguousarray(v,np.float32),(0,0),3)
P={'haze':(5041,3535),'(ii)':(4898,3593),'stump':(4995,3649),'(i)':(4045,3560)}|{'lot %d,%d'%p:p for p in [(4157,3274),(3683,4251),(3476,4408),(3639,4559),(4170,4725),(3670,4760),(3430,3051),(3530,4676),(4801,3186),(3470,4071)]}
r=40; sq={n:np.s_[p[1]-2816-r:p[1]-2816+r,p[0]-3328-r:p[0]-3328+r] for n,p in P.items()}
i,j=np.mgrid[-r:r,-r:r]; at=np.hypot(i,j)<=25; mid=np.hypot(i,j)<=8
arm={k:np.load(f'G:/strehl-work/qf-strayplanes/d1/arm-{k}.npz')['light'] for k in '12'}
own={(k,n):g(arm[k][s]) for k in arm for n,s in sq.items()}; del arm
v={n:[] for n in P}
for k in range(len(w.numbers)):
    q=w.planes[k]
    for n,s in sq.items(): v[n].append(g(q[s]))
    del q
for n in P:
    u=np.stack(v[n]); f=first[sq[n]].astype(int); N=len(u); K=np.arange(N)[:,None,None]
    pair=np.where(((K==f)|(K==np.minimum(f+1,N-1)))[...,None],u,0).sum(0)/2
    print('\n'+n,'planes',N,'the sharp one in the middle',int(np.median(f[mid])))
    print('  middle, DN: pair',np.median(pair[mid],0).round(1),*(f'arm {k} {np.median(own[k,n][mid],0).round(1)}' for k in '12'),'least of ALL planes',np.median(u.min(0)[mid],0).round(1))
    print('  merge over pair, whole disc, median, arm 2:',np.median((own['2',n]/np.maximum(pair,1))[at],0).round(3),' DN missing',np.median((pair-own['2',n])[at],0).round(1))
    for k in '12':
        m=own[k,n]; low=u.min(0)
        print('  arm',k,'px under ALL planes of the stack by over 2 %, red green blue of',int(at.sum()),((m<low*.98)&at[...,None]).sum((0,1)).tolist())
    if n in('haze','(ii)'):
        c=u[:,mid].mean(1); print('  light of every fifth plane in the middle, green / blue:',[(q,round(float(c[q,1]),1),round(float(c[q,2]),1)) for q in range(0,N,5)])
        d=(pair-own['2',n]); hp=lambda z:z-cv2.GaussianBlur(z,(0,0),12)
        print('  missing light, green and blue, in the disc: 10, 50, 90 in 100',np.percentile(d[at],(10,50,90),axis=0).round(1).tolist(),'| goes with the pair\'s own light (correlation), per colour',[round(float(np.corrcoef(d[at][:,q],pair[at][:,q])[0,1]),2) for q in range(3)])
