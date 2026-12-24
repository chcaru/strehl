"""Where default and ring differ to the eye, which is nearer to the glint's own plane?   python nearer.py <subject>
Finished pictures, L* after a blur of 0.7 px, within 13 px of the pasted glints. Bins by how far the two arms differ. For each: share of px where the
ring is nearer the plane, the mean distance of each, the signed mean of each (over 0: brighter than the plane). Null: `next`, two planes on, in the plane's place."""
import json,sys,numpy as np,tifffile
from paste import G,R,A
from seen import lab
n=sys.argv[1]; s=json.load(open('subjects.json'))[n]; p=np.load(G/'paste'/('%s.npz'%n)); arms={'plane':str(G/'paste'/('%s-plane.tif'%n)),'next':str(G/'paste'/('%s-next.tif'%n)),'default':s['dev']%'default','ring':s['dev']%'ring'}
M={k:tifffile.memmap(v) for k,v in arms.items()}; w=A<13; v={k:[] for k in M}; who=[]
for i,(X,Y) in enumerate(zip(p['x'],p['y'])):
    sl=np.s_[Y-R:Y+R+1,X-R:X+R+1]
    for k in M: v[k].append(lab(M[k][sl][...,:3])[w])
    who.append(np.full(int(w.sum()),i))
v={k:np.concatenate(q) for k,q in v.items()}; who=np.concatenate(who)
d=v['ring'][:,0]-v['default'][:,0]
out={}
for ref in ('plane','next'):
    T=v[ref][:,0]; eD,eR=v['default'][:,0]-T,v['ring'][:,0]-T
    print(n,'against',ref)
    for sign,nm in ((1,'ring brighter'),(-1,'ring darker')):
        for lo,hi in ((1,3),(3,6),(6,12),(12,99)):
            k=(sign*d>=lo)&(sign*d<hi)
            if k.sum()<100: continue
            print('   %-13s by %2d-%2d L*: px %7d at %4d glints | ring nearer %5.1f %% | mean |off| default %5.2f ring %5.2f | mean off default %+6.2f ring %+6.2f'%(nm,lo,hi,k.sum(),len(np.unique(who[k])),100*(np.abs(eR[k])<np.abs(eD[k])).mean(),np.abs(eD[k]).mean(),np.abs(eR[k]).mean(),eD[k].mean(),eR[k].mean()))
    C=lambda a:np.hypot(v[a][:,1]-v[ref][:,1],v[a][:,2]-v[ref][:,2])
    k=np.abs(d)>3; print('   colour distance where they differ by over 3 L*: default %.2f ring %.2f'%(C('default')[k].mean(),C('ring')[k].mean()))
# worst places for the ring: glints where it is further from the plane than the default by the most, summed over px where they differ by over 3
T=v['plane'][:,0]; gain=(np.abs(v['ring'][:,0]-T)-np.abs(v['default'][:,0]-T))*(np.abs(d)>3)
g=np.bincount(who,gain,len(p['x'])); o=np.argsort(-g)
print('glints where the ring is further from the plane (sum over 20 L* px):',int((g>20).sum()),'nearer:',int((g<-20).sum()),'of',len(g))
print('worst for the ring:',[(int(p['x'][i]),int(p['y'][i]),round(float(g[i]))) for i in o[:12]]); print('best:',[(int(p['x'][i]),int(p['y'][i]),round(float(g[i]))) for i in o[::-1][:6]])
np.savez(G/'paste'/('%s-nearer.npz'%n),x=p['x'],y=p['y'],g=g)
