"""Nanometres from the merged master against nanometres from single RAW shots; and the five cells through three cameras' curves."""
from lib import *; from invert import *; from cells import window,good,X0,Y0,X1,Y1
r=np.load(O+'tmp/pinkR.npy').astype(np.float32); f=Film(); g=[np.stack([cv2.GaussianBlur(t[...,i],(0,0),3) for i in range(3)],-1) for t in r]
u,v=chroma(g[0]); s=(g[0].max(-1)>800)&(np.hypot(u,v)>.06); a=[f.orders(t,2)[0][...,0][s] for t in g]
for i in (1,2,3): e=a[0]-a[i]; print('master less RAW shot',i,'turn 1 nm: median %+.1f, nine in ten within %.0f, pixels %d'%(np.median(e),np.percentile(abs(e),90),s.sum()))
c,C,op,dist=window(); ys,xs=np.mgrid[Y0:Y1,X0:X1]; M=good(C,op)&(ys>3880)&(ys<4340)&(xs>4215); 
for cam_ in ('7RM4','7CM2','7M4'): d=Film(cam_).orders(C,2)[0]; print(cam_,[ [round(float(np.median(d[...,k][M&(dist>=lo)&(dist<hi)]))) for k in (0,1)] for lo,hi in ((5,10),(40,60))])
S5=M&(op>130); p=f.orders(C,1)[2][S5]; print('purity of the glint in the five cells, 5 50 95 %',np.percentile(p,[5,50,95]).round(3))
