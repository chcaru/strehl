"""plane of focus for each pixel, and how sure: local energy of fine detail, then a guided-free smoothing by its own weight."""
import numpy as np, cv2, sys
n=sys.argv[1]; A=np.load(f'../m/{n}.npy',mmap_mode='r'); K,h,w=A.shape[:3]
E=np.empty((K,h,w),np.float32)
for k in range(K):
    g=np.sqrt(np.maximum((np.asarray(A[k][...,1]) if A.ndim==4 else np.asarray(A[k])),0)+16); b=cv2.GaussianBlur(g,(0,0),.7)-cv2.GaussianBlur(g,(0,0),2); E[k]=cv2.GaussianBlur(b*b,(0,0),3)
m=np.median(E,0); E=np.maximum(E-1.5*m,0); E=E**2; s=E.sum(0)+1e-6; ks=np.arange(K)[:,None,None]
i=E.argmax(0); near=np.exp(-((ks-i)/6.)**2/2).astype(np.float32); W=E*near; z=(W*ks).sum(0)/(W.sum(0)+1e-9); sure=W.sum(0)/s; top=E.max(0)
c=sure*np.minimum(1,np.sqrt(top)/np.percentile(np.sqrt(top),60))
np.save(f'../m/{n}-z.npy',np.stack([z,c]).astype(np.float32)); print(np.percentile(z[c>.5],[1,10,50,90,99]))
v=cv2.applyColorMap((255*(z-z.min())/np.ptp(z)).astype(np.uint8),cv2.COLORMAP_TURBO); cv2.imwrite(f'../see/{n}-z.jpg',(v*c[...,None].clip(0,1)).astype(np.uint8))
