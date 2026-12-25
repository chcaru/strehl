"""Does taking each colour by its own clip make coloured rims? White glints (raw 0.56, 1, 0.39, as the camera's white balance has it), the shorter exposure 0 or 0.5 px out of place: red and blue, balanced, against green, less the true difference, over the sites that the shorter exposure may touch.
    python -B fringe.py"""
from faint import *
guard()
for lost in ((0,0),(.4,-.3)):
    for tops in ((1.5,3),(4,12)):
        out={k:[] for k in ('today','mend','own clip','long')}
        for s in range(50):
            r=np.random.default_rng(s); P=Made(s,(.56,1,.39),15871*r.uniform(*tops),r.uniform(1,3),r.uniform(.25,.8),lost=lost,ground=80.); t=P.lay(P.true)/np.array((.56,1,.39)); at=P.lay((ramp(P.window)>0)*1.).max(2)>0
            for k,v in (('today',P.today()),('mend',P.mend()),('own clip',P.mend(own=True)),('long',P.long)):
                a=P.lay(v)/np.array((.56,1,.39)); e=((a[...,(0,2)]-a[...,(1,)])-(t[...,(0,2)]-t[...,(1,)]))[at]/np.maximum(t[at].mean(1,keepdims=True),300); out[k].append((np.sqrt((e**2).mean()),(abs(e)>.25).mean()))
        print('out of place by %.1f px, top %g to %g times the clip:'%(np.hypot(*lost),*tops),{k:'%.3f of the light rms, over a quarter at %.1f %%'%(np.mean(v,0)[0],100*np.mean(v,0)[1]) for k,v in out.items()},flush=True)
