"""Rest: which glints lose their top in the mend's fold; dark tiles beside glints (pits); how much of a plane the processor's blend keeps a second time; and one code changed in one shot of the made stack.
    python -B rest.py"""
import cv2
from mine import *
from win import *
from strips import strips
from scipy import ndimage as nd
guard(); R='G:/strehl-work/qf-review-joinblack/'
A={k:fold(k)[...,1] for k in ('today','mend')}; b3=lambda g:cv2.blur(np.ascontiguousarray(g),(3,3))
P=np.load(R+'glints-mend.npy'); s=np.zeros(len(P)); n=np.zeros(len(P))
for q,p in planes('mend',only=set(P[:,2].tolist()),colour=1):
    for k in np.flatnonzero(P[:,2]==q): s[k]=b3(p[P[k,0]-20:P[k,0]+20,P[k,1]-20:P[k,1]+20])[14:26,14:26].max()
t,m=[np.array([b3(A[k][i-20:i+20,j-20:j+20])[14:26,14:26].max() for i,j,_ in P]) for k in ('today','mend')]
low=m<.9*t; hi=m>1.1*t
for w_,at in (('dimmer by over 10 %',low),('brighter by over 10 %',hi)): print('%s: %d of %d; over the sharp top, middle: today %.2f, mend %.2f; sharp top, middle %.0f DN'%(w_,at.sum(),len(P),np.median((t/s)[at]),np.median((m/s)[at]),np.median(s[at])))
print('glints nearer to the sharp top (by the log): with the mend %d, today %d'%((abs(np.log(m/s))<abs(np.log(t/s))-.02).sum(),(abs(np.log(t/s))<abs(np.log(m/s))-.02).sum()))
print('the five dimmest over today, upright:',[(*map(int,upright(P[k,0],P[k,1])),int(s[k]),int(t[k]),int(m[k])) for k in np.argsort(m/t)[:5]])
Z=np.load(R+'tiles-mend.npz'); K=24; h_,v_=Z['ok'].shape; low5=nd.minimum_filter(np.median(A['today'][:h_*K,:v_*K].reshape(h_,K,v_,K).transpose(0,2,1,3).reshape(h_,v_,-1),-1),1)
for w_,at in (('dark tiles beside glints (middle under 300 DN)',Z['near']&(low5<300)),('others beside glints',Z['near']&(low5>=300)),('dark tiles elsewhere',~Z['near']&(low5<300))):
    q=at&Z['ok']; print('%-46s %4d judged; fail today %d, with the mend %d'%(w_,q.sum(),(Z['bad_today']&q).sum(),(Z['bad_mend']&q).sum()))
g=strips('scarab',126)('off','joined',1)
T=16
hh,ww=g.shape[0]//T,g.shape[1]//T; top=g[:hh*T,:ww*T].reshape(hh,T,ww,T).max((1,3))>=11900; keep=nd.binary_dilation(top,np.ones((3,3)))
print('scarab, plane 126: tiles of %d px kept a second time by the processor\'s blend about %.1f %% of the plane, %.2f GB'%(T,100*keep.mean(),keep.sum()*T*T*12/2**30))
print('peak %.2f'%guard.peak)
