"""Line R on the seeds of round 1 (`fringe.py`), with `colour` beside, and at other errors of place.
    python -B fringe2.py"""
from faint import *
from colour import colour
guard(); w=np.array((.56,1,.39))
for tops in ((1.5,3),(4,12)):
    for l in ((0,0),(.2,-.15),(.4,-.3),(.8,-.6)):
        out={'today':[],'round 1':[],'colour':[]}
        for s in range(50):
            r=np.random.default_rng(s); P=Made(s,tuple(w),15871*r.uniform(*tops),r.uniform(1,3),r.uniform(.25,.8),lost=l,ground=80.); t=P.lay(P.true)/w; at=P.lay((ramp(P.window)>0)*1.).max(2)>0
            for k,v in (('today',P.today()),('round 1',P.mend()),('colour',colour(P))):
                a=P.lay(v)/w; e=((a[...,(0,2)]-a[...,(1,)])-(t[...,(0,2)]-t[...,(1,)]))[at]/np.maximum(t[at].mean(1,keepdims=True),300); out[k].append(np.sqrt((e**2).mean()))
        print('top %g to %g clips, %.2f px out of place:'%(*tops,np.hypot(*l)),{k:'%.3f'%np.mean(v) for k,v in out.items()},flush=True)
