"""Q1 with the 2 px site differences from the mean of all planes everywhere, and only within 16 px of a glint (soft edge): what the weave costs to remove.  WIN=scarab"""
import numpy as np, cv2, replay as r, weave as W, torch, cure as cc
from bench.detail import picture
w=r.window(); X,Y=w.where(0,0); mu=torch.load(r.G/'out/means.pt')[:5]+torch.load(r.G/'out/means-high.pt'); L0=torch.load(r.G/'out/levels-rule.pt'); F=torch.load(r.G/'out/levels-Q1.pt'); D=[i for i in range(12) if i not in (0,4,5)]; Q=[(F+L0[len(F):])[j].clone() for j in range(8)]
for j in range(len(F),8): Q[j][D]=mu[j][D]
A=[x.clone() for x in Q]; A[0][D]=mu[0][D]; a=r.upright(w,cc.finish(A)[1].numpy()); np.save(r.G/'out/v-Qmean2.npy',a); q=np.load(r.G/'lane/v-Q1.npy')
m=cv2.GaussianBlur((W.dist<=18).astype('f4'),(0,0),2)[...,None]; h=q+(a-q)*m; np.save(r.G/'out/v-Qhalo.npy',h.astype('f4')); T0=np.load(r.G/'out/my-rule.npy'); c0=W.weave(W.A); out=[]
for n,v in (('Q1',q),('mean at 2 px',a),('mean near glints only',h)): c=W.weave(v[...,1]); print(n,'new in %.3f %% of halo px'%(100*((c>.04)&(c0<.02))[W.halo].mean()),'over 4 %% in %.2f %%'%(100*(c>.04)[W.halo].mean()))
for x,y in ((4137,4517),(3945,5449),(4117,5561),(3707,4461)):
    row=[]
    for im in (T0,q,a):
        v=np.asarray(im[y-Y-32:y-Y+32,x-X-32:x-X+32]).astype(float)*np.array([2,1,1.6]); row+=[(np.clip(v/(np.median(v)*8),0,1)**.4*255).astype(np.uint8).repeat(8,0).repeat(8,1),np.full((512,6,3),90,np.uint8)]
    out+=[np.concatenate(row,1),np.full((6,518*3,3),90,np.uint8)]
cv2.imwrite('../crops3/weavefix.png',np.concatenate(out,0)[...,::-1])
