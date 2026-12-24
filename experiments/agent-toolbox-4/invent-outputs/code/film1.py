import numpy as np,cv2,subprocess,sys
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(4)
W,H=1080,1350; SC=1290/3960
E=np.load('eng-lin.npy').astype('f4'); P=np.load('eng-parts.npz.npy'); D=P[...,0]; del P
A=cv2.resize(np.array(np.load('G:/strehl-work/agent-develop-cyphogastra/m/floor/alpha.npy',mmap_mode='r')),(3168,4752),interpolation=cv2.INTER_AREA).astype('f4')/255
y0,y1,x0,x1=520,4320,280,3100     # half-size px that hold the animal
E,D,A=E[y0:y1,x0:x1],D[y0:y1,x0:x1],A[y0:y1,x0:x1]
K=np.round(D).astype(int); lo,hi=34,162
S=1.0*W/3168*1.06; dw,dh=int(round((x1-x0)*S)),int(round((y1-y0)*S))
L={};R={}
for k in range(lo,hi+1):
    sel=(K==k); e=np.where(sel[...,None],E,0)
    L[k]=cv2.resize(e,(dw,dh),interpolation=cv2.INTER_AREA).astype('f2')
    R[k]=(cv2.resize((np.clip(D-k+.5,0,1)*(A>.4)).astype('f4'),(dw,dh),interpolation=cv2.INTER_AREA)*255+.5).astype('u1')
print('planes',len(L),dw,dh)
np.savez('film1.npz',L=np.stack([L[k] for k in range(lo,hi+1)]),R=np.stack([R[k] for k in range(lo,hi+1)]))
