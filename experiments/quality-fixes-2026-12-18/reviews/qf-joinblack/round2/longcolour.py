"""What `colour` gives over `long` once the merge rule is on: the two folds of the scarab window against each other, and against the sharp planes' long exposure.
    python -B longcolour.py"""
from mine import *
from win import *
from scipy import ndimage as nd
guard(); F['long-on']=pathlib.Path('G:/strehl-work/qf-review-joinblack/r2/folds/long-on'); a,b,t=fold('long-on'),fold('two'),fold('today')
near=nd.distance_transform_edt(~(a.max(2)>12000))<8; e=200; inn=np.zeros(near.shape,bool); inn[e:-e,e:-e]=True; near&=inn; d=abs(a-b)/np.maximum(b,300)
print('sites within 8 px of bright light: %d'%near.sum())
for c in range(3): print('  ','RGB'[c],'long against colour, both with the rule: over 5 %% at %.2f %%, over 10 %% at %.2f %%, over 25 %% at %.3f %%; today against colour over 25 %% at %.2f %%'%tuple(100*x[near].mean() for x in (d[...,c]>.05,d[...,c]>.1,d[...,c]>.25,abs(t-b)[...,c]/np.maximum(b[...,c],300)>.25)))
# one-colour noise: fine detail of red and blue against green, over the light
from cv2 import GaussianBlur as G
fine=lambda v:(np.log(np.maximum(v,0)+300)-G(np.log(np.maximum(v,0)+300),(0,0),1.))
mild=near&(b.max(2)<30000)&(b.min(2)>300)
for w_,v in (('today',t),('long + rule',a),('colour + rule',b)):
    f=fine(v); print('   %-13s fine colour noise by green near bright light: red %.4f blue %.4f (rms, log), over 0.1: red %.2f %% blue %.2f %%'%(w_,(f[...,0]-f[...,1])[mild].std(),(f[...,2]-f[...,1])[mild].std(),100*(abs(f[...,0]-f[...,1])[mild]>.1).mean(),100*(abs(f[...,2]-f[...,1])[mild]>.1).mean()))
m=np.where(near,d.max(2),0); k=nd.uniform_filter(m,24); out=[]
for _ in range(4):
    i,j=np.unravel_index(k.argmax(),k.shape); out.append((i,j)); k[max(i-60,0):i+60,max(j-60,0):j+60]=0
import cv2
from blind import show,M
rows=[]
for i,j in out:
    s=np.s_[i-36:i+36,j-36:j+36]; g=.8/max(np.percentile(np.maximum(b[s]@M,0),92),.004); im=np.vstack([np.hstack([np.rot90(show(v[s],x)).repeat(3,0).repeat(3,1) for v in (t,a,b)]) for x in (g,g/5)]).copy(); cv2.putText(im,'%d,%d'%upright(i,j),(4,14),0,.45,(255,255,0),1); rows.append(im)
cv2.imwrite('longcolour.png',np.vstack([np.hstack(rows[:2]),np.hstack(rows[2:])])[...,::-1]); print('peak %.2f'%guard.peak)
