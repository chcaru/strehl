"""What the author's square and outline counters see and miss: squares and discs planted round 300 real glints of the ring's master.
A patch of 14 px with the light h times the local level (the median 7 to 12 px off) laid under the glint; its edge a ramp of r px."""
import json,numpy as np,tifffile,sys
import filled, detect
s=json.load(open('subjects.json'))[sys.argv[1]]; z=np.load('G:/strehl-work/qf-review-glintring/sites-%s.npz'%sys.argv[1])
m=tifffile.memmap(s['ring']); rng=np.random.default_rng(4); k=np.nonzero(z['drawn'])[0]; k=rng.permutation(k)[:300]; R=20
yy,xx=np.mgrid[-R:R+1,-R:R+1]; a=np.hypot(yy,xx); che=np.maximum(abs(yy+.5),abs(xx+.5))
C=[np.nan_to_num(np.array(m[y-R:y+R+1,x-R:x+R+1,:3])).astype(np.float64) for x,y in zip(z['x'][k],z['y'][k])]
hit=lambda c:max(filled.square(c[...,q])[0] for q in range(3))>0
print('no plant: found',sum(hit(c) for c in C),'of',len(C))
for shape,dist in (('square',che),('disc',a)):
    for r in (0,1,2,3):
        row=[]
        for h in (.2,.35,.6,1,2,5):
            w=np.clip((7-dist)/r+.5,0,1) if r else (dist<7).astype(float)
            row.append('%4.0f'%(100*np.mean([hit(c+h*np.median(np.maximum(c,1e-3)[(a>7)&(a<12)],0)*w[...,None]) for c in C])))
        print('%-7s edge ramp %d px | found %% at a height of 0.2 0.35 0.6 1 2 5 x the level beside it:'%(shape,r),' '.join(row),flush=True)
