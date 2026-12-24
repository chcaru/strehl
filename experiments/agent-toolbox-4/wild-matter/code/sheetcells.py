"""The sheet: does its colour follow the cells, as a film's must? One short RAW shot, no merge: along the bright strip, colour against light."""
from lib import *; from invert import *
c=np.load(O+'tmp/hl.npy'); f=Film(); r=c[1330:1800,1335:1415]; n=r.max(-1); s=(n>600)&(n<30000); C=cv2.GaussianBlur(r,(0,0),2.); d,b,p=f.orders(C,2)
y=np.nonzero(s)[0]; print('strip: pixels',s.sum(),'light 5..95 %',np.percentile(n[s],[5,95]).round(0),'turn 2 nm 5 50 95',np.percentile(d[...,1][s],[5,50,95]).round(1))
import sys; sys.path.insert(0,'.')
from cells import *
_,C2,op,dist=window(); d2,_,_=f.orders(C2,2); M=good(C2,op)&(dist>5); ys,xs=np.mgrid[Y0:Y1,X0:X1]; M&=(ys>3880)&(ys<4340)&(xs>4215); print('streak: turn 2 nm 5 50 95',np.percentile(d2[...,1][M],[5,50,95]).round(1))
