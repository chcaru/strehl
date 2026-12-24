"""radius of the lens's disc a plane: mean disc of bright lone glints at known planes from focus, both sides."""
import numpy as np, cv2, sys
from scipy.ndimage import maximum_filter
n=sys.argv[1]; A=np.load(f'../m/{n}.npy',mmap_mode='r'); K,h,w,_=A.shape
G=np.stack([np.asarray(A[k][...,1]) for k in range(K)]); g1=np.stack([cv2.GaussianBlur(x,(0,0),1.2) for x in G]); top=g1.max(0); arg=g1.argmax(0)
R=44; yy,xx=np.mgrid[-R:R+1,-R:R+1]; rad=np.hypot(xx,yy)
pk=(top==maximum_filter(top,25))&(top>np.percentile(top,96)); ys,xs=np.nonzero(pk)
for N in (8,12,16,20,26,32):
    P=[(x,y,arg[y,x]) for y,x in zip(ys,xs) if R<x<w-R and R<y<h-R and N<=arg[y,x]<K-N]
    for s in (-1,1):
        q=[]
        for x,y,k in P:
            p=G[k+s*N,y-R:y+R+1,x-R:x+R+1]; f=g1[k,y,x]; q.append(p/f)
        m=np.median(q,0); pr=np.array([m[(rad>=i-.5)&(rad<i+.5)].mean() for i in range(R)]); c=pr[:max(3,int(N*.4))].mean(); b=pr[int(min(R-6,1.5*N)):].min(); e=np.nonzero(pr<(c+b)/2)[0]; e=e[0]; e=e-1+(pr[e-1]-(c+b)/2)/(pr[e-1]-pr[e])
        print(n,N*s,len(P),'half-height radius %.2f = %.3f a plane'%(e,e/N), (pr[::4]*1e3).round(1)[:11])
