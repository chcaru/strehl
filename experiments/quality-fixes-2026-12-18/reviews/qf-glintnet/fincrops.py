"""Finished picture, before | after, at 4 times nearest, sRGB, no lift. python fincrops.py win out.png x,y ..."""
import sys; A=sys.argv[1:]; sys.argv[0]='x'
from arms import *
import cv2, held
n,o,*P=A; w=held.opened(n); x0,y0=w.where(0,0); F=[np.load(R/'folds'/f'fin-{n}-{k}.npy',mmap_mode='r') for k in ('off','whole')]; rows=[]
c=lambda v:np.clip(np.where(v<.0031308,12.92*np.maximum(v,0),1.055*np.maximum(v,1e-9)**(1/2.4)-.055)*255,0,255).astype('u1')
for p in P:
    x,y=(int(t) for t in p.split(',')); X,Y=int(x-x0-256),int(y-y0-256); print(p,X,Y,F[0].shape)
    rows.append(np.hstack([cv2.copyMakeBorder(cv2.resize(c(np.asarray(f[Y-60:Y+60,X-90:X+90])),None,fx=4,fy=4,interpolation=cv2.INTER_NEAREST),0,6,0,6,cv2.BORDER_CONSTANT) for f in F]))
cv2.imwrite(o,np.vstack(rows)[...,::-1])
