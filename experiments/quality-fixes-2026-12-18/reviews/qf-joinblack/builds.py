"""Question 4: the last build, the one before it, a bound at the camera's white level (15360 by its files, though its samples run on to 16383), and each colour by its own clip, at five places of real planes.
    python -B builds.py"""
from mine import *
guard()
MINE='G:/strehl-work/qf-review-joinblack/out/'
LO=BLACK+.75*FULL
ALL=[(MINE+'r1',126),(MINE+'r2',126)]+[(f,k) for f,k,_ in PLACES]
def white(P,own=False):
    code=P.four_own if own else P.four
    w=ramp(code); s=np.maximum(P.short,P.low); s=np.where((w<1)|(code<15360),np.minimum(s,P.high),s)
    return np.where(ramp(P.window)>0,np.clip(P.long,P.low,P.high)*(1-w)+s*w,P.long)
total={}
for f,k in ALL:
    P=Place(f,k); name=f.split('/')[-1]
    codes=P.exp[0].top; print(name,'photosites with a code from 15360 to 16380: %d; at 16381 or over: %d'%(((codes>=15360)&(codes<PIN)).sum(),(codes>=PIN).sum()))
    on=ramp(P.window)>0; held=on&(P.sixteen_own<LO)
    hi=np.where(P.pinned16,np.inf,P.high16); bright=(P.window>=LO)&~P.near   # stands for the engine's 'near one on the ramp'
    for word,v in (('today',P.today()),('last',P.mend()),('before',P.mend(build='before')),('white level',white(P)),('own clip',P.mend(own=True)),('own + white',white(P,True))):
        a,b=P.lineA(v); c=bright&(v>hi+4*noise(np.where(np.isfinite(hi),hi,0)))
        d=np.abs(v-P.long)[held]; bad=(d>4*noise(P.long[held])); q=(d>.25*P.long[held])
        x=(a.sum(),b.sum(),c.sum(),bad.sum(),q.sum(),held.sum())
        total.setdefault(word,[]).append(x)
        print('   %-12s line A under %4d over %3d; beside bright ones over %3d | own colour held at %5d sites: off by over 4 noises %5d, by over a quarter %4d'%(word,*x[:3],x[5],x[3],x[4]))
print('all five'); [print('   %-12s'%w,np.sum(v,0).tolist()) for w,v in total.items()]
P=Place(MINE+'r1',126); v=P.mend(); a,b=P.lineA(v)
for i in np.argwhere(b)[:12]:
    i=tuple(i); print('   left over: colour',P.sites[i[0]][2],'four',P.four[i],'own four',P.four_own[i],'window',P.window[i],'long %.0f, most of its 16 %.0f, today %.0f, last %.0f, before %.0f'%(P.long[i],P.high16[i],P.today()[i],v[i],P.mend(build='before')[i]))
