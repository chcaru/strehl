"""What the outline counter sees: thin outlines of several shapes drawn round 300 real glints (ring's master), height as a share of the level under them."""
import json,sys,numpy as np,tifffile
from detect import best_box,heights,root,HIGH,R
s=json.load(open('subjects.json'))[sys.argv[1]]; z=np.load('G:/strehl-work/qf-review-glintring/sites-%s.npz'%sys.argv[1]); m=tifffile.memmap(s['ring'])
k=np.random.default_rng(4).permutation(np.nonzero(z['drawn'])[0])[:300]; Q=R+2; yy,xx=np.mgrid[-Q:Q+1,-Q:Q+1]
C=[np.nan_to_num(np.array(m[y-Q:y+Q+1,x-Q:x+Q+1,:3])).astype(np.float64) for x,y in zip(z['x'][k],z['y'][k])]
hit=lambda c:max(best_box(*(a[2:-2,2:-2] for a in heights(root(c[...,q]))))[0] for q in range(3))>=HIGH
print('no plant',sum(hit(c) for c in C),'of',len(C)); che=np.maximum(abs(yy),abs(xx)); a=np.hypot(yy,xx)
S={'square, 9 px, closed':che==4,'square, 9 px, one side missing':(che==4)&~((yy==4)&(abs(xx)<4)),'square, 17 px':che==8,'ring, radius 5':abs(a-5)<.6,'square turned 45 degrees':abs(yy)+abs(xx)==6,'L-shaped outline':((che==4)&~((yy<0)&(xx>0)))|((yy==0)&(xx>=0)&(xx<=4))|((xx==0)&(yy<=0)&(yy>=-4))}
for n,w in S.items():
    print('%-32s found %% at a height of 0.2 0.5 1 3: '%n,*['%4.0f'%(100*np.mean([hit(c+h*np.median(np.maximum(c,1e-3)[w],0)*w[...,None]) for c in C])) for h in (.2,.5,1,3)],flush=True)
