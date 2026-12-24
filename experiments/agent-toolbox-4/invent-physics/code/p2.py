"""python p2.py NAME : does every second plane do? for each 16 px cell of the half size window: the finest detail (and the next size) that the best plane holds, from all planes, from every 2nd, 3rd, 4th. Noise energy taken off by the planes far from focus."""
import numpy as np, cv2, sys
A=np.load(f'../m/{sys.argv[1]}.npy',mmap_mode='r'); K,h,w,_=A.shape; c=16; H,W=h//c*c,w//c*c
for name,s0,s1 in (('finest (sigma .7 to 1.4 half size px)',.7,1.4),('next (1.4 to 2.8)',1.4,2.8)):
    E=np.empty((K,H//c,W//c),np.float32)
    for k in range(K):
        g=np.asarray(A[k][...,1]); b=cv2.GaussianBlur(g,(0,0),s0)-cv2.GaussianBlur(g,(0,0),s1); E[k]=(b[:H,:W]**2).reshape(H//c,c,W//c,c).mean((1,3))
    n=np.percentile(E,10,axis=0); S=np.sqrt(np.maximum(E-n,0)); top=S.max(0); ok=top>np.percentile(top,40)
    full=top[ok]; out=[]
    for q in (2,3,4,6):
        r=np.concatenate([S[o::q].max(0)[ok]/full for o in range(q)]); out.append('every %d: median %.3f, worst tenth %.3f'%(q,np.median(r),np.percentile(r,10)))
    i=S.argmax(0); i1=np.clip(i,1,K-2); near=(np.take_along_axis(S,(i1-1)[None],0)[0]+np.take_along_axis(S,(i1+1)[None],0)[0])/2/top; print(name,'| one plane off holds %.2f |'%np.median(near[ok]),'; '.join(out))
