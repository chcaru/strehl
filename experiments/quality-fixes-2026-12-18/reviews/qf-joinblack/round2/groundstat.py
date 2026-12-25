"""The made stack with a blown ground over 52 % of the frame: what card and processor give with the rule on, and at its glints. (made/ground.npz of `made2.py ground`)"""
import numpy as np
Z=np.load('made/ground.npz'); y,x=np.mgrid[:512,:640]; inn=np.hypot((x-320)/250,(y-256)/200)<.93; g={k:Z[k][...,1].astype(float) for k in Z.files}
unit=60000/np.median(g['on_unset'][~(np.hypot((x-320)/250,(y-256)/200)<1.1)]); print('clipped ground %.2f of the frame; one unit %.0f DN'%((np.hypot((x-320)/250,(y-256)/200)>1).mean(),unit))
from scipy import ndimage as nd
top=nd.maximum_filter(g['on_rule'],15); pk=np.argwhere((g['on_rule']==top)&inn&(top*unit>25000)); print(len(pk),'glint tops over 25,000 DN inside')
for k in g:
    t=np.array([g[k][max(i-4,0):i+5,max(j-4,0):j+5].max() for i,j in pk]); b=np.array([g['on_rule'][max(i-4,0):i+5,max(j-4,0):j+5].max() for i,j in pk]); print('%-15s tops against the card\'s with the rule: middle %.2f, least %.2f, under 0.9 at %d'%(k,np.median(t/b),(t/b).min(),(t/b<.9).sum()))
for s in ('rule','colour+rule'): r=abs(g['on_'+s]-g['off_'+s])[inn]/np.maximum(g['on_'+s][inn],200/unit); print(s,'card and processor apart, inside the ground\'s edge: over 1 %% of the light at %.1f %%, over 10 %% at %.2f %%'%(100*(r>.01).mean(),100*(r>.1).mean()))
