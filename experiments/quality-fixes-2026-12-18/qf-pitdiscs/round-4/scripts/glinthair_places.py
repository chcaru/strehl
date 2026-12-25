"""Where the made hairs beside and over the scarab's own glints go: by lot, before any form was run on them.   WIN=scarab python glinthair_places.py -> run/glinthair.json"""
import json, numpy as np, replay as r
from scipy import ndimage as nd
A=np.load(r.G/'out/my-rule.npy')[...,1]; hot=A>6000; lab,N=nd.label(hot,np.ones((3,3))); sz=nd.sum(hot,lab,range(1,N+1)); keep=1+np.flatnonzero(sz>=12); dist=nd.distance_transform_edt(~np.isin(lab,keep)); gy,gx=np.gradient(nd.gaussian_filter(dist,1.5))
z=np.load(r.G/'out/blocks.npz'); w=r.window(); rng=np.random.default_rng(20261226); ids=1+np.flatnonzero((sz>=30)&(sz<=400)); rng.shuffle(ids); P=[]; n=len(w.frames); C=np.array([[int(round(q.mean())) for q in np.nonzero(lab==g)] for g in ids]); peak=np.array([[np.asarray(p)[i-1:i+2,j-1:j+2,1].mean() for i,j in np.clip(C,1,[A.shape[0]-2,A.shape[1]-2])] for p in (np.ascontiguousarray(w.planes[k]) for k in range(n))]); best=dict(zip(map(int,ids),peak.argmax(0))); agree=lambda i,j: abs(int(z['s1'][min(i//24,z['s1'].shape[0]-1),min(j//24,z['s1'].shape[1]-1)])-sharp(i,j))<=5; ok=lambda i,j:300<=i<A.shape[0]-300 and 300<=j<A.shape[1]-300 and all(np.hypot(i-x['floor'][0],j-x['floor'][1])>100 for x in P)
def sharp(i,j): return int(z['s2'][min(i//24,z['s2'].shape[0]-1),min(j//24,z['s2'].shape[1]-1)])
WISH=[('beside',d,wide,near,dark) for d,wide,near,dark in ((3,2,0,0),(6,2,6,0),(10,2,0,0),(3,4,6,0),(6,4,0,0),(10,4,6,0),(3,2,6,0),(6,2,0,0),(3,2,0,1),(6,2,6,1),(3,4,6,1),(6,4,0,1))]+[('over',0,wide,near,bright) for wide,near,bright in ((2,6,1),(4,12,1),(2,25,1),(4,6,0),(2,12,0),(4,25,0))]
for kind,d,wide,near,tone in WISH:
    for g in ids:
        if any(x['glint']==int(g) for x in P): continue
        m=lab==g; yy,xx=np.nonzero(m)
        if kind=='over': i,j=int(round(yy.mean())),int(round(xx.mean())); t=float(rng.uniform(0,np.pi))
        else:
            q=rng.permutation(len(yy))[:1][0]; a=rng.uniform(0,2*np.pi); i=j=None
            for step in range(1,60):
                y,x=int(round(yy.mean()+step*np.sin(a))),int(round(xx.mean()+step*np.cos(a)))
                if not (0<=y<A.shape[0] and 0<=x<A.shape[1]): break
                if abs(dist[y,x]-d)<=.7 and not m[y,x]: i,j=y,x; break
            if i is None: continue
            t=float(np.arctan2(gx[i,j],-gy[i,j]))
        if not ok(i,j): continue
        if kind=='beside' and not agree(i,j): continue
        s=sharp(i,j) if kind=='beside' else int(best[int(g)]); k=max(s-near,0); v=np.asarray(w.planes[s][i-3:i+4,j-3:j+4,1],np.float32); bg=float(np.median(v)); light=float(np.clip((bg*3+200) if (kind=='beside' and not tone) else bg*.2 if kind=='beside' else bg*1.5 if tone else bg*.4,0,60000))
        if kind=='over' and bg<5000: continue
        P.append(dict(kind=kind,floor=[i,j],glint=int(g),off=d,wide=wide,plane=s,nearer=near,angle=t,light=light,ground=bg)); break
print(len(P)); [print(x) for x in P]; json.dump(P,open(r.HOME/'run/glinthair.json','w'),indent=1)
