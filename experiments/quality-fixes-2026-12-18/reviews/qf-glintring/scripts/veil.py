"""The older note against the ring (scripts/check-defaults.py: `layer` lifts a veil in the ring, body level x1.4 to 1.7): the level of the ring's zone against the planes.
    python veil.py <subject>    zone: mask over 0 outside the grown core, within 13 px of a sound site. Level: green, per glint the median over the zone."""
import json,sys,numpy as np,tifffile
from paste import G,R,A,crops,matrix,grown_core
n=sys.argv[1]; s=json.load(open('subjects.json'))[n]; d=json.load(open(s['dump']+'.json'))
z=np.load(G/('truth-%s.npz'%n)); x,y,pl=z['x'],z['y'],z['plane']; ok=(pl>0)&(pl<int(z['last'])-2)&(z['after'].any((1,2,3)))
D,V=(crops(tifffile.memmap(s[k]),x,y) for k in ('default','ring')); sp,sb=z['crop'][:,A>20].mean(1),D[:,A>20].mean(1); fit=ok&(sb.min(1)>.002)&(sp.min(1)>5)
M,_=matrix(sp[fit],sb[fit]); T,N=((z[k]@M.astype(np.float32))[...,1] for k in ('crop','after')); g=grown_core(s)
mk=np.kron(np.fromfile(s['dump']+'-mask.f32',np.float32).reshape(d['h'],d['w'])>0,np.ones((2,2),bool))
r=[]
for i in np.nonzero(ok)[0]:
    sl=np.s_[y[i]-R:y[i]+R+1,x[i]-R:x[i]+R+1]; w=mk[sl]&~g[sl]&(A<13)
    if w.sum()>40: r.append([np.median(c[i][w]) for c in (D[...,1],V[...,1],T,N)]+[np.percentile(c[i][w],20) for c in (D[...,1],V[...,1],T,N)])
r=np.maximum(np.array(r),1e-5); q=lambda v:np.percentile(v,[10,50,90]).round(3)
for nm,o in (('median of the zone',0),('its darkest fifth',4)):
    a=r[:,o:o+4]; print(n,nm,'glints',len(r),'| ring/default',q(a[:,1]/a[:,0]),'| default/plane',q(a[:,0]/a[:,2]),'| ring/plane',q(a[:,1]/a[:,2]),'| next plane/plane',q(a[:,3]/a[:,2]),'| ring nearer %.0f %%'%(100*(np.abs(np.log(a[:,1]/a[:,2]))<np.abs(np.log(a[:,0]/a[:,2]))).mean()))
