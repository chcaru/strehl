"""The glow limit put right: rings 1-2, 3-4, 5-6 px outside the core cut into 8 sectors, light averaged in each (so the plane's noise, which the ring arm shares with
the plane it draws, is averaged down), then the distance. Nothing cancels between sides, no surround is taken away.
    python f3sector.py own|author <subject>     over the default's distance. Must fail: a 4 % glow planted on the ring arm and on the default."""
import json,sys,numpy as np,tifffile
from scipy import ndimage as nd
from paste import G,R,A,YY,XX,crops,matrix,grown_core
who,n=sys.argv[1:3]; s=json.load(open('subjects.json'))[n]; z=np.load(G/('truth-%s.npz'%n) if who=='own' else 'G:/strehl-work/qf-glintring/scan/%s.npz'%n); x,y,pl=z['x'],z['y'],z['plane']; CR,AF=z['crop'],z['after']
ok=(pl>0)&(pl<int(z['last'])-2)&(AF.any((1,2,3))); D=crops(tifffile.memmap(s['default']),x,y); sp,sb=CR[:,A>20].mean(1),D[:,A>20].mean(1); fit=ok&(sb.min(1)>.002)&(sp.min(1)>5)
M,_=matrix(sp[fit],sb[fit]); M=M.astype(np.float32); T=(CR@M)[...,1]; V={'default':D[...,1],'ring':crops(tifffile.memmap(s['ring']),x,y)[...,1],'next plane':(AF@M)[...,1]}
g=grown_core(s); S=(A>14)&(A<19); sec=((np.arctan2(YY,XX)+np.pi)/(np.pi/4)).astype(int)%8; names=list(V)+['ring + glow','default + glow']; rows=[]
for i in np.nonzero(ok)[0]:
    sl=np.s_[y[i]-R:y[i]+R+1,x[i]-R:x[i]+R+1]; l,_=nd.label(g[sl],np.ones((3,3))); c=l[R-2:R+3,R-2:R+3].max()
    if not c: continue
    d0=nd.distance_transform_edt(l==0); d=nd.distance_transform_edt(l!=c); w=(d<=d0+1e-6)&(d>.5)&(d<6.5); t=(T[i]-np.median(T[i][S]))[l==c].mean()
    if w.sum()<30 or t<=0: continue
    k=(((d[w]-.5)//2).astype(int)*8+sec[w]); cnt=np.bincount(k,minlength=24); use=cnt>=3
    if use.sum()<8: continue
    gl=np.exp(-d/3)*.04*t; m=lambda v:np.bincount(k,(v-T[i])[w],24)[use]/cnt[use]
    e=[m(V[a][i]) for a in V]+[m(V['ring'][i]+gl),m(V['default'][i]+gl)]; rows.append([np.abs(q).mean()/t for q in e]+[q.mean()/t for q in e[:3]]+[np.abs(q).max()/t for q in e[:2]]+[t])
r=np.array(rows); o=np.argsort(r[:,-1]); q=np.array_split(o,4); md=np.median
print(n,who,'glints',len(r),'|',' | '.join('%s %.3f'%(k,md(r[:,j])/md(r[:,0])) for j,k in enumerate(names) if j),'| nearer %.0f %%'%(100*(r[:,1]<r[:,0]).mean()),'| by quarter, dimmest first',' '.join('%.2f'%(md(r[w,1])/md(r[w,0])) for w in q),
      '| signed: default %+.4f ring %+.4f'%(md(r[:,5]),md(r[:,6])),'| worst sector, median and p95: default %.3f %.3f ring %.3f %.3f'%(md(r[:,8]),np.percentile(r[:,8],95),md(r[:,9]),np.percentile(r[:,9],95)))
