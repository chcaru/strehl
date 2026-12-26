"""Is the shorter exposure's real scatter what the model says? The rule takes 6 times the MODEL's extra noise off the detail: with more real scatter the margin shrinks. At sites where the long exposure holds the colour (it is the light), native sites only (no whole steps): (shorter - long)^2 over the model's power of the two.
    python -B shortnoise.py"""
import glob
from mine import *
guard(); LO=BLACK+.75*FULL; OWN='G:/strehl-work/qf-joinblack/out/'; MINE='G:/strehl-work/qf-review-joinblack/out/'
allz={}
for f,k in ((OWN+'s126',126),(OWN+'s95',95),(OWN+'b99',99),(MINE+'r1',126),(MINE+'r2',126),*[(OWN+n,int(glob.glob(OWN+n+'/joined-*.f32')[0].split('-')[-1][:-4])) for n in ('c3860c','c4140c','c4628c','t3835c','t4263c','t4595c')]):
    P=Place(f,k); s=P.ratio*P.short_bare; l=P.long_bare; held=(ramp(P.window)>0)&(P.sixteen_own<LO)
    calm=held&((P.high16-P.low16)<.35*np.maximum(l,60)+4*noise(l)); calm[4:]=False
    z=(s-l)**2/(P.ratio**2*(READ2+GAIN*np.maximum(l,0)/P.ratio)+noise(l)**2)
    dark=calm&(l<800); lit=calm&(l>=800)
    row=[]
    for w,at in (('dark, under 800 DN',dark),('lit',lit)):
        if at.sum()<80: row.append('%s: too few (%d)'%(w,at.sum())); continue
        allz.setdefault(w,[]).append(z[at]); row.append('%s, %d sites: mean %.2f, by the middle %.2f, off by %+.0f DN'%(w,at.sum(),z[at].mean(),np.median(z[at])/.455,(s-l)[at].mean()))
    print(f.split('/')[-1],k,'; '.join(row),flush=True)
for w,v in allz.items(): v=np.concatenate(v); print('all,',w,'%d sites: mean %.2f, by the middle %.2f, over 9 at %.2f %% (the model says 0.27)'%(len(v),v.mean(),np.median(v)/.455,100*(v>9).mean()))
