"""What each eye gets, at one glint after another: the finished pair, the depth-free pair, and the matte null, two times full half size."""
import numpy as np, cv2, sys
from pair import *
G=np.load(f'../m/{n}-glints.npy'); V=np.load(f'../m/{n}-views.npy'); s=r*.6*(zd-k0); o=np.argsort(G[:,2]); pick=[]
wh=cv2.GaussianBlur(np.load(f'../m/{n}-whole.npy')[...,1],(0,0),1); o=[i for i in o if wh[int(G[i,1]),int(G[i,0])]>np.percentile(wh,96) and 60<G[i,0]<w-60 and 60<G[i,1]<h-60]
for i in list(o[:40])+list(o[::-1][:40]):
    if all(np.hypot(*(G[i,:2]-G[j,:2]))>40 for j in pick) and sum((G[j,2]>0)==(G[i,2]>0) for j in pick)<4: pick.append(i)
Mx=lambda u:tone(cv2.resize(M*(2**cv2.resize(gain(u),(W,H)))[...,None],(w,h),interpolation=cv2.INTER_AREA)*.45); A_,B_=Mx(-.6),Mx(.6); rows=[]; q=22; Z=6
lay=lambda v,u:cv2.remap(v,(np.mgrid[:h,:w][1]-u*r*(zd-k0)).astype(np.float32),np.mgrid[:h,:w][0].astype(np.float32),cv2.INTER_LINEAR)
a_,b_=lay(V[2],-.6),lay(V[10],.6)
for i in pick:
    x,y=int(G[i,0]),int(G[i,1]); c_=np.s_[y-q:y+q,x-q:x+q]; big=lambda a:cv2.copyMakeBorder(cv2.resize(a,None,fx=Z,fy=Z,interpolation=cv2.INTER_CUBIC),2,2,2,2,cv2.BORDER_CONSTANT); m=max(a_[c_].max(),b_[c_].max()); f=lambda v:np.repeat((255*np.clip(v[c_]/m*1.3,0,1)**(1/2.2)).astype(np.uint8)[...,None],3,2)
    rows.append(np.concatenate([big(u8(A_[c_])),big(u8(B_[c_])),big(f(a_)),big(f(b_))],0)); print(x,y,'right over left %.2f stops'%G[i,2])
im=np.concatenate(rows,1); cv2.imwrite(f'../out/{n}-each-eye.jpg',im,[1,92]); print(im.shape)
