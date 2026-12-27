"""The reviewer's kill test: python kill.py <window> <x> <y> ...
The lane's arm stops the SPLITTING. Here the splitting stays and only the VOTES change:
  one vote   : the three differences are split into sizes as today, and every size is taken by the finest size's vote (brought down). If sizes from different planes are the cause, the net goes.
  mean only  : the mean of the four sites by that one vote, its differences as today (placebo: as large a change of the votes, in the other part). The net must stay.
  whole      : the lane's cure, in numpy."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
sys.path[:0]=[r'C:\strehl-scratch\impl\wt\qf-review-glintnet\scripts', r'C:\strehl-scratch\impl\wt\qf-review-glintnet\experiments\quality-fixes-2026-12-18\qf-glintnet']
import numpy as np
from common import Cut                                    # the lane's cut of a window: a tool only
from cause import whole_details, replay
import held
SITES=[s for c in replay.SLOTS for s in c[1:]]; MEAN=[c[0] for c in replay.SLOTS]
n=sys.argv[1]; r=held.ranges(n); W=held.opened(n); X,Y=W.where(0,0)
for q in range(2,len(sys.argv),2):
    x,y=int(sys.argv[q]),int(sys.argv[q+1]); w=Cut.round(W,x,y,100); m=replay.Merge(w,W.recipe); a,b=w.where(0,0); h,wd=w.shape[:2]
    i,j=(b-Y)//2,(a-X)//2; c=np.s_[...,i:i+h//2,j:j+wd//2]; part=dict(hi=r['hi'][c],lo=r['lo'][c],var=r['var'][c])
    mid=np.zeros((h//2,wd//2),bool); u,v=(y-b)//2,(x-a)//2; mid[max(u-100,0):u+100,max(v-100,0):v+100]=True
    def down(k0):
        L=[k0]
        for k in range(m.bands): L.append(replay.reduce(L[-1]))
        return L
    W0=[down(np.array(p)) for p in m.weights[0]]; C0=down(np.array(m.chosen[0]))
    one=m.merged(weights={k:(lambda p,k=k:W0[p][k]) for k in range(m.bands+1)},chosen={k:C0[k] for k in range(m.bands+1)})
    def mix(details,mean):
        lv=[z.copy() for z in m.levels]
        for k in range(len(lv)):
            lv[k][SITES]=details[k][SITES]; lv[k][MEAN]=mean[k][MEAN]
        return lv
    d=whole_details(m); wh=[np.zeros_like(z) for z in m.levels]; wh[0][SITES]=d[SITES]
    clamp=lambda t:np.minimum(np.maximum(t,m.low),m.high)
    own=np.asarray(W.whole[b-Y:b-Y+h,a-X:a-X+wd]); t0=m.shown(w,clamp(m.total(m.levels)))
    e=np.abs(t0-own)[2*max(u-100,0):2*(u+100),2*max(v-100,0):2*(v+100)]; print(n,x,y,'numpy against the program: 99 %% within %.3f DN'%np.percentile(e,99))
    for name,lv in (('today',m.levels),('one vote, still split',mix(one,m.levels)),('mean only by one vote',mix(m.levels,one)),('whole (the cure)',mix(wh,m.levels))):
        t=m.total(lv)
        for s,z in (('',clamp(t)),(', no clamp',t)): held.say(name+s,held.mesh(m.shown(w,z),part),mid)
    del m,one,W0
