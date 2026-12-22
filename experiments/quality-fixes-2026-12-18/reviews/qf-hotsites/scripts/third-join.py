import sys; sys.path.insert(0,'C:/strehl-scratch/impl/wt/qf-review-hotsites/experiments/quality-fixes-2026-12-18/reviews/qf-hotsites/scripts')
import numpy as np, collections
T=np.load('C:/strehl-scratch/impl/qf-hotsites/work/truth-all.npz'); r=np.load('C:/strehl-scratch/impl/qf-review-hotsites/work/light.npz')['rows'].astype(float)
v,new,med,tw=(T[k].astype(float) for k in('v','new','med','twin')); w=np.where(np.isnan(tw),(T['before'].astype(float)+T['after'])/2,tw)
var=lambda q:.404*np.maximum(q,0)+1.334**2
real=np.isfinite(w)&(new!=v)&(w-med>4*np.sqrt(var(med)))&(w-med>10)&(med<30)
s=np.sqrt(var(new)+var(w)); low=real&(w-new>4*s)&(w-new>.1*np.maximum(w,0))&(w-new>10)
R={(int(a[0]),int(a[1]),int(a[2]),int(a[3])):a for a in r if a[4]==0}
print('planes of the 351', sorted(collections.Counter(np.argwhere(real)[:,1]).items(), key=lambda q:-q[1])[:14])
n=0; cnt=collections.Counter()
for a,g,m in np.argwhere(real):
    k=R.get((g,m,int(T['x'][a]),int(T['y'][a])))
    if k is None: continue
    n+=1
    la,lb=k[11]-k[12],k[15]-k[16]
    cnt['both>=10' if min(la,lb)>=10 else 'one>=10' if max(la,lb)>=10 else 'neither']+=1
    cnt['lost' if low[a,g,m] else 'kept']+=1
    if n<=45: print('pl %3d s%d (%5d,%5d) v %4.0f new %4.0f/%4.0f med %3.0f twin %4.0f bef %4.0f aft %4.0f | p2/p3 %4.0f %4.0f rings %3.0f %3.0f d %.2f %.2f c %.2f %.2f%s'%(g,m,T['x'][a],T['y'][a],v[a,g,m],new[a,g,m],k[7],med[a,g,m],tw[a,g,m],T['before'][a,g,m],T['after'][a,g,m],k[11],k[15],k[12],k[16],k[13],k[17],k[14],k[18],' LOST' if low[a,g,m] else ''))
print(n,cnt)
