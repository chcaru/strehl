"""The glints themselves, in the masters, each against its own sharpest plane (truth.py), for every site with a sound plane, crowded ones included.
    python glints.py <subject> [arm ...]
Per glint and colour: light in 3 and 5 px and the peak, arm over plane; the count of px over half the plane's peak (size); the shift of the green
centroid (2.5 px); colour as R/G and B/G of the light in 3 px, arm over plane. Null: the plane two on (`next`).
Lost: the arm's green peak under half of the plane's AND under 1.3 x the arm's own median 7 to 11 px off. New: the arm's green peak within 2 px over twice the largest any plane has there."""
import json,sys,numpy as np,tifffile
from scipy import ndimage as nd
from paste import G,R,A,YY,XX,crops,matrix
n=sys.argv[1]; s=json.load(open('subjects.json'))[n]; arms=sys.argv[2:] or ['default','ring']
z=np.load(G/('truth-%s.npz'%n)); q=np.load(G/('sites-%s.npz'%n)); x,y,pl=z['x'],z['y'],z['plane']
ok=(pl>0)&(pl<int(z['last'])-2)&(z['after'].any((1,2,3)))
D=crops(tifffile.memmap(s['default']),x,y); sp,sb=z['crop'][:,A>20].mean(1),D[:,A>20].mean(1); fit=ok&(sb.min(1)>.002)&(sp.min(1)>5)
M,left=matrix(sp[fit],sb[fit]); M=M.astype(np.float32); T=z['crop']@M; V={'default':D}
for a in arms:
    if a!='default': V[a]=crops(tifffile.memmap(s[a]),x,y)
V['next']=z['after']@M
def feat(c):
    b=np.median(c[:,(A>7)&(A<11)],1); r3,r5,r2=A<=3,A<=5,A<=2
    pk=c[:,r2].max(1); w=np.clip(c[...,1]-b[:,1][:,None,None],0,None)*(A<=2.5); t=np.maximum(w.sum((1,2)),1e-9)
    return dict(l3=c[:,r3].sum(1),l5=c[:,r5].sum(1),pk=pk,b=b,cx=(w*XX).sum((1,2))/t,cy=(w*YY).sum((1,2))/t)
ft=feat(T); top=z['value'].max(1)*np.median(T[:,A<=2][...,1]/np.maximum(z['crop'][:,A<=2][...,1],1),1)
clear=ok&(ft['pk'][:,1]>1.5*np.maximum(ft['b'][:,1],1e-4))
print(n,'sites',len(x),'sound plane',int(ok.sum()),'a clear glint in its plane',int(clear.sum()),'fit left',left)
P=lambda v:' '.join('%.3f'%t for t in np.percentile(v,[1,5,50,95,99]))
rec={}
for a in V:
    f=feat(V[a]); k=clear; print(' --',a)
    for m in ('l3','l5','pk'):
        print('   %-3s R %s | G %s | B %s'%(m,*(P((f[m]/np.maximum(ft[m],1e-6))[k&(ft[m][:,c]>.1*ft[m][:,1]),c]) for c in range(3))))
    half=.5*ft['pk'][:,1][:,None,None]; near=A<=8
    sz=((V[a][...,1]>half)&near).sum((1,2))/np.maximum(((T[...,1]>half)&near).sum((1,2)),1); sh=np.hypot(f['cx']-ft['cx'],f['cy']-ft['cy'])
    rg=[(f['l3'][:,c]/f['l3'][:,1])/(ft['l3'][:,c]/ft['l3'][:,1]) for c in (0,2)]
    print('   size',P(sz[k]),'| shift px',P(sh[k]),'| R/G',P(rg[0][k&(ft['l3'][:,0]>.1*ft['l3'][:,1])]),'| B/G',P(rg[1][k&(ft['l3'][:,2]>.1*ft['l3'][:,1])]))
    lost=k&(f['pk'][:,1]<.5*ft['pk'][:,1])&(f['pk'][:,1]<1.3*f['b'][:,1]); new=ok&(f['pk'][:,1]>2*np.maximum(top,ft['pk'][:,1]))&(f['pk'][:,1]>1.5*f['b'][:,1])
    print('   dimmer than half (light in 3 px)',int((k&(f['l3'][:,1]<.5*ft['l3'][:,1])).sum()),'lost',int(lost.sum()),'new',int(new.sum()))
    rec[a]=dict(l3=f['l3'],pk=f['pk'],sz=sz,sh=sh,lost=lost,new=new)
for a in V:
    if a in ('default','next'): continue
    u,v=rec[a],rec['default']; r=u['l3'][:,1]/np.maximum(v['l3'][:,1],1e-9)
    print(' ',a,'over default: light in 3 px',P(r[clear]),'| peak',P((u['pk']/v['pk'])[clear,1]),'| lost here only',int((u['lost']&~v['lost']).sum()),'lost in default only',int((v['lost']&~u['lost']).sum()),'new here only',int((u['new']&~v['new']).sum()),'new in default only',int((v['new']&~u['new']).sum()))
    e=lambda w:np.abs(np.log(np.maximum(w['l3'][:,1],1e-9)/np.maximum(ft['l3'][:,1],1e-9)))
    w=clear&(np.abs(r-1)>.1); print('   where they differ by over 10 %:',int(w.sum()),'| nearer the plane with',a,'%.1f %%'%(100*(e(u)<e(v))[w].mean() if w.any() else 0))
    for nm,m in (('lost',u['lost']&~v['lost']),('new',u['new']&~v['new'])): print('  ',nm,'here only at',[(int(i),int(j)) for i,j in zip(x[m],y[m])][:20])
