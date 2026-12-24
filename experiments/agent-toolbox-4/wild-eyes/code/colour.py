"""camera colour to linear sRGB: a 3 x 3 fitted between the window's merge and the finished linear master at the same address."""
import numpy as np, tifffile, cv2, glob, sys
for n,pat,(x,y) in (('scar',sys.argv[1],(3584,3916)),('stern',sys.argv[2],(3584,2910))):
    a=np.rot90(tifffile.imread(pat)); w=np.load(f'../m/{n}-whole.npy'); h,k=w.shape[:2]; c=a[y:y+2*h,x:x+2*k].astype(np.float32); c=(c[0::2,0::2]+c[1::2,0::2]+c[0::2,1::2]+c[1::2,1::2])/4
    b=lambda q:cv2.GaussianBlur(q,(0,0),3)[::5,::5].reshape(-1,3); W,C=b(w),b(c); o=(W.max(1)<3000)&(W.max(1)>30); M,*_=np.linalg.lstsq(W[o],C[o],rcond=None); p=W@M; print(n,a.shape,c.max(),'r',[np.corrcoef(p[o][:,i],C[o][:,i])[0,1].round(4) for i in range(3)]); print(M); np.save(f'../m/{n}-M.npy',M)
