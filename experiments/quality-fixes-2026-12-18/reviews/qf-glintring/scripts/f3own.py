"""F3 again with the review's own reference (four shots, no demosaic), and the same distance with its sign.
    python f3own.py <subject> [arms]    green, 1 to 6 px outside the glint's grown core and nearer to it than to another core, as a share of the core's mean light.
Median over the glints of the mean |arm - plane|, over the default's (F3), of all glints and of the lone ones; by quarter of brightness; the light missing (default) or added (signed)."""
import json,sys,numpy as np,tifffile
from scipy import ndimage as nd
from paste import G,R,A,crops,matrix,grown_core
n=sys.argv[1]; s=json.load(open('subjects.json'))[n]; arms=sys.argv[2:] or ['default','ring']; z=np.load(G/('truth-%s.npz'%n)); x,y,pl=z['x'],z['y'],z['plane']
ok=(pl>0)&(pl<int(z['last'])-2)&(z['after'].any((1,2,3))); D=crops(tifffile.memmap(s['default']),x,y); sp,sb=z['crop'][:,A>20].mean(1),D[:,A>20].mean(1); fit=ok&(sb.min(1)>.002)&(sp.min(1)>5)
M,_=matrix(sp[fit],sb[fit]); M=M.astype(np.float32); T=(z['crop']@M)[...,1]; V={'default':D[...,1]}
for a in arms[1:]: V[a]=crops(tifffile.memmap(s[a]),x,y)[...,1]
V['next']=(z['after']@M)[...,1]; g=grown_core(s); rows=[]
for i in np.nonzero(ok)[0]:
    sl=np.s_[y[i]-R:y[i]+R+1,x[i]-R:x[i]+R+1]; l,_=nd.label(g[sl],np.ones((3,3))); c=l[R-2:R+3,R-2:R+3].max()
    if not c: continue
    d0=nd.distance_transform_edt(l==0); d=nd.distance_transform_edt(l!=c); w=(d>.5)&(d<6.5)&(d<=d0+1e-6)&(A<16)
    core=(l==c); t=T[i][core].mean()
    if w.sum()<30 or t<=0: continue
    lone=((l>0)&(l!=c)&(d<14)).sum()==0
    rows.append([t,lone]+[f for a in V for f in (np.abs(V[a][i][w]-T[i][w]).mean()/t,(V[a][i][w]-T[i][w]).mean()/t)])
r=np.array(rows); names=list(V); med=lambda k,j:np.median(r[k,j]); al=np.ones(len(r),bool); L=r[:,1]>0
print(n,'glints',len(r),'lone',int(L.sum()))
for j,a in enumerate(names):
    j=2+2*j; o='  %-8s F3 all %.3f lone %.3f'%(a,med(al,j)/med(al,2),med(L,j)/med(L,2) if L.any() else 0)
    e=np.quantile(r[:,0],[0,.25,.5,.75,1]); o+=' | by quarter, dimmest first '+' '.join('%.3f'%(med(q,j)/med(q,2)) for q in ((r[:,0]>=u)&(r[:,0]<=v) for u,v in zip(e,e[1:])))
    o+=' | nearer than the default %.0f %%'%(100*(r[:,j]<r[:,2]).mean())+' | distance %.4f, signed %+.4f'%(med(al,j),med(al,j+1)); print(o)
