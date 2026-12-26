"""The pit's rim at 5100,5480: single planes as today joins them, and the three folds; green, detail finer than about 1.5 px. How much of a plane's fine detail is noise is told by the injected model, and by what two planes do NOT share.
    python -B rimlook.py"""
import cv2
from mine import *
from win import *
from blind import show
guard(); g15=lambda a:a-cv2.GaussianBlur(a,(0,0),1.5)
a,b=5100-3584,2*w-1-(5480-3916); big=np.s_[a-60:a+60,b-60:b+60]
A={k:fold(k)[big] for k in ('today','mend','two')}
Q=range(118,146); P={q:p[big].copy() for q,p in planes('two',only=set(Q))}; T={q:p[big].copy() for q,p in planes('today',only={124,130,132,136})}
c=np.s_[20:100,20:100]; L=cv2.GaussianBlur(A['two'][...,1],(0,0),2)
det={q:g15(p[...,1]) for q,p in P.items()}; F2={k:g15(v[...,1]) for k,v in A.items()}
size={q:d[c].std() for q,d in det.items()}; top=max(size,key=size.get); mask=np.zeros((120,120),bool); mask[c]=True
rim=mask&(cv2.GaussianBlur(det[top]**2,(0,0),3)>np.quantile(cv2.GaussianBlur(det[top]**2,(0,0),3)[c],.7))
model=lambda p:np.sqrt((noise(p[...,1])**2)[rim].mean()*.8)      # .8: what the fine filter leaves of white noise, about
like=lambda x,y:np.corrcoef(x[rim],y[rim])[0,1]
print('rim: %d photosites, light there %.0f DN, sharpest plane %d'%(rim.sum(),L[rim].mean(),top))
for q in Q:
    if q+1 in P: print('plane %d fine detail %.0f DN, its noise by the model %.0f; with the next plane %.2f; with the folds today %.2f round 1 %.2f round 2 %.2f'%(q,det[q][rim].std(),model(P[q]),like(det[q],det[q+1]),*(like(det[q],F2[k]) for k in F2)))
print('folds: fine detail',{k:'%.0f'%v[rim].std() for k,v in F2.items()},'; round 2 with the mean of every other plane of 126 to 138 (odd %.2f, even %.2f), today %.2f'%(like(F2['two'],np.mean([det[q] for q in range(127,139,2)],0)),like(F2['two'],np.mean([det[q] for q in range(126,139,2)],0)),like(F2['today'],np.mean([det[q] for q in range(126,139,2)],0))))
print('must read near 0: moved by 9 px %.2f'%np.corrcoef(det[top][rim],np.roll(F2['two'],9,0)[rim])[0,1])
M=np.array([[18.3,-2.05,-.32],[-2.16,11.12,-2.68],[-3.46,-8.2,24.77]])*1e-5
gain=.8/max(np.percentile(np.maximum(A['today']@M,0),90),.004); s=np.s_[10:110,10:110]
cell=lambda v,t:(lambda i:(cv2.putText(i,t,(5,16),0,.5,(255,255,0),1),i)[1])(np.rot90(show(v[s],gain)).repeat(3,0).repeat(3,1).copy())
cv2.imwrite('rim.png',np.vstack([np.hstack([cell(P[q],'plane %d'%q) for q in (124,130,132,136)]),np.hstack([cell(A['today'],'today'),cell(A['mend'],'round 1'),cell(A['two'],'round 2'),cell(np.mean([P[q] for q in (129,130,131,132,133)],0),'mean of 5 planes')])])[...,::-1])
print('peak %.2f'%guard.peak)
