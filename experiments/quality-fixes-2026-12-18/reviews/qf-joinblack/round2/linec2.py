"""Line C2 again from the engine's own planes joined with `colour`, and what its failing sites are.
    python -B linec2.py"""
from mine import *
from scipy import ndimage as nd
guard()
OWN='G:/strehl-work/qf-joinblack/out/'; MINE='G:/strehl-work/qf-review-joinblack/out/'; LO=BLACK+.75*FULL
OLD=(('s126','s126c',126),('s95','s95c',95),(MINE+'r1','r1c',126),(MINE+'r2','r2c',126))
import glob,os,json as J
fresh=[(n,n) for n in ('c3860c','c4140c','c4628c','t3835c','t4263c','t4595c')]
NEW=[(OWN+n,n,int(glob.glob(OWN+n+'/joined-*.f32')[0].split('-')[-1][:-4])) for n,_ in fresh]
tot={}; allbad=[]
for word,L in (('old',OLD),('fresh',NEW)):
    for f,e,k in L:
        P=Place(f,k)
        v=np.fromfile(OWN+'%s/joined-%d.f32'%(e,k),'<f4').reshape(P.shape).astype(float); b=np.fromfile(OWN+'%s/base-%d.f32'%(e,k),'<f4').reshape(P.shape).astype(float)
        on=ramp(P.window)>0; held=on&(P.sixteen_own<LO); d=(v-b)/noise(b); bad=held&(abs(d)>4)
        # the same line where the long pull is itself held between its four samples (its lobes taken off)
        lc=np.clip(b,P.low,P.high); bad4=held&(abs(v-lc)>4*noise(lc))
        kept=held&(v==b)
        t=tot.setdefault(word,np.zeros(5)); seen=bad4&(abs(v-lc)>.1*np.maximum(lc,100)); t+=[bad.sum(),held.sum(),bad4.sum(),(abs(v-b)>.1*np.maximum(b,100))[bad].sum(),seen.sum()]; T0=P.today(); M0=P.mend(); print('   both over 4 noises and over a tenth of the long light held between its four: colour %.2f %%, today %.2f %%, round 1 %.2f %%'%tuple(100*(held&(abs(x-lc)>4*noise(lc))&(abs(x-lc)>.1*np.maximum(lc,100))).sum()/held.sum() for x in (v,T0,M0)))
        # distance to the nearest site whose own light is clipped in any colour, in photosites
        lay=P.lay((P.window>=0)*0.); clip=P.lay((P.four>=PIN)*1.).max(2)>0; dist=nd.distance_transform_edt(~clip) if clip.any() else np.full(clip.shape,99.); D=np.stack([dist[dy::2,dx::2] for dx,dy,_ in P.sites])
        w=(v-lc)/np.where(abs(P.short-lc)>1,P.short-lc,np.nan)
        rel=(abs(v-b)/np.maximum(b,100))[bad]; c=np.array([c for _,_,c in P.sites])[np.nonzero(bad)[0]]
        lobes=(abs(b-lc)>4*noise(lc))[bad]
        print('%-6s %-5s plane %d held %5d, off %4d: within %.2f %% | of the off: by noises 50,90 %% %s most %.0f; of the light 50,90 %% %s; colour R G B %s; px to a clip 50,90 %% %s; over it %d under %d; the long pull itself outside its four samples there %d; held to the clamped long pull %.2f %%'%(word,e,k,held.sum(),bad.sum(),100-100*bad.sum()/held.sum(),np.quantile(abs(d[bad]),(.5,.9)).round(1).tolist(),abs(d[bad]).max(),np.quantile(rel,(.5,.9)).round(3).tolist(),[int((c==q).sum()) for q in range(3)],np.quantile(D[bad],(.5,.9)).round(1).tolist(),(d[bad]>0).sum(),(d[bad]<0).sum(),lobes.sum(),100-100*bad4.sum()/held.sum()),flush=True)
        allbad.append((e,P,v,b,bad,D))
for w,t in tot.items(): print(w,'together: %.2f %% within (%d of %d off); against the clamped long pull %.2f %%; off by over a tenth of the light too %d; that against the clamped pull %.2f %%'%(100-100*t[0]/t[1],t[0],t[1],100-100*t[2]/t[1],t[3],100*t[4]/t[1]))
t=sum(tot.values()); print('all ten %.2f %%'%(100-100*t[0]/t[1]))
# isolated or in groups, laid out
for e,P,v,b,bad,D in allbad:
    lab,n=nd.label(P.lay(bad*1.).max(2)>0,np.ones((3,3))); s=np.bincount(lab.ravel())[1:]
    print(e,'failing sites lie in %d groups, largest %s photosites'%(n,sorted(s.tolist())[::-1][:6]))
print('peak %.2f'%guard.peak)
