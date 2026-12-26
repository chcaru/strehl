"""What a failing site of line C2 looks like: the worst fresh place (4628c, plane 117) and 3835: the plane as joined with `colour`, the long exposure alone, and the failing sites marked; bright and dark, 3x."""
import cv2
from mine import *
from blind import show,M
guard(); OWN='G:/strehl-work/qf-joinblack/out/'; rows=[]
for e,k in (('c4628c',117),('t3835c',151)):
    P=Place(OWN+e,k); v=P.engine; b=P.engine_long; on=ramp(P.window)>0; bad=on&(P.sixteen_own<BLACK+.75*FULL)&(abs(v-b)>4*noise(b))
    A=P.lay(v.astype('f4')); L=P.lay(np.where(P.four_own>=PIN,v,b).astype('f4')); m=P.lay(bad*1.).max(2)>0; print(A.shape)
    ys,xs=np.nonzero(m); cy,cx=int(np.median(ys)),int(np.median(xs)); cy=np.clip(cy,48,A.shape[0]-48); cx=np.clip(cx,48,A.shape[1]-48); s=np.s_[cy-48:cy+48,cx-48:cx+48]
    g=.8/max(np.percentile(np.maximum(A[s]@M,0),92),.004); im=[]
    for q in (g,g/5):
        x=show(A[s],q); y=show(L[s],q); z=x.copy(); z[m[s]]=(255,0,255); im.append(np.hstack([i.repeat(3,0).repeat(3,1) for i in (x,y,z)]))
    rows.append(np.vstack(im))
cv2.imwrite('c2look.png',np.hstack(rows)[...,::-1])
