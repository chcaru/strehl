"""How far from any site that a shorter exposure filled (in any plane) the merge rule changes the fold of the scarab window; and how much of each plane is filled. Same join, rule off and on.
    python -B reach.py"""
from mine import *
from win import *
from scipy import ndimage as nd
guard(); own=lambda l:.5*(READ2+GAIN*np.maximum(l,0)); fill=np.zeros((h,w),'i2'); part=[]; below=[]
with open(W['today']/'planes.bin','rb') as f:
    for fr in HEAD['today']['frames']:
        o=[]
        for at,listed,_ in (fr['blocks'][1],fr['blocks'][2],fr['blocks'][12]):
            f.seek(at)
            if listed>N: v=np.frombuffer(f.read(4*N),'<f4')
            else:
                b=f.read(2*N+8*listed); v=np.frombuffer(b,'<u2',N).astype('<f4'); v[np.frombuffer(b,'<u4',listed,2*N)]=np.frombuffer(b,'<f4',listed,2*N+4*listed)
            o.append(v.reshape(h,w))
        r=o[2]/own(.5*(o[0]+o[1])); m=r>1.02; fill+=m; part.append(m.mean()); below.append(np.percentile(r[~m],50))
print('share of a plane that the shorter exposure fills: middle %.3f, most %.3f (plane %d); what most of a plane has over the model: %.4f to %.4f'%(np.median(part),max(part),int(np.argmax(part)),min(below),max(below)))
F['today-on']=pathlib.Path('G:/strehl-work/qf-review-joinblack/r2/folds/today-on')
rd=lambda k:np.fromfile(F[k]/'light-card.f32','<f4').reshape(12,h,w)
a,b=rd('today'),rd('today-on'); ch=(a!=b); d=abs(a-b); dist=nd.distance_transform_edt(fill==0)
print('filled in at least one plane: %.1f %% of the sites'%(100*(fill>0).mean()))
for lo,hi in ((0,0),(1,4),(4,16),(16,64),(64,999)):
    m=(dist>=lo)&(dist<=hi) if hi==0 else (dist>=lo)&(dist<hi)
    if m.any(): rel=d[1][m]/np.maximum(a[1][m],100); print('   %3d to %3d sites from the nearest filled one: %7d sites, green changed at %.1f %%, by over 1 %% of the light at %.2f %%, over 5 %% at %.3f %%, most %.0f DN'%(lo,hi,m.sum(),100*ch[1][m].mean(),100*(rel>.01).mean(),100*(rel>.05).mean(),d[1][m].max()))
print('peak %.2f'%guard.peak)
g=.5*(a[1]+a[2]); g2=.5*(b[1]+b[2])
for lo,hi in ((1,4),(4,16),(16,64),(64,999)):
    m=(dist>=lo)&(dist<hi); r=(g2-g)[m]/np.maximum(g[m],100); print('   %d to %d: change of green, middle %+.2f %%, 5 to 95 %% %+.1f to %+.1f %%; dark ground (under 300 DN) middle %+.2f %%, darker at %.0f %%'%(lo,hi,100*np.median(r),*(100*np.quantile(r,(.05,.95))),100*np.median(((g2-g)/np.maximum(g,100))[m&(g<300)]) if (m&(g<300)).any() else np.nan,100*(r<0).mean()))
