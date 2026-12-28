import sys, os
W='C:/strehl-scratch/impl/wt/tb-review-near/experiments/agent-toolbox-build/near'
sys.path.insert(0, W); sys.argv=['lines.py','dragonfly']
src=open(W+'/lines.py',encoding='utf-8').read()
exec(compile(src,'lines.py','exec'))
import numpy as np
mid=[((a+c)/2,(b+d)/2) for a,b,c,d in LINES]
near=lambda p:any(np.hypot(p.x-x,p.y-y)<=p.r for x,y in mid)
print('worst twenty: wiped lines among them', sum(near(p) for p in g.places), 'the same places as before the wipe', len({(p.x,p.y) for p in g.places}&{(p.x,p.y) for p in before.places}))
for R in (150,300):
    ranks=[]
    for x,y in mid:
        L=[p for p in g.all if np.hypot(p.x-x,p.y-y)<=R]
        ranks.append(next((k for k,p in enumerate(L) if np.hypot(p.x-x,p.y-y)<=p.r),None))
    print('rank among places within',R,'px:',ranks)
print('most=None gives', len(lost(w,at='grid',master=wiped(whole,LINES),most=None).places))
print('strength of the lines', sorted(round(g.all[k].strength) for k in t if k is not None), 'of the twenty', [round(p.strength) for p in g.places])
