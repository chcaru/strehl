"""Join and merge rule crossed: what each does to the 311 tops, to the failing sites of a fold (specks) and to flat ground. Folds of folds.py beside the author's.
    python -B crossed.py"""
import cv2, os
from mine import *
from win import *
guard(); Q=pathlib.Path('G:/strehl-work/qf-review-joinblack/r2/folds')
for n in ('today-on','long-on','colour-off'):
    if (Q/n/'light-card.f32').exists(): F[n]=Q/n
b3=lambda g:cv2.blur(np.ascontiguousarray(g),(3,3)); Z=np.load('G:/strehl-work/qf-review-joinblack/r2/tops.npz'); P,S=Z['P'],Z['s_two']; low=Z['t_mend']<.9*Z['t_today']; e=200
for word,k in (('today\'s join, rule off','today'),('today\'s join, rule ON','today-on'),('long, off','mend'),('long, ON','long-on'),('colour, off','colour-off'),('colour, ON','two')):
    if k not in F: print(word,'not there'); continue
    v=fold(k); t=np.array([b3(v[i-20:i+20,j-20:j+20,1])[14:26,14:26].max() for i,j,_ in P]); s=''
    for c in range(3):
        a=v[...,c]; n=np.stack([np.roll(a,1,0),np.roll(a,-1,0),np.roll(a,1,1),np.roll(a,-1,1)]); lo,hi=n.min(0),n.max(0); inn=np.s_[e:-e,e:-e]
        s+=' %s %d/%d'%('RGB'[c],((a<.4*lo)&(lo>500))[inn].sum(),((a>2.5*np.maximum(hi,1))&(a>1500))[inn].sum())
    print('%-24s lose over a tenth of today\'s top %3d of 311; top over the sharp plane\'s: all %.2f, the 64 %.2f; specks dark/bright%s'%(word,(t<.9*Z['t_today']).sum(),np.median(t/S),np.median((t/S)[low]),s),flush=True)
