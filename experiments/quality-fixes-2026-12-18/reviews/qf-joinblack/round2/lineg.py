"""Line G again: 311 glints, tops of the three folds against today's fold and against the sharp plane (as each join gives it).
    python -B lineg.py"""
import cv2
from mine import *
from win import *
guard(); R='G:/strehl-work/qf-review-joinblack/'
b3=lambda g:cv2.blur(np.ascontiguousarray(g),(3,3))
P=np.load(R+'glints-mend.npy'); arms=('today','mend','two')
def tops(v): return np.array([b3(v[i-20:i+20,j-20:j+20])[14:26,14:26].max() for i,j,_ in P])
T={k:tops(fold(k)[...,1]) for k in arms}
S={}
for ref in ('mend','two'):
    s=np.zeros(len(P))
    for q,p in planes(ref,only=set(P[:,2].tolist()),colour=1):
        for k in np.flatnonzero(P[:,2]==q): i,j,_=P[k]; s[k]=b3(p[i-20:i+20,j-20:j+20])[14:26,14:26].max()
    S[ref]=s
low=T['mend']<.9*T['today']
print('glints',len(P),'| lose over a tenth of today\'s top: round 1 %d, round 2 %d; gain: round 1 %d, round 2 %d'%(low.sum(),(T['two']<.9*T['today']).sum(),(T['mend']>1.1*T['today']).sum(),(T['two']>1.1*T['today']).sum()))
print('least of round 2 over today: %.3f; under the round 1 top by over a tenth: %d'%((T['two']/T['today']).min(),(T['two']<.9*T['mend']).sum()))
for ref,s in S.items():
    for w_,at in (('all',np.ones(len(P),bool)),('the 64',low)): print('against the sharp plane as %-4s joins it, %-6s middle:'%(ref,w_),{k:'%.2f (5 %% %.2f, 95 %% %.2f)'%(np.median((v/s)[at]),*np.quantile((v/s)[at],(.05,.95))) for k,v in T.items()})
print('round 2 over the sharp plane by over a tenth: %d; the sharp planes of the two joins against each other, middle %.3f, 5 to 95 %% %s'%((T['two']>1.1*S['two']).sum(),np.median(S['two']/S['mend']),np.quantile(S['two']/S['mend'],(.05,.95)).round(3)))
np.savez(R+'r2/tops.npz',P=P,**{'t_'+k:v for k,v in T.items()},**{'s_'+k:v for k,v in S.items()})
print('peak %.2f'%guard.peak)
