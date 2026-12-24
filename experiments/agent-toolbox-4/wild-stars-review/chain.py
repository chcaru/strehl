"""W1's fit, called in W1's order (allfit.py, `whole`), on the processor"""
import sys, os, time, numpy as np, torch
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))+'/../wild-stars/code')
from fit import fit, strehl
keep=lambda q,*a:{k:q[k] for k in a if k in q}; ST=('xy','f','as','am','size'); LM=[0,0]+[1]*10; NAMES=['a0','a45','comaY','comaX','trefY','trefX','sph','a2','a2b','t','tb','sph2']
def whole(P,field,js,fc0,c0,wl=1.,it=70):
    kw=dict(lensmask=LM,verbose=0,wl=wl); q=fit(P,js,fc0,c0,iters=30,hold=('fc','W','pup','size','am','cf'),**kw)[0]
    st=keep(fit(P,js,fc0,c0,iters=30,hold=('fc','pup','cf'),star0=keep(q,'c',*ST),**kw)[0],'c','W',*ST)
    return fit(P,js,fc0,c0,iters=it,star0=st,field=np.asarray(field,np.float32),hold=('pup',),**kw)[:3]
def report(tag,q,per,chi,fc0,c0,save=None):
    print(f"{tag}: S {strehl(q['W']):.3f} | coma y {q['W'][2]:+.4f} x {q['W'][3]:+.4f} | trefoil {q['W'][4]:+.3f} {q['W'][5]:+.3f} | spherical {q['W'][6]:+.3f} {q['W'][11]:+.3f} | fc {float(q['fc'])*fc0:.3f} c {float(q['c'])*c0:.4f} | explained {np.median(chi):.3f} loss {np.median(per):.0f} | tilt mean y {q['am'][:,0].mean():+.2f} sd {q['am'][:,0].std():.2f}",flush=True)
    if save: torch.save(dict(q=q,per=per,chi=chi),save)
