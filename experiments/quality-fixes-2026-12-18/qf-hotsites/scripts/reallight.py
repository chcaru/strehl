"""qf-hotsites: are harm.py's cases of real light under a mapped site real? From truth.py's readings.

    python reallight.py <truth npz>

A case and a loss are harm.py's. Each is split by its witness: the twin green of the same group, or the planes beside.
A twin case is confirmed when a plane beside it is bright too (4 sigma and 10 DN over the ring). A twin that also swings
as far below the ring is a flickering site, not light. Both planes agree: each of them passes that test."""
import sys
from collections import Counter

import numpy as np

T=np.load(sys.argv[1])
g=lambda k:T[k].astype(np.float64); var=lambda v:.404*np.maximum(v,0)+1.334**2
SEQ=[(0,0),(1,0),(1,-1),(0,-1)]
v,new,med,tw,b,a=(g(k) for k in('v','new','med','twin','before','after'))
nx=(b+a)/2; second=np.isnan(tw); w=np.where(second,nx,tw); sig=np.sqrt(var(med))
ok=np.isfinite(w)&(new!=v); real=ok&(w-med>4*sig)&(w-med>10)
s=np.sqrt(var(new)+var(w)); low=(w-new>4*s)&(w-new>.1*np.maximum(w,0))&(w-new>10)
lit=med>=30
x,y=T['x'],T['y']
for nm,k in(('dark',~lit),('lit',lit)):
    r=real&k; t=r&~second; n=r&second
    print(nm,'real',r.sum(),'by twin',t.sum(),'by planes beside',n.sum(),'| lost',(r&low).sum(),'by twin',(t&low).sum(),'planes',(n&low).sum(),'| real cases on sites',len(np.unique(np.nonzero(r)[0])))
    # which photosite was the twin
    C=Counter(); L=Counter()
    for i,p,m in np.argwhere(t):
        for q in range(4):
            if q==m: continue
            yy,xx=y[i]+SEQ[m][0]-SEQ[q][0],x[i]+SEQ[m][1]-SEQ[q][1]
            if (yy+xx)%2==1: C[(int(xx),int(yy),'for site %d,%d shot %d'%(x[i],y[i],m))]+=1; L[(int(xx),int(yy),'for site %d,%d shot %d'%(x[i],y[i],m))]+=int(low[i,p,m])
    print('  twins, most often:',[(c,k_,L[k_]) for k_,c in C.most_common(6)],'distinct',len(C))
    # do the planes beside agree with the twin?
    j=t&np.isfinite(nx); base=(nx-med); sn=np.sqrt(var(med))
    agree=j&(np.maximum(b,a)-med>np.maximum(4*sig,10))
    print('  twin cases with planes beside',j.sum(),'either neighbour plane also bright',agree.sum(),'median neighbour over ring',np.median(base[j]).round(1) if j.any() else None,'median twin over ring',np.median((w-med)[j]).round(1) if j.any() else None, 'lost and confirmed',(agree&low).sum())
    # planes-beside witness: both neighbours or one
    print('  planes-beside cases: both planes over',(n&(np.minimum(b,a)-med>np.maximum(4*sig,10))).sum(),'lost',(n&low&(np.minimum(b,a)-med>np.maximum(4*sig,10))).sum())
    for i,p,m in np.argwhere(n&low)[:40]: print('    ',x[i],y[i],'plane',p,'shot',m,'was',v[i,p,m],'now',new[i,p,m],'ring',med[i,p,m],'beside',b[i,p,m],a[i,p,m],'range',T['low'][i].round(),T['high'][i].round())
    # losses by twin of all, not only real
    print('  all lost',(low&ok&k).sum(),'by twin',(low&ok&k&~second).sum(),'confirmed by a neighbour plane',(low&ok&k&~second&(np.maximum(b,a)-new>np.maximum(4*s,10))).sum())
# the top twin photosite: its reading over time
i,p,m=np.argwhere(real&~lit&~second)[0]
R=real&~lit&~second; per=[(int(R[i,:,m].sum()),i,m) for i in range(len(x)) for m in range(4) if R[i,:,m].any()]; per.sort(reverse=True)
for c,i,m in per[:3]:
    print('site',x[i],y[i],'shot',m,'cases',c,'twin over ring, planes 0..:',(tw[i,:,m]-med[i,:,m]).round().astype(int).tolist()[:60]); print('   planes beside over ring',np.nan_to_num(nx[i,:,m]-med[i,:,m]).round().astype(int).tolist()[:60])
print('=== both neighbour planes agree')
both=np.minimum(b,a)-med>np.maximum(4*sig,10)
for nm,k in(('dark',~lit),('lit',lit)):
    q=ok&k&both&real; print(nm,'cases',q.sum(),'lost',(q&low).sum(),'sites',len(np.unique(np.nonzero(q)[0])))
    for i,p,m in np.argwhere(q): print('  ',x[i],y[i],'plane',p,'shot',m,'was',v[i,p,m],'now',new[i,p,m],'ring',med[i,p,m],'beside',b[i,p,m],a[i,p,m],'twin',tw[i,p,m],'map',T['low'][i].round(1),T['high'][i].round(1),'LOST' if low[i,p,m] else '')
# do the twins that raise alarms also swing the other way?
D=tw-med; n1=n2=c1=c2=0
for i in range(len(x)):
    for m in range(4):
        r=(real&~lit&~second)[i,:,m]
        if r.any():
            neg=((med-tw)[i,:,m]>np.maximum(4*sig[i,:,m],10))&~lit[i,:,m]
            n1+=1; c1+=r.sum(); 
            if neg.any(): n2+=1; c2+=r.sum()
print('twin alarms: site-shot pairs',n1,'with as large a swing below the ring',n2,'| cases',c1,'on those pairs',c2)
j=ok&~lit&second&np.isfinite(b)&np.isfinite(a)
print('dark repairs whose witness is both planes beside',j.sum(),'and green with both kinds',(ok&~lit&~second&np.isfinite(b)&np.isfinite(a)).sum())
i=np.nonzero((x==7547)&(y==725))[0][0]
for m in(0,2): print('7547,725 shot',m,'beside over ring by plane',np.nan_to_num((nx-med)[i,:,m]).round().astype(int).tolist())
