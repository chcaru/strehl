"""My own engine folds of the kept windows: python arms.py <main|mine> <card|processor> <off|whole> <window> ..."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
import os, hashlib, pathlib; sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-review-glintnet\scripts')
import numpy as np
from bench import Window, fold, render
S=pathlib.Path('G:/strehl-work/tb3-window/store3'); R=pathlib.Path('G:/strehl-work/qf-review-glintnet')
K={'a':'0d51e8906c6fe35784abf9c0','b':'scarab','c':'300be2a2eb35247acef07706','beetle':'beetle','dragonfly':'dragonfly'}
if __name__=='__main__':
    who,on,arm=sys.argv[1:4]; prog=os.environ[{'main':'MAIN','mine':'MINE'}[who]]
    for n in sys.argv[4:]:
        w=Window(S/K[n],program=prog,store=R/'store',turn=1).wide; rec=dict(w.recipe)
        if arm=='whole': rec['STREHL_SITE_LIFT_DETAIL']='whole'
        with render.held('review glintnet %s %s'%(n,arm),need=14): m=fold(w,rec,on=on,filled_by=w.build)
        a=np.ascontiguousarray(m.light); np.save(R/'folds'/f'{n}-{arm}-{on}-{who}.npy',a)
        print(n,arm,on,who,a.shape,hashlib.sha256(a.tobytes()).hexdigest()[:16],'| marks',getattr(m,'marks',None),'| warnings',m.warnings,flush=True)
