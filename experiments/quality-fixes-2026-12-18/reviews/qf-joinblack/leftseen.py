"""Question 4 at native size: the last build and the one before it at the second of this review's joins (three sites left over), and where they differ.   python -B leftseen.py"""
import cv2
from mine import *
from blind import show
guard(); P=Place('G:/strehl-work/qf-review-joinblack/out/r2',126); a,b=P.lineA(P.mend()); y,x=np.argwhere(P.lay((b*1.)).max(2)>0)[0]; print('left over at',np.argwhere(P.lay(b*1.).max(2)>0).tolist())
v=[np.maximum(P.lay(q),0) for q in (P.long,P.today(),P.mend(),P.mend(build='before'))]; y0,x0=max(y-48,0),max(x-48,0); v=[q[y0:y0+96,x0:x0+96] for q in v]
rows=[np.hstack([np.rot90(show(q.astype('f4'),g)).repeat(4,0).repeat(4,1) for q in v]) for g in (2.,.3)]
d=np.abs(v[2]-v[3]); print('last against before in 96 px: px that differ',(d.max(2)>0).sum(),'most %.0f DN, as a share %.2f'%(d.max(),(d/np.maximum(v[3],50)).max()))
cv2.imwrite('leftseen.png',np.vstack(rows)[...,::-1])
