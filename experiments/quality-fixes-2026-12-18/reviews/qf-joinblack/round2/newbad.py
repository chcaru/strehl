"""The tiles near glints that fail with round 2 and pass today: the plane that is sharpest there (joined with `colour`), today's fold, round 1's, round 2's; bright, then over five."""
import cv2
from mine import *
from win import *
from blind import show,M
guard(); Z=np.load('tiles-two.npz'); new=np.argwhere(~Z['bad_today']&Z['bad_two']&Z['ok']); pick=new[::3][:6]; A={k:fold(k) for k in ('today','mend','two')}; rows=[]
own={int(Z['own'][i,j]) for i,j in pick}; P={q:p for q,p in planes('two',only=own) } if len(own)<8 else {}
for i,j in pick:
    a,b=i*24+12,j*24+12; s=np.s_[a-36:a+36,b-36:b+36]; q=int(Z['own'][i,j]); g=.8/max(np.percentile(np.maximum(A['today'][s]@M,0),92),.004)
    im=np.vstack([np.hstack([np.rot90(show(v[s],x)).repeat(3,0).repeat(3,1) for v in (P[q],*A.values())]) for x in (g,g/5)]).copy(); cv2.putText(im,'%d,%d plane %d'%(*upright(a,b),q),(4,14),0,.45,(255,255,0),1); rows.append(im)
cv2.imwrite('newbad.png',np.vstack([np.hstack(rows[i:i+2]) for i in (0,2,4)])[...,::-1]); print(guard.peak)
