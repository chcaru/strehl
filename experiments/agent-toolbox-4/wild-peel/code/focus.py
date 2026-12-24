"""Evidence of focus along the planes, for cells of a window: python focus.py name"""
import sys,numpy as np,cv2,json; cv2.setNumThreads(4)
name=sys.argv[1]; G='G:/strehl-work/tb4-wild-peel/store/'; C=16   # cells of 16 half-size px = 32 full px
A=np.load(G+name+'-L1.npy',mmap_mode='r'); K,h,w,_=A.shape; E=np.zeros((2,K,h//C,w//C),np.float32)
for k in range(K):
    a=np.asarray(A[k],np.float32).mean(2)
    for j,(s1,s2) in enumerate(((.7,1.4),(1.4,3))):
        b=cv2.GaussianBlur(a,(0,0),s1)-cv2.GaussianBlur(a,(0,0),s2)
        b=np.minimum(np.abs(b),np.quantile(np.abs(b[::4,::4]),.98))          # one glint is not a surface
        E[j,k]=cv2.resize(b[:h//C*C,:w//C*C]**2,(w//C,h//C),interpolation=cv2.INTER_AREA)
np.save(G+name+'-E.npy',E); print(E.shape)
