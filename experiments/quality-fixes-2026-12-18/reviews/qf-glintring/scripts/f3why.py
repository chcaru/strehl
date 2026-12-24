"""Why F3 misses: the same glints and planes, with and without the two choices in the author's measure: (a) the light is averaged round each ring before the distance is
taken, so light missing on one side cancels light added on another; (b) each picture's own surround (median 14 to 19 px off) is taken away first.
    python f3why.py <subject>    each cell: the ring arm's median distance over the default's, and the share of glints nearer with the ring.
Controls on the same cells: a square (the default's worst fault) and a round glow planted on the plane itself, over the default's distance."""
import json,sys,numpy as np,tifffile
from scipy import ndimage as nd
from paste import G,R,A,YY,XX,crops,matrix,grown_core
n=sys.argv[1]; s=json.load(open('subjects.json'))[n]; z=np.load(G/('truth-%s.npz'%n)); x,y,pl=z['x'],z['y'],z['plane']; ok=(pl>0)&(pl<int(z['last'])-2)&(z['after'].any((1,2,3)))
D=crops(tifffile.memmap(s['default']),x,y); sp,sb=z['crop'][:,A>20].mean(1),D[:,A>20].mean(1); fit=ok&(sb.min(1)>.002)&(sp.min(1)>5)
M,_=matrix(sp[fit],sb[fit]); M=M.astype(np.float32); T=(z['crop']@M)[...,1]; V={'default':D[...,1],'ring':crops(tifffile.memmap(s['ring']),x,y)[...,1],'next plane':(z['after']@M)[...,1]}
g=grown_core(s); S=(A>14)&(A<19); res={(a,b):[] for a in (0,1) for b in (0,1)}; names=list(V)+['square planted','glow planted']; che=np.maximum(abs(YY-.5),abs(XX-.5))
for i in np.nonzero(ok)[0]:
    sl=np.s_[y[i]-R:y[i]+R+1,x[i]-R:x[i]+R+1]; l,_=nd.label(g[sl],np.ones((3,3))); c=l[R-2:R+3,R-2:R+3].max()
    if not c: continue
    d0=nd.distance_transform_edt(l==0); d=nd.distance_transform_edt(l!=c); own=d<=d0+1e-6; rings=[(d>q-.5)&(d<=q+.5)&own for q in range(1,7)]
    if sum(w.sum() for w in rings)<30: continue
    core=l==c; t=(T[i]-np.median(T[i][S]))[core].mean()
    if t<=0: continue
    e=np.maximum(T[i],0)
    # the default's fault as it is drawn: the plane's light taken away in two opposite sides of the ring and added in the other two, no light made
    sq=np.where((d>0)&(d<7),.02*t*np.where(abs(YY)>abs(XX),1.,-1.),0); gl=np.exp(-d/3)*.04*t*(d>0)
    P={**{a:V[a][i] for a in V},'square planted':T[i]+sq,'glow planted':T[i]+gl}
    for (a,b),out in res.items():
        row=[]
        for k in names:
            v=P[k]-T[i]
            if b: v=v-(np.median(P[k][S])-np.median(T[i][S]))
            row.append(np.nanmean([abs(v[w].mean()) if a else np.abs(v[w]).mean() for w in rings if w.any()])/t)
        out.append(row)
for (a,b),r in res.items():
    r=np.array(r); print(n,'averaged round the ring' if a else 'px by px              ','| surround taken away' if b else '| as it is           ','| glints',len(r),'|',' | '.join('%s %.3f'%(k,np.median(r[:,j])/np.median(r[:,0])) for j,k in enumerate(names) if j),'| nearer with the ring %.0f %%'%(100*(r[:,1]<r[:,0]).mean()))
